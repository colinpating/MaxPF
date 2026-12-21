"""Illustrations only, including 2025 origins with no scored future label."""

import json
from unittest.mock import patch

import numpy as np
import pandas as pd
from scipy.special import expit

from fit.inseason.baseline import LEAGUES, WORK, om, original
from fit.inseason.events import summarize
from fit.inseason.folds import apply, exposure, load, select
from fit.inseason.model import PARTS, history, learn, predict
from fit.inseason.prices import D, price, pricing
from fit.inseason.report import load_week, save


def fresh(a, params, choice):
    a = a.copy()
    a[[choice["rule"] + k for k in PARTS]] = predict(a, params)
    return apply(exposure(a), choice)


def illustration(hist):
    # Selection for these 2025 illustrations sees labels through 2024 at latest.
    choice = select(exposure(load()), 2025)
    pars = learn(hist, 2025, *split(choice["rule"]))
    z = hist[(hist.t == 2025) & hist.experience.between(0, 2)]
    weeks = [3, 4, 5, 8, 9, 10, 11, 12, 13]
    cur = pd.DataFrame(columns=["player_id", "pos", "exp", "pick"])
    base = []
    with patch.object(om, "NOW", 2025):
        for w in weeks:
            b, _ = om.panel(w, cur, expanded=True)
            b = b[b.pos == "QB"]
            q = b[(b.t == 2025) & b.exp.between(0, 2)].copy()
            for lg in LEAGUES:
                co, cap = original(b, 2025, lg)
                p, g, hit, m = expit(om.design(q, om.RULE[lg][0], "QB") @ co.T).T
                q["play"] = p
                q["frac"] = g
                q["hit" + lg] = hit
                q["margin" + lg] = cap * m
                q["rate_" + lg] = hit * m * cap
            base.append(
                q[
                    [
                        "player_id",
                        "h",
                        "age",
                        "career",
                        "exp",
                        "hitsf",
                        "marginsf",
                        "rate_sf",
                        "hit1qb",
                        "margin1qb",
                        "rate_1qb",
                        "play",
                        "frac",
                    ]
                ].assign(week=w)
            )
    u = z.merge(pd.concat(base), on=["player_id", "h", "week"], validate="1:1")
    u = u.assign(
        old_surv=u.play, old_cond=1 + 16 * u.frac, raw_games=u.play * (1 + 16 * u.frac)
    )
    return fresh(u, pars, choice)


def split(key):
    family = key.rstrip("0123456789")
    return family, int(key[len(family) :])


def legacy_scenarios(a):
    """Change only the current job evidence. Reapply the published cutoff and credit."""
    from fit.inseason.baseline import RAW, roles, starter

    t = int(a.t.iat[0])
    w = int(a.week.iat[0])
    f, y = roles.features(t, w, RAW, live=True)
    which = f.player_id.eq(a.player_id.iat[0]) & f.t.eq(t)
    assert which.sum() == 1
    parts = []
    for _, g in a.groupby("scenario", sort=False):
        row = g.iloc[0]
        v = f.copy()
        for key, value in {
            "starter": row["last"],
            "recent": row.recent,
            "fraction": row.starts / row.team_games,
            "opening": 0.0,
            "game0": row.appear / w,
            "db": row.db * 500 / 400,
            "score": row.score,
            "starts": row.starts,
            "recent_n": row.recent * 4,
        }.items():
            v.loc[which, key] = value
        z = roles.predict(v, y, t, penalties=(2,))
        z = z[z.player_id.eq(row.player_id)].sort_values("h")
        target = starter.retention(
            z.direct2, z.direct2.iat[0], z.opener2.iat[0], z.starts, z.recent_n
        )
        p, c = starter.exposure(
            g.play.values,
            g.frac.values,
            np.where(row.medical, np.nan, target.to_numpy()),
        )
        parts.append(
            g.assign(old_surv=p, old_cond=1 + 16 * c, old_first=z.opener2.iat[0])
        )
    return pd.concat(parts, ignore_index=True)


