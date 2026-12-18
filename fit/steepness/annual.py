"""Week 14 price and binary outcomes. Run with LEVEL_STUDY=own and the same RAW as level_check."""

import os
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from scipy.special import expit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "level_check"))
from forward import discount, truth, values
from thresholds import SETS, K, om, replace

DATES = {
    2020: "2020-12-17",
    2021: "2021-12-17",
    2022: "2022-12-16",
    2023: "2023-12-15",
    2024: "2024-12-13",
}
TABLES = ["live", "raw"]
W = 1.08 ** -np.arange(5)


def labels(s, ids, years, rule, lv):
    ix = pd.MultiIndex.from_arrays([ids, years])
    a = s.reindex(ix)
    hits = a[rule] > a.g * a.pos.map(lv)
    ranks = s.groupby(["season", "pos"])[rule].rank(ascending=False, method="min")
    return hits.to_numpy(float), ranks.reindex(ix).le(24).to_numpy(float)


def events(b, s, t, lg):
    train = b[b.t + b.h < t].copy()
    train["w"] = 1 / train.groupby(["player_id", train.t + train.h, "pos"]).h.transform(
        "size"
    )
    d = b[b.t == t].copy()
    d["any_hit"] = d["any_top"] = np.nan
    for i, r in enumerate(om.RULE[lg], 1):
        for g in [train, d]:
            ix = g.h == i
            if not ix.any():
                continue
            hit, top = labels(s, g.player_id[ix], (g.t + g.h)[ix], r, om.LV[r])
            g.loc[ix, "hit"] = hit
            g.loc[ix, "top"] = top
    for pos in om.POS:
        tr = train[train.pos == pos]
        for r in sorted(set(om.RULE[lg])):
            te = d[(d.pos == pos) & (d.h.map(lambda h: om.RULE[lg][h - 1]) == r)]
            if te.empty:
                continue
            X, T = om.design(tr, r, pos), om.design(te, r, pos)
            w = tr.w.to_numpy()
            g = tr.games.to_numpy()
            hit, top = labels(s, tr.player_id, tr.t + tr.h, r, om.LV[r])

            def pred(y, w=w, q=3, X=X, T=T):
                return expit(T @ om.fit(X, y, w, q))

            d.loc[te.index, "proxy"] = pred((g > 0) * 1.0, q=4) * pred(hit, w * g / 12)
            d.loc[te.index, "phit"] = pred(hit)
            d.loc[te.index, "ptop"] = pred(top)
        # One label per complete five-year run, no independence assumption.
        tr = tr[tr.t + 5 < t]
        te = d[(d.pos == pos) & (d.h == 1)]
        x = tr[tr.h == 1]
        if x.empty or t > 2020:
            continue
        r = om.RULE[lg][0]
        for target in ["hit", "top"]:
            y = tr.groupby(["player_id", "t"])[target].transform("max").loc[x.index]
            fit = om.fit(om.design(x, r, pos), y.values, np.ones(len(x)), 3)
            d.loc[te.index, "any_" + target] = expit(om.design(te, r, pos) @ fit)
    return d[["hit", "top", "proxy", "phit", "ptop", "any_hit", "any_top"]]


def snapshots(cur, weekly):
    sched = pd.read_parquet(Path(os.environ["RAW"]) / "sched.parquet")
    for t, date in DATES.items():
        games = sched[
            (sched.season == t)
            & (sched.week == 15)
            & (sched.gameday.astype(str) < date)
        ]
        a = weekly.copy()
        if len(games):
            assert len(games) == 1
            data = pd.read_parquet(
                Path(os.environ["RAW"]) / f"stats_player_week_{t}.parquet",
                columns=["game_id", "player_id"],
            )
            played = data.loc[data.game_id == games.game_id.iloc[0], "player_id"]
            add = (a.season == t) & (a.week == 15) & a.player_id.isin(played)
            assert add.any()
            # Include the already completed Thursday game only in the current
            # input window. Training labels end in t-1 and do not change.
            a.loc[add, "week"] = 14
        with patch.object(om, "weekly", return_value=a):
            b, _ = om.panel(14, cur)
        yield t, b


