"""Support and player concentration for the local job fit. Historical labels stop in 2025."""

import json
import os
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

from fit.inseason.baseline import LEAGUES, WORK
from fit.inseason.checkpoints import fresh, split
from fit.inseason.local import evidence
from fit.inseason.model import history, learn, matrix
from fit.inseason.prices import D, price, pricing
from fit.inseason.report import save


def census(hist):
    rookies = hist.query("2015 <= t <= 2025 and h == 1 and experience == 0")
    rows = []
    for _, x in rookies.sort_values("week").groupby("player_id"):
        seed = x.iloc[0]
        if seed.slot > 10 and seed["name"] != "Jordan Love":
            continue
        last = x.iloc[-1]
        idle = x[x.starts == 0]
        nine = x[x.team_games == 9].head(1)
        assert len(nine) == 1
        rows.append(
            {
                "name": seed["name"],
                "year": seed.t,
                "slot": seed.slot,
                "idle_before_first": idle.team_games.max(),
                "team_games": last.team_games,
                "total_nonstarts": last.team_games - last.starts,
                "starts_at_9": nine.starts.iat[0],
                "appearances_at_9": nine.appear.iat[0],
                "medical_at_9": nine.medical.iat[0],
            }
        )
    return pd.DataFrame(rows).sort_values(["year", "slot"])


def attribution(pars):
    # Identify the actual coefficients, independently of outcome contribution.
    family, _, sd, co = pars
    assert family == "role"
    names = [
        "draft",
        "age",
        "age30",
        "youth",
        "prior",
        "starts",
        "recent",
        "ew",
        "last",
        "team_games",
        "opportunity",
        "share",
        "held",
        "appear",
        "previous_games",
        "score",
    ]
    terms = (
        names
        + ["h", "h2"]
        + [k + "*h" for k in names]
        + [
            "draft*youth",
            "draft*ew",
            "ew*score",
            "youth*score",
            "ew*youth",
            "ew*draft*youth",
            "team_games*ew",
            "draft*youth*team_games",
        ]
    )
    rows = []
    for slot in [1, 10, 26]:
        for games in [9, 12]:
            d = pd.DataFrame(
                [
                    dict(slot=slot, h=1, experience=0, age0=23, **evidence(games, 0)),
                    dict(slot=slot, h=1, experience=0, age0=23, **evidence(9, 3)),
                ]
            )
            x = matrix(d, family)
            delta = (x[1] - x[0]) / sd * co[:, 1:]
            for term, impact in zip(terms, delta.T, strict=True):
                if np.max(np.abs(impact)) > 0:
                    rows.append(
                        dict(
                            slot=slot,
                            initial_games=games,
                            term=term,
                            **dict(
                                zip(["share", "opener", "survival", "fraction"], impact)
                            ),
                        )
                    )
    save(rows, "logits.csv")


def transitions():
    # Returning from a benching vs still on the bench, same team game.
    # Replicate the same grid across historical fits, measuring changes in
    # discounted job exposure without using contemporary prices in the past.
    from fit.inseason.events import summarize

    rows = []
    for slot, prior, pts, n in product((1, 10, 26), (0, 15), (8, 12, 16), (1, 2, 5, 8)):
        start = [[1, 1, 32, 16, 62, 1, 0, 1]]
        quiet = [[0] * 8]
        run = [[1, 1, 32, pts, 62, 1, 0, 1]] * n
        prev = np.array(run[:1] * prior, float).reshape(-1, 8)
        for b in (0, 1, 3, 5, 8):
            series = run + quiet * b
            for action, s in [
                ("before", series),
                ("bench", series + quiet),
                ("start", series + start),
            ]:
                ev = summarize(np.array(s, float), prev, 1, False)
                r = dict(
                    slot=slot,
                    previous=prior,
                    pts=pts,
                    run=n,
                    idle=b,
                    action=action,
                    experience=int(prior > 0),
                    age0=23,
                    **ev,
                )
                rows.extend(dict(h=h, **r) for h in range(1, 6))
    return pd.DataFrame(rows)