def events(a, pars, choice):
    # Same rookie QB's draft, age, per-game projection, elapsed blend and discount.
    # Append an average start at the end of a quiet stretch or replace it with
    # a bench designation. Only pass new evidence through the four job fits.
    out = []
    for status, n, absent in [
        ("no_start", 0, 0),
        ("one_start", 1, 0),
        ("two_starts", 2, 0),
        ("three_starts", 3, 0),
        ("benched", 3, 1),
        ("out", 3, 1),
        ("return", 4, 0),
    ]:
        blank = [0] * 8
        start = [1, 1, 32, 16, 62, 1, 0, 1]
        tail = [0, 0, 0, 0, 0, 0, int(status == "out"), 1]
        series = [blank] * 9 + [start] * n + [tail] * absent
        if status == "return":
            series.insert(-1, [0, 0, 0, 0, 0, 0, 1, 1])
        values = summarize(
            np.array(series),
            np.empty((0, 8)),
            2 if status == "benched" else 1,
            status == "out",
        )
        out.append(a.assign(**values, scenario=status))
    return fresh(pd.concat(out, ignore_index=True), pars, choice)


def scenarios():
    cases = {
        2023: {
            "C.J. Stroud": [1, 4, 8, 14, 15, 17],
            "Will Levis": [7, 8, 9, 10],
            "Zach Wilson": [11, 12, 13, 14],
            "Mac Jones": [12, 13, 14],
        },
        2024: {
            "Bo Nix": [1, 4, 8, 13, 14],
            "Michael Penix Jr.": [15, 16, 17, 18],
            "Bryce Young": [2, 3, 7, 8, 9, 10, 13],
            "Will Levis": [14, 15, 16],
        },
        2025: {
            "Jaxson Dart": [3, 4, 10, 11, 12, 13],
            "Dillon Gabriel": [4, 5, 11, 12, 13],
            "Tyler Shough": [8, 9, 10],
            "Shedeur Sanders": [11, 12, 13],
        },
    }
    hist = history()
    y25 = illustration(hist)
    all_rows = pd.read_parquet(WORK / "forecasts.parquet")
    choice = json.loads((WORK / "choices.json").read_text())[-1]
    pars = learn(hist, 2026, *split(choice["rule"]))
    example = events(
        all_rows[(all_rows.name == "Fernando Mendoza") & (all_rows.t == 2026)],
        pars,
        choice,
    )
    example = legacy_scenarios(example)
    examples = []
    news = []
    for lg in LEAGUES:
        a = pd.read_parquet(WORK / f"{lg}.parquet")
        today = pricing(lg, 2026)
        for status, g in example.groupby("scenario", sort=False):
            f, v = price(g, lg, today, "new")
            news.append(
                {
                    "lg": lg,
                    "scenario": status,
                    "games": f.new_games.iat[0],
                    "opener": f.new_first.iat[0],
                    "price": (v @ D * 37)[0],
                    "old_opener": f.old_first.iat[0],
                    "old_games": f.old_surv.iat[0] * f.old_cond.iat[0],
                    "old_price": (price(g, lg, today, "old")[1] @ D * 37)[0],
                }
            )
        # Fixed 2024 calibration and carried draft legs at the 2025 illustration
        # only. Never fit an NFL or career rate on the 2025 outcomes being viewed.
        k, beta, cfg, prior = pricing(lg, 2024)
        board = load_week(lg, 17)
        rookies = board[
            (board.t == 2024) & board.entrant.eq(True) & board.pos.eq("QB")
        ].set_index("player_id")
        carry = prior.shift(-1, axis=1)
        carry = pd.concat(
            [
                carry,
                rookies[[f"v{i}" for i in range(1, 5)]].set_axis(
                    [f"p{i}" for i in range(4)], axis=1
                ),
            ]
        )
        pars25 = (k, beta, cfg, carry)
        r, v = price(y25, lg, pars25, "old")
        r["old"] = v @ D * 37
        r["new"] = price(y25, lg, pars25, "new")[1] @ D * 37
        r["old_games"] = r.raw_games
        for t, players in cases.items():
            for name, weeks in players.items():
                q = r if t == 2025 else a
                rows = q[(q.t == t) & q.name.eq(name) & q.week.isin(weeks)]
                assert len(rows) == len(weeks), (t, name)
                examples.append(rows.assign(lg=lg))
        examples.append(a[a.young & a.t.eq(2026)])
    save(news, "news.csv")
    combined = pd.concat(examples, ignore_index=True)
    save(
        combined[
            [
                "t",
                "week",
                "lg",
                "name",
                "starts",
                "medical",
                "old_games",
                "new_games",
                "new_first",
                "old",
                "new",
            ]
        ],
        "players.csv",
    )


if __name__ == "__main__":
    scenarios()
