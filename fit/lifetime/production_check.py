"""Compare the correction on the exact production training history."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from chain import LG, W, panel, predict
from reprice import add_prices, report, reprice
from score import calibration, get, history, outcomes
from vet_cal import matrix, train


def options(tr, pos, pred):
    out = reprice(tr, pos, pred)
    return {
        f"{key}_{f}": pred + f * np.minimum(0, v - pred) for key, v in out.items() for f in [0.25, 0.5, 1.0]
    }


def develop(folder):
    scores = []
    s = pd.read_parquet(folder / "season.parquet")
    for lg in LG:
        truth = outcomes(folder, lg)
        hist = history(folder, lg)
        for t in range(2009, 2012):
            k, b = calibration(lg, truth, s, hist, t)
            q = hist[hist.t == t]
            d = q[q.h == 1][["player_id", "pos"]].assign(start=t + 1)
            p = matrix(q, d, k, b)
            variants = options(train(hist, truth, k, b, t), d.pos, p)
            z = add_prices(d, truth, p, variants, "raw_1.0", 2012)
            scores.append((z[list(variants)].sub(z.yp, axis=0)) ** 2)
    rmse = np.sqrt(pd.concat(scores).mean()).sort_values()
    print("downside", rmse.head(), flush=True)
    return rmse.index[0]


def production(folder):
    b, g, s = panel(folder, False, False)
    hist = pd.concat([predict(b, g, t, 5) for t in [*range(2014, 2025), 2026]], ignore_index=True)
    hist.to_parquet(folder / "production.parquet")


def run(folder):
    chosen = develop(folder)
    if not (folder / "production.parquet").exists():
        production(folder)
    s = pd.read_parquet(folder / "season.parquet")
    for lg in LG:
        truth = outcomes(folder, lg)
        for window in ["extended", "production"]:
            print(lg, window, flush=True)
            prod = window == "production"
            hist = get(folder / "production.parquet", lg) if prod else history(folder, lg)
            rows = []
            for t in ([*range(2016, 2025), 2026] if prod else range(2013, 2025)):
                k, b = calibration(lg, truth, s, hist, t, start=2015 if prod else 2005)
                q = hist[hist.t == t]
                d = q[q.h == 1][["player_id", "pos"]].assign(start=t + 1)
                p = matrix(q, d, k, b)
                tr = train(hist, truth, k, b, t)
                new = options(tr, d.pos, p)[chosen]
                if t == 2026:
                    d = d.assign(old=p @ W[:5], new=new @ W[:5])
                    roster = pd.read_parquet(folder / f"page_{lg}.parquet").query("r==0")
                    r = roster.merge(d, on=["player_id", "pos"], validate="1:1")
                    assert len(r) == len(roster)
                    np.testing.assert_allclose(r.old, r.v5, atol=1e-5)
                    for label, a in [("roster", r), *r.groupby("pos")]:
                        print(lg, label, len(a), a[["old", "new"]].mean().values.round(4))
                    continue
                rows.append(add_prices(d, truth, p, {"cal": new, "old": p}, "cal"))
            z = pd.concat(rows, ignore_index=True)
            for i, j in [(2014, 2016), (2017, 2021), (2022, 2025)]:
                d = z[z.start.between(i, j)]
                if len(d):
                    report("guard", d, ["old", "cal"], "yp", True)
                    if not prod and j == 2016:
                        report("guardlife", d, ["c5", "c10"], "y10")
                    if j == 2021:
                        report("guardlength", d, ["c5", "c3", "c4"], "y5")
                    if prod and j == 2021:
                        report("prodlength", d, ["old", "v3", "v4"], "y5")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