def run(out, ref):
    assert "raw" in SETS
    cur = pd.read_csv(K / "current/dynasty_title.csv")
    b, s = om.panel(14, cur)
    snap = dict(snapshots(cur, om.weekly()))
    for lg in om.RULE:
        truthv = truth(lg)

        def rows(z, t, truthv=truthv, lg=lg):
            d = z.loc[z.t == t, ["player_id", "t", "pos", "h"]].copy()
            d["season"] = d.t + d.h
            d["v"] = values(truthv, d.player_id, d.season)
            f = om.project(z, lg, t)
            d["par"] = f.values[f.index.get_indexer(d.player_id), d.h.values - 1]
            return d

        for name in TABLES:
            with replace(name):
                hist = pd.concat([rows(b, t) for t in range(2014, 2025)])
                prices = []
                market = []
                x = s.reset_index()
                r = om.RULE[lg][0]
                x = x[x.season >= 2015]
                p = (x[r] - x.g * x.pos.map(om.LV[r])).clip(lower=0).values
                y = values(truthv, x.player_id, x.season)
                for t in range(2016, 2025):
                    ix = x.season < t
                    k = p[ix] @ y[ix] / (p[ix] @ p[ix])
                    beta = discount(hist[hist.season < t], "par", k)

                    def price(d, k=k, beta=beta):
                        f = d.par * k
                        d["f"] = f * (1 + d.pos.map(beta) * (1 - f / 2).clip(lower=0))
                        return d.drop(columns="par")

                    d = price(hist[hist.t == t].copy()).join(events(b, s, t, lg))

                    def complete(z, t=t, price=price, rows=rows):
                        # A future target row supplies only covariates and h.
                        # project trains on outcomes before t. No missing
                        # future label ever enters a reported score.
                        now = z[(z.t == t) & (z.h == 1)]
                        missing = [now.assign(h=h) for h in range(2026 - t, 6)]
                        panel = pd.concat([z, *missing], ignore_index=True)
                        full = price(rows(panel, t))
                        assert len(full) == 5 * len(now)
                        total = (full.f * W[full.h - 1]).groupby(full.player_id).sum()
                        full["price5"] = full.player_id.map(total)
                        full["exp"] = full.player_id.map(now.set_index("player_id").exp)
                        return full[full.season <= 2025]

                    if t > 2020:
                        full = complete(b)
                        np.testing.assert_allclose(full.f, d.f)
                        d[["price5", "exp"]] = full[["price5", "exp"]].values
                    else:
                        d["exp"] = b.loc[d.index, "exp"]
                        d["price5"] = (
                            (d.f * W[d.h - 1]).groupby(d.player_id).transform("sum")
                        )
                    prices.append(d)
                    if t in snap:
                        market.append(complete(snap[t]))
                a = pd.concat(prices, ignore_index=True)
                assert a.drop(columns=["any_top", "any_hit"]).notna().all().all()
                a["any_hit"] = a.groupby(["player_id", "t"]).any_hit.transform("max")
                a["any_top"] = a.groupby(["player_id", "t"]).any_top.transform("max")
                old = (
                    pd.read_parquet(ref / f"vet_{lg}.parquet")
                    .query("t<2026")
                    .set_index(["player_id", "t"])
                    .sort_index()
                )
                q = (
                    a[["f", "v"]]
                    .mul(W[a.h - 1], axis=0)
                    .groupby([a.player_id, a.t])
                    .sum()
                )
                pd.testing.assert_index_equal(q.index, old.index)
                np.testing.assert_allclose(q, old[[name, "v"]], atol=1e-7)
                a.to_parquet(out / f"vet_{lg}_{name}.parquet")
                pd.concat(market, ignore_index=True).to_parquet(
                    out / f"dated_{lg}_{name}.parquet"
                )
                print(lg, name, len(a), "matched", flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
