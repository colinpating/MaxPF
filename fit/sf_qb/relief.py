"""Post-hoc direct fit. Exclude low-volume non-starts from evidence about scoring only."""

import json, os, pickle, sys
from pathlib import Path
from functools import lru_cache
import numpy as np
import pandas as pd
from scipy.special import expit
from trial import B, RAW, HERE, LG, book, mask, panel, decisions, means, W
from check import evaluate
from pricing import om, state, extend, Y

sys.path.insert(0, str(HERE.parents[1]))
from tools.prospect_path import source_dir

sys.path.insert(1, str(source_dir() / "explore/payout"))
from fit.young_qb.starter import exposure, retention

LOCK = HERE / "refit.json"


@lru_cache(None)
def removals(t, w):
    a = pd.read_parquet(
        RAW / f"stats_player_week_{t}.parquet",
        filters=[
            ("season_type", "=", "REG"),
            ("position", "=", "QB"),
            ("week", "<=", w),
        ],
    )
    g = pd.read_parquet(
        RAW / "sched.parquet",
        filters=[("season", "=", t), ("game_type", "=", "REG"), ("week", "<=", w)],
    )
    s = pd.concat(
        [
            g.rename(columns={side + "_qb_id": "player_id"})[["player_id", "week"]]
            for side in ["home", "away"]
        ]
    )
    z = a.merge(s.assign(start=1), on=["player_id", "week"], how="left")
    z["pts"] = (z.fantasy_points_ppr.fillna(0) - 0.5 * z.receptions.fillna(0)).clip(0)
    z["db"] = z.attempts.fillna(0) + z.sacks_suffered.fillna(0)
    base = z[
        z.start.isna()
        & z.player_id.isin(s.player_id.value_counts().loc[lambda v: v >= 3].index)
    ]
    return {
        n: base[base.db < n].groupby("player_id").pts.agg(["sum", "size"])
        for n in (10, 20, 100)
    }


def recode(d, key, w, n):
    if n == 0:
        return d
    a = d.copy()
    dropped = pd.concat(
        [removals(t, w)[n].assign(t=t).reset_index() for t in a.t.unique()]
    )
    exclude = (
        dropped.set_index(book.KEY)
        .reindex(pd.MultiIndex.from_frame(a[book.KEY]))
        .fillna(0)
    )
    for col, g in [(key, "n"), ("now" + key, "g")]:
        p = a[col] * a[g] - exclude["sum"].values
        weight = a[g] - exclude["size"].values
        assert np.all(weight >= -0.00001) and p.min() >= -0.0001
        a[col] = p.clip(lower=0) / weight.clip(lower=0.01)
    a["n"] -= exclude["size"].values
    return a


def coeff(a, key):
    a = a.assign(m=1 / a.groupby(["player_id", a.t + a.h]).h.transform("size"))
    g = a.games.values
    s = a["total" + key].values / np.maximum(1, g)
    r = om.LV[key]["QB"]
    above = (s > r) * 1.0
    cap = max(24.0, float((s - r).max()) + 1)
    x = om.design(a, key, "QB")
    coeff = [
        om.fit(x, v, b * a.m.values, pen)
        for v, b, pen in [
            (above, g / 12, 3),
            (np.maximum(0, s - r) / cap, g / 12 * above, 1),
        ]
    ]
    return np.array(coeff), cap


def fit(q, g, n, key, season, pars, jobs, recalibrate=None):
    lg = "sf" if key == "100" else "1qb"
    c, cap, k, beta, cfg = pars
    if recalibrate is None:
        new, lim = coeff(recode(g, key, 14, n), key)
        np.testing.assert_allclose(lim, cap, atol=0.0001)
    else:
        (new, lim), k = recalibrate
    if not n and recalibrate is None:
        np.testing.assert_allclose(c[2:], new, atol=0.0001)
    p, game, _, _ = state(q, lg, c, cap, False)
    pos = pd.MultiIndex.from_product(
        [q.player_id, range(1, 6)], names=["player_id", "h"]
    )
    role = jobs.reindex(pos)
    direct = role.direct2.values.reshape(-1, 5)
    first = role.iloc[::5]
    target = retention(
        direct,
        direct[:, 0:1],
        first.opener2.values[:, None],
        first.starts.values[:, None],
        first.recent_n.values[:, None],
    )
    target[~(q.exp.between(0, 2) & ~q.medical)] = np.nan
    p, m = exposure(p, (game - 1) / 16, target)
    game = 1 + 16 * m
    _, _, hit, margin = state(
        recode(q, key, 14, n), lg, np.vstack([c[:2], new]), lim, False
    )
    val = p * game * hit * margin * k
    val *= 1 + beta * np.maximum(0, 1 - val / 2)
    if recalibrate is not None:
        return val
    if cfg:
        st = (
            q[["player_id", "pos"]]
            .copy()
            .assign(
                age=q.age + 1,
                hit=hit[:, -1],
                margin=margin[:, -1],
                survival=p[:, -1],
                games_if_active=game[:, -1],
                par=(p * game * hit * margin)[:, -1],
                k=k,
                beta=beta,
                live=val @ W,
            )
        )
        val *= extend(st, cfg)[0][:, None]
    return val


