"""Week 14 challenges. Run early, commit rules.json and only then run later."""

import json
from itertools import product
from functools import lru_cache
from pathlib import Path
import os, sys
import numpy as np
import pandas as pd
from scipy.stats import rankdata

HERE = Path(__file__).resolve().parent
B = Path(os.environ["B"])
RAW = Path(os.environ["RAW"])
sys.path.insert(0, str(HERE.parent / "absence"))
import book

W = book.W
RULE = HERE / "rules.json"
LG = ("sf", "1qb")
FAMS = ("starter", "return")


def table(t, week, file, cols):
    return pd.read_parquet(
        RAW / f"{file}_{t}.parquet",
        columns=cols,
        filters=[("week", "<=", week), ("game_type", "=", "REG")],
    )


@lru_cache(None)
def inputs(t, w):
    assert t <= 2025 or (t == 2026 and w == 14)
    a = pd.read_parquet(
        RAW / f"stats_player_week_{t}.parquet",
        filters=[("season_type", "=", "REG"), ("week", "<=", w)],
    )
    starts = pd.read_parquet(
        RAW / "sched.parquet",
        filters=[("season", "=", t), ("game_type", "=", "REG"), ("week", "<=", w)],
    )
    assert starts.home_score.notna().all()
    active = pd.concat(
        [
            starts.rename(columns={side + "_qb_id": "player_id"})[["player_id", "week"]]
            for side in ["home", "away"]
        ]
    )
    a["points"] = (a.fantasy_points_ppr.fillna(0) - 0.5 * a.receptions.fillna(0)).clip(
        lower=0
    )
    a["rush"] = 0.1 * a.rushing_yards.fillna(0) + 6 * a.rushing_tds.fillna(0)
    s = active.merge(a, on=["player_id", "week"], validate="1:1", how="left")
    obs = s.groupby("player_id").agg(
        ns=("week", "size"), rate=("points", "mean"), ground=("rush", "mean")
    )
    obs["dilution"] = (obs.rate - a.groupby("player_id").points.mean()).clip(0)
    obs["latest"] = s[s.week > w - 5].groupby("player_id").size()
    h = table(t, w, "injuries", ["gsis_id", "week", "report_status"])
    r = table(t, w, "roster_weekly", ["gsis_id", "week", "status"])
    h = h[h.report_status.isin(["Out", "Doubtful"])]
    r = r[r.status.isin(["RES", "PUP", "RSR"])]
    lost = pd.concat([h, r])[["gsis_id", "week"]].drop_duplicates()
    lost = lost[
        ~pd.MultiIndex.from_frame(lost).isin(
            pd.MultiIndex.from_frame(a[["player_id", "week"]])
        )
    ]
    rec = set(h[h.week >= w - 1].gsis_id) | set(r[r.week == w].gsis_id)
    d = obs.join(lost.groupby("gsis_id").size().rename("lost"), how="outer")
    d = d.reindex(d.index.union(pd.Index(list(rec)).dropna()))
    d["absence"] = d.index.isin(rec)
    return d.fillna(0)


COLS = ["ns", "rate", "ground", "dilution", "latest", "lost", "absence"]


def features(v, w):
    frames = []
    for t, g in v.groupby("t"):
        f = inputs(int(t), w).reindex(g.player_id)[COLS].set_axis(g.index)
        frames.append(f)
    results = pd.concat(frames)
    results["absence"] = results.absence.eq(True)
    return v.join(results.fillna(0))


def masks(v):
    return dict(
        starter=v.pos.eq("QB") & v.ns.ge(3) & v.kind.ne("pick"),
        return_=v.absence & v.kind.ne("pick") & ((v.g >= 3) | (v.prev >= 3)),
    )


def mask(v, group):
    return masks(v)["return_" if group == "return" else group]


def candidates(group):
    scale = (0.0625, 0.125, 0.25, 0.5, 0.75, 1.0)
    if group == "starter":
        a = list(
            product(
                ["cameo", "run", "persist", "all", "capable"], [27, 30], [3, 8], scale
            )
        )
        return a + [("slot", 0, 0, k) for k in scale]
    return list(
        product(
            ["before", "now", "either", "secure", "long", "long-secure"],
            [0, 1],
            [4, 10],
            scale,
        )
    )


