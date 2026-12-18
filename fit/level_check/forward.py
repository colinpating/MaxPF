"""Refit all four veteran fits and both rate adjustments for each origin and table."""

import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from thresholds import PAYOUT, SETS, K, om, replace

# isort: split
from gains.redux import discount

SHIPPED = om.LV
W = 1.08 ** -np.arange(5)


def truth(lg):
    if PAYOUT:
        a = pd.read_csv(PAYOUT / f"{lg}_base.csv")
        assert len(a) == 6318 and not a.duplicated(["pid", "season"]).any()
        return a.set_index(["pid", "season"]).payout * 100
    a = pd.read_csv(K / f"replay_title_odds_{lg}.csv")
    assert len(a) == 6318
    return a.set_index(["pid", "season"]).d_title * 100


def values(v, pid, t):
    return v.reindex(pd.MultiIndex.from_arrays([pid, t])).fillna(0.0).values


def run(out, lg):
    v = truth(lg)
    c = pd.read_csv(
        K / ("current/dynasty_title" + ("_1qb" if lg == "1qb" else "") + ".csv")
    )
    b, s = om.panel(14, c)
    x = s.reset_index()
    x = x[x.season.between(2015, 2025)].copy()
    y = values(v, x.player_id, x.season)
    rates = []
    result = None
    for name in SETS:
        with replace(name):
            r = om.RULE[lg][0]
            p = np.maximum(0, x[r] - x.g * x.pos.map(om.LV[r])).values
            hist = []
            for t in [*range(2014, 2025), 2026]:
                f = om.project(b, lg, t)
                z = b.loc[b.t == t, ["player_id", "pos", "t", "h"]].copy()
                z["season"] = t + z.h
                z["v"] = values(v, z.player_id, z.season)
                z["par"] = f.values[f.index.get_indexer(z.player_id), z.h.values - 1]
                assert z.par.notna().all() and set(z.player_id) == set(f.index)
                hist.append(z)
            h = pd.concat(hist)
            cols = ["player_id", "pos", "t", "h", "v"]
            a = h[h.t >= 2016][cols].copy()
            a["before"] = 0.0
            for t, g in a.groupby("t"):
                keep = x.season < t
                k = (p[keep] @ y[keep]) / (p[keep] @ p[keep])
                past = h[h.season < t]
                adj = discount(past, "par", k)
                rates.append(dict(lg=lg, name=name, t=t, k=k, **adj))
                if t == 2026:
                    if not PAYOUT:
                        np.testing.assert_allclose(k, om.rate(s, lg))
                    print(lg, name, k, adj, flush=True)
                f = h.loc[g.index, "par"] * k
                a.loc[g.index, "before"] = f
                a.loc[g.index, name] = f * (
                    1 + g.pos.map(adj) * (1 - f / 2).clip(lower=0)
                )
            if not PAYOUT and SETS[name] == SHIPPED:
                match = c[c.method == "one"]
                f = a[a.t == 2026].pivot(index="player_id", columns="h", values=name)
                if out.name != "constant":
                    np.testing.assert_allclose(
                        f.loc[match.player_id],
                        match[[f"t{i}" for i in range(2027, 2032)]],
                        atol=1e-7,
                    )
            a = a.rename(columns={"before": name + "_before"})
            if result is None:
                result = a
            else:
                pd.testing.assert_frame_equal(result[cols], a[cols])
                result[name] = a[name]
                result[name + "_before"] = a[name + "_before"]
    assert not result.isna().any().any()
    measures = ["v", *SETS, *(k + "_before" for k in SETS)]
    result[measures] = result[measures].mul(W[result.h - 1], axis=0)
    result.groupby(["player_id", "pos", "t"], as_index=False)[
        measures
    ].sum().to_parquet(out / f"ablation_{lg}.parquet")
    z = result.groupby(["player_id", "pos", "t"], as_index=False)[["v", *SETS]].sum()
    z.to_parquet(out / f"vet_{lg}.parquet")
    pd.DataFrame(rates).to_csv(out / f"rates_{lg}.csv", index=False)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True, parents=True)
    for lg in om.RULE:
        run(out, lg)
    (out / "constant").mkdir(exist_ok=True)
    with patch.dict(om.RULE, sf=["125"] * 5):
        # Historical replay TE scoring for all five years. No comparison to current page.
        run(out / "constant", "sf")