def grid(early):
    import retention_data as rd

    if early:
        _, g, _, _ = rd.context(
            2015, pd.DataFrame(columns=["gsis_id", "pos", "draft_class"]), "QB"
        )
    else:
        from unittest.mock import patch

        with patch.object(om, "NOW", 2025):
            g, _ = om.panel(
                14,
                pd.DataFrame(columns=["player_id", "pick", "exp", "pos"]),
                expanded=True,
            )
        g = g[g.g + g.prev >= 4]
    return g[g.pos == "QB"].copy()


def run(stage):
    early = stage == "early"
    rules = (
        [(n, s) for n in [10, 20, 100] for s in [0.125, 0.25, 0.5, 0.75, 1.0]]
        if early
        else [json.loads(LOCK.read_text())["rule"]]
    )
    jobs = pd.read_parquet(Y / f"roles-{stage}.parquet").set_index(
        ["t", "player_id", "h"]
    )
    with open(Y / f"{stage}.pkl", "rb") as f:
        params = pickle.load(f)
    g = grid(early)
    scores = []
    out = []
    for lg in LG:
        v = panel(stage, lg)
        d = v[mask(v, "starter")].copy().reset_index(drop=True)
        old = book.arr(d, "base")
        prices = np.tile(old, (len(rules), 1, 1))
        for t, q in d.groupby("t"):
            tr = g[g.t + g.h < t]
            a = {
                n: fit(q, tr, n, om.RULE[lg][0], t, params[lg, t], jobs.loc[t])
                for n in sorted({0, *[k[0] for k in rules]})
            }
            wt = np.tile(q.weight.values[:, None], (1, 5))
            wt[q.exp.eq(2), 4] = 0
            wt[q.exp.eq(3), 3:] = 0
            for j, (n, s) in enumerate(rules):
                prices[j, q.index] += s * (a[n] - a[0]) * (1 - wt)
        prices = prices.clip(0)
        if early:
            gain, _, _, b, z, y = book.combine(decisions(d, v, prices))
            scores.append(
                np.array(
                    [
                        means(d, gain),
                        means(d, (z - y[:, None]) ** 2 - (b - y)[:, None] ** 2),
                    ]
                ).T
            )
        else:
            out.extend(evaluate(lg, v, "starter", ["relief"], None, custom=(d, prices)))
            jackson = "00-0034796"
            meta = (
                pd.read_parquet(RAW / "players.parquet")
                .drop_duplicates("gsis_id")
                .set_index("gsis_id")
            )
            assert meta.at[jackson, "display_name"] == "Lamar Jackson"
            keep = d.player_id.ne(jackson)
            r = decisions(
                d[keep].reset_index(drop=True), v[v.pid != jackson], prices[:, keep]
            )
            print(
                lg,
                "no Jackson",
                means(d[keep].reset_index(drop=True), book.combine(r)[0]),
            )
    if early:
        gain, mse = np.mean(scores, 0).T
        ok = mse <= 0
        j = min(
            np.flatnonzero(ok) if ok.any() else range(len(rules)),
            key=lambda i: (-gain[i], mse[i]),
        )
        cfg = dict(
            rule=rules[j],
            eligible=bool(ok[j]),
            gain=round(gain[j], 6),
            delta_mse=round(mse[j], 6),
        )
        print(cfg, np.round(np.column_stack([rules, *scores]), 2))
        assert not LOCK.exists() or json.loads(LOCK.read_text())["rule"] == list(
            cfg["rule"]
        )
        LOCK.write_text(json.dumps(cfg, indent=2) + "\n")
    else:
        pd.DataFrame(out).drop(columns=["sample", "h"]).rename(
            columns={"class_lo": "base_lo", "class_hi": "base_hi", "classes": "bases"}
        ).round(6).to_csv(HERE / "relief.csv", index=False)


if __name__ == "__main__":
    run(sys.argv[1])
