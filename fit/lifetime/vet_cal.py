"""Rolling validation, never pricing a year with outcomes not yet final."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from chain import LG, K, W, om
from reprice import add_prices, report, reprice, select
from score import calibration, get, history, outcomes, value


def train(hist, truth, k, b, t):
    tr = hist[(hist.t + hist.h < t) & (hist.h <= 5)].copy()
    tr["year"] = tr.t + tr.h
    tr["v"] = truth.reindex(pd.MultiIndex.from_arrays([tr.player_id, tr.year])).fillna(0).values
    tr["p"] = value(tr.par, k, b, tr.pos)
    tr["w"] = W[tr.h - 1]
    return tr


def matrix(q, d, k, b):
    par = q.pivot(index="player_id", columns="h", values="par").loc[d.player_id].values
    return value(par, k, b, d.pos)


def build(folder, lg, method=None):
    s = pd.read_parquet(folder / "season.parquet")
    truth = outcomes(folder, lg)
    hist = history(folder, lg)
    rows = []
    for t in (range(2009, 2012) if method is None else range(2013, 2025)):
        k, b = calibration(lg, truth, s, hist, t)
        q = hist[hist.t == t]
        d = q[q.h == 1][["player_id", "pos", "age", "exp"]].assign(start=t + 1)
        pred = matrix(q, d, k, b)
        variants = reprice(train(hist, truth, k, b, t), d.pos, pred)
        r = add_prices(d, truth, pred, variants, method or "raw", 2012 if method is None else 2025)
        rows.append(r)
    z = pd.concat(rows, ignore_index=True)
    if method:
        old = pd.read_parquet(folder / f"vet_{lg}.parquet").query("start>=2014")
        np.testing.assert_allclose(z.v5, old.old)
        np.testing.assert_allclose(z.v10, old.new)
        z.to_parquet(folder / f"vc_{lg}.parquet")
    return z


def live(folder, lg, method):
    b0, whole = om.panel(14, pd.read_csv(K / "current/dynasty_title.csv"))
    k = om.rate(whole, lg)
    b = om.discounts(b0, lg, k)
    d = pd.read_parquet(folder / f"page_{lg}.parquet").query("r==0").copy()
    pred = matrix(get(folder / "live.parquet", lg), d, k, b)
    np.testing.assert_allclose(pred[:, :5] @ W[:5], d.v5)
    tr = train(history(folder, lg), outcomes(folder, lg), k, b, 2026)
    z = reprice(tr, d.pos, pred)[method]
    d["c5"] = z[:, :5] @ W[:5]
    d["c10"] = z[:, :10] @ W[:10]
    for name, g in [("roster", d), *d.groupby("pos")]:
        print(lg, name, len(g), g[["v5", "c5", "c10"]].mean().round(4).values)


def run(folder):
    method = select([build(folder, lg) for lg in LG])
    print("veteran", method, flush=True)
    for lg in LG:
        z = build(folder, lg, method)
        print(lg)
        for i, j, h in [(2014, 2016, "y5"), (2017, 2021, "y5"), (2022, 2025, "yp")]:
            d = z[z.start.between(i, j)]
            report("cal", d, ["raw", method], h, True)
            report("300", d.sort_values("v5").groupby("start").tail(300), ["raw", method], h)
            if h == "y5":
                report("length", d, ["v5", "v3", "v4", "c5", "c3", "c4"], h)
                if j == 2016:
                    report("length", d, ["v5", "v3", "v4", "c5", "c3", "c4"], "y10")
                    report("lifetime", d, ["c5", "c10", "v10"], "y10", True)
        live(folder, lg, method)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