def credit(d, b, rules):
    # Dollar credits to total prices, after pricing the career. Same proportion in each season.
    clip = lambda x: np.clip(x, 0, 1)
    out = []
    for mode, age, k, size in rules:
        if mode in ("now", "before", "either", "secure", "long", "long-secure"):
            # Missing weeks count only if no offensive appearance and on the injury list.
            past = clip(d.prev.values / 13)
            present = clip(d.g.values / 8)
            proof = dict(
                before=past,
                now=present,
                either=np.maximum(past, present),
                secure=past * present,
            ).get(mode, past)
            if mode.startswith("long"):
                proof = (
                    proof
                    * (d.lost.values >= 3)
                    * (present if mode == "long-secure" else 1)
                )
            lost = np.minimum(d.lost.values, np.maximum(0, 14 - d.g.values))
            taper = (
                clip(
                    (
                        np.where(d.pos == "QB", 37, np.where(d.pos == "RB", 29, 32))
                        - d.age.values
                    )
                    / 5
                )
                if age
                else 1.0
            )
            gain = proof * taper * (lost / (k + d.g.values + lost)) * (b + 37)
        elif mode == "slot":
            # One additional effective PAR point per start over a discounted starter spell.
            gain = 3 * 3 * d.ns.values * clip(2 * d.latest.values / 5)
        else:
            # Three seasons of partly transferable starter production. Never reward a lost job.
            youth = clip((age - d.age.values) / 4)
            evidence = d.ns.values / (k + d.ns.values)
            live = np.maximum(clip(d.latest.values / 3), d.absence.values.astype(float))
            proof = youth * evidence * live
            cameo = 9 * d.ns.values.clip(8, 16) * d.dilution.values.clip(0, 8)
            run = 9 * 12 * (d.ground.values - 2).clip(0, 6)
            persist = clip((d.rate.values - 10) / 10) * (b + 37) * 0.5
            options = dict(
                cameo=cameo,
                run=run,
                persist=persist,
                all=(cameo + run + persist) / 2,
                capable=np.maximum(cameo, persist),
            )
            gain = proof * options[mode]
        out.append(np.minimum(size * gain, 75 + 0.5 * b))
    z = np.array(out)
    assert np.isfinite(z).all()
    return z


def panel(stage, lg):
    v = pd.read_pickle(B / f"{lg}-{stage}.pkl")
    assert not v.duplicated(book.KEY).any()
    return features(v, 14)


def prices(v, group, rules):
    d = v[mask(v, group)].copy().reset_index(drop=True)
    x = book.arr(d, "base")
    old = x @ W
    # A zero-price player receives the credit in season one.
    share = np.divide(x, old[:, None], out=np.zeros_like(x), where=old[:, None] > 0)
    share[old == 0, 0] = 1
    pred = x[None, :, :] + credit(d, old * 37, rules)[:, :, None] * share / 37
    return d, pred


def decisions(d, v, pred, target="cash", check=False):
    if target == "five":
        return book.book4(d, v, pred, 5, validate=check)

    def settle(r):
        assert not r["paid" + target].isna().any()
        cols = {"total0": r["paid" + target] + r.balance}
        return r.assign(**cols, **{"total" + str(k): 0 for k in range(1, 5)})

    return book.book4(settle(d), settle(v), pred, 5, truth="total", validate=check)


def means(d, x):
    return pd.DataFrame(x).groupby(d.t).mean().mean().values


def select():
    panels = [panel("early", lg) for lg in LG]
    lock = {}
    for group in FAMS:
        rules = candidates(group)
        scores = []
        for v in panels:
            d, p = prices(v, group, rules)
            gain, n, _, b, z, y = book.combine(decisions(d, v, p))
            mse = (z - y[:, None]) ** 2 - (b - y)[:, None] ** 2
            scores.append(np.array([means(d, gain), means(d, mse)]).T)
        g, e = np.mean(scores, 0).T
        ok = e <= 0
        j = min(
            np.flatnonzero(ok) if ok.any() else range(len(rules)),
            key=lambda i: (-g[i], e[i]),
        )
        board = pd.DataFrame(
            [list(rule) + list(a) + list(b) for rule, a, b in zip(rules, *scores)],
            columns=["mode", "age", "k", "size", "sf", "e_sf", "1qb", "e_1qb"],
        )
        board["combined"] = g
        board["eligible"] = ok
        board.round(5).to_csv(B / f"early-{group}.csv", index=False)
        lock[group] = dict(
            rule=rules[j],
            eligible=bool(ok[j]),
            gain=round(g[j], 6),
            delta_mse=round(e[j], 6),
        )
        modes = (
            {
                "targeted": board["mode"] != "slot",
                "run": board["mode"] == "run",
                "cameo": board["mode"] == "cameo",
            }
            if group == "starter"
            else {"general": board["mode"].isin(["before", "now", "either"])}
        )
        for label, m in modes.items():
            best = (
                board[m]
                .sort_values(
                    ["eligible", "combined", "e_sf"], ascending=[False, False, True]
                )
                .index[0]
            )
            lock[label] = dict(
                rule=rules[best],
                eligible=bool(ok[best]),
                gain=round(g[best], 6),
                delta_mse=round(e[best], 6),
            )
        print(
            group,
            board.sort_values(["eligible", "combined"], ascending=False)
            .drop_duplicates("mode")
            .to_string(index=False),
        )
    assert not RULE.exists() or json.loads(RULE.read_text()) == lock
    RULE.write_text(json.dumps(lock, indent=2) + "\n")


if __name__ == "__main__":
    assert sys.argv[1] == "early"
    select()