def contrasts_report(z, choice, t, unit):
    for test, a, b, mask in [
        ("benched", "before", "bench", z.idle == 0),
        ("continued", "start", "before", z.idle == 0),
        ("return_vs_bench", "start", "bench", z.idle > 0),
        ("return_vs_last", "start", "before", z.idle > 0),
    ]:
        delta = (z[a] - z[b])[mask]
        yield {
            "origin": t,
            "rule": choice["rule"],
            "unit": unit,
            "test": test,
            "comparisons": len(delta),
            "wrong": int((delta < -1e-7).sum()),
            "minimum": delta.min(),
            "median": delta.median(),
        }


def stress(hist, choices, template, cost):
    from fit.inseason.model import predict

    d = transitions()
    out = []
    for t, choice in choices.items():
        pars = learn(hist, t, *split(choice["rule"]))
        p = predict(d, pars)
        # No medical examples. Every selected trust fraction was 1.
        assert choice["trust"] == 1.0
        r = d.assign(g=p[:, 2] * (1 + 16 * p[:, 3]) * 1.08 ** (1 - d.h))
        z = r.pivot_table(
            index=["slot", "previous", "pts", "run", "idle"],
            columns="action",
            values="g",
            aggfunc="sum",
        ).reset_index()
        out.extend(contrasts_report(z, choice, t, "discounted games"))
        if t == 2026:
            # Value the same exposure contrasts on one fixed rookie dollar
            # template. Vary experience only inside the job forecast.
            batch = pd.concat([template] * (len(d) // 5), ignore_index=True)
            assert np.array_equal(batch.h, d.h)
            batch["week"] = np.arange(len(batch)) // 5
            batch["new_surv"] = p[:, 2]
            batch["new_cond"] = 1 + 16 * p[:, 3]
            for lg in LEAGUES:
                v = (
                    price(batch, lg, cost[lg], "new", clock=int(template.week.iat[0]))[
                        1
                    ]
                    @ D
                    * 37
                )
                z = (
                    d[d.h == 1]
                    .assign(value=v)
                    .pivot(
                        index=["slot", "previous", "pts", "run", "idle"],
                        columns="action",
                        values="value",
                    )
                    .reset_index()
                )
                out.extend(contrasts_report(z, choice, t, lg + " dollars"))
    save(out, "stress.csv")


def surface(hist, d, choices):
    template = d[d.t.eq(2026) & d.name.eq("Fernando Mendoza")].sort_values("h")
    assert len(template) == 5 and template.slot.eq(1).all()
    # week carries the scenario index for grouping. Freeze actual blend clock.
    grid = []
    for slot, games in product((1, 2, 3, 5, 8, 10, 12, 26, 32, 64, 100), range(1, 18)):
        for starts in range(min(games, 4) + 1):
            grid.append(
                dict(week=len(grid), slot=slot, **evidence(games - starts, starts))
            )
    grid = pd.DataFrame(grid)
    z = grid.merge(template.drop(columns=grid.columns), how="cross")
    cost = {lg: pricing(lg, 2026) for lg in LEAGUES}
    stress(hist, choices, template, cost)
    rows = []
    for choice in [{"rule": "role2", "trust": 1.0}, choices[2026]]:
        pars = learn(hist, 2026, *split(choice["rule"]))
        if pars[0] == "role":
            attribution(pars)
        f = fresh(z, pars, choice)
        r = f[f.h == 1][
            [
                "slot",
                "team_games",
                "starts",
                "new_games",
                "new_first",
                "new_share",
                "new_surv",
                "new_cond",
            ]
        ].copy()
        for lg in LEAGUES:
            r[lg] = (
                price(f, lg, cost[lg], "new", clock=int(template.week.iat[0]))[1]
                @ D
                * 37
            )
        # At 12 points per game the score feature remains exactly zero.
        neutral = fresh(z.assign(score=0.0), pars, choice)
        r["constant_score_games"] = neutral.new_games.to_numpy().reshape(-1, 5) @ D
        rows.append(r.assign(rule=choice["rule"]))
    save(pd.concat(rows), "surface.csv")


def warning(d):
    # Only job evidence changes in 'held'. W2 level, elapsed time, age, blend,
    # prospect and rate are fixed. Then price each week's complete information.
    q = d.query("name=='Bryce Young' and t==2024 and 2<=week<=10").sort_values(
        ["week", "h"]
    )
    anchor = q[q.week == 2]
    fixed = pd.concat(
        [anchor.assign(week=w) for w in q.week.unique()], ignore_index=True
    )
    for c in ["new_surv", "new_cond"]:
        fixed[c] = q[c].values
    cols = [
        "week",
        "starts",
        "appear",
        "medical",
        "recent",
        "ew",
        "score",
        "new_games",
        "new_first",
    ]
    r = q[q.h == 1][cols].copy()
    for lg in LEAGUES:
        p = pricing(lg, 2024)
        r[lg + "_job"] = price(fixed, lg, p, "new", clock=2)[1] @ D * 37
        r[lg + "_all"] = price(q, lg, p, "new")[1] @ D * 37
    save(r, "young.csv")


def contributions(d):
    n = d.groupby(["t", "week"]).player_id.transform("size")
    m = d.groupby("t").week.transform("nunique")
    w = 1 / (n * m * d.t.nunique())
    a = (
        d.assign(dollars=d.margin * w, weight=w)
        .groupby("player_id")[["dollars", "weight"]]
        .sum()
    )
    b = a.values[np.random.default_rng(312).integers(len(a), size=(5000, len(a)))].sum(
        axis=1
    )
    ci = np.quantile(b[:, 0] / b[:, 1], [0.025, 0.975])
    a["without"] = (a.dollars.sum() - a.dollars) / (1 - a.weight)
    return a.sort_values("dollars"), ci


def influence(d):
    names = d.drop_duplicates("player_id").set_index("player_id").name
    outputs = []
    results = []
    keys = ["lg", "group", "t", "week", "player_id"]

    def primary(path):
        return (
            pd.read_parquet(path / "decisions.parquet")
            .query("group=='primary'")
            .set_index(keys)
            .sort_index()
        )

    ref = primary(WORK)
    for variant, root in [
        ("return" if os.environ.get("INSEASON_RETURNS") == "1" else "local", WORK),
        ("role", Path(os.environ["ROLE_WORK"])),
        ("broad", Path(os.environ["SHAPE_WORK"])),
    ]:
        panel = primary(root)
        matching = ["entry", "pairs", "old", "quote", "truth"]
        pd.testing.assert_frame_equal(ref[matching], panel[matching], check_exact=True)
        for lg, f in panel.reset_index().groupby("lg"):
            a, ci = contributions(f)
            a["name"] = names.reindex(a.index)
            assert a.name.notna().all()
            outputs.append(a.reset_index(drop=True).assign(lg=lg, variant=variant))

            def remaining(u):
                return u.dollars.sum() / u.weight.sum()

            results.append(
                {
                    "lg": lg,
                    "variant": variant,
                    "n": len(a),
                    "gain": a.dollars.sum(),
                    "lo": ci[0],
                    "hi": ci[1],
                    "no_worst3": remaining(a.iloc[3:]),
                    "no_best3": remaining(a.iloc[:-3]),
                    "min_without": a.without.min(),
                    "max_without": a.without.max(),
                    "negative": (a.dollars < 0).sum(),
                    "positive": (a.dollars > 0).sum(),
                }
            )
    save(pd.concat(outputs), "influence.csv")
    save(results, "bootstrap.csv")


if __name__ == "__main__":
    assert any(os.environ.get(k) == "1" for k in ("INSEASON_LOCAL", "INSEASON_RETURNS"))
    hist = history()
    d = pd.read_parquet(WORK / "forecasts.parquet")
    choices = {r["origin"]: r for r in json.loads((WORK / "choices.json").read_text())}
    save(census(hist), "support.csv")
    influence(d)
    warning(d)
    surface(hist, d, choices)
