"""Common targets for the end-of-year-three, four and five continuation test."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from chain import LG, W
from reprice import actual_array, report, reprice
from score import calibration, get, history, outcomes, value
from vet_cal import train


def forecasts(folder, lg, d):
    s = pd.read_parquet(folder / "season.parquet")
    truth = outcomes(folder, lg)
    hist = history(folder, lg)
    d = d.reset_index(drop=True)
    a = actual_array(d, truth, 10)
    assert d.start.max() <= 2016
    np.testing.assert_allclose(a @ W[:10], d.y)
    periods = {}
    for cut in (3, 4, 5):
        d["zero" + str(cut)] = a[:, :cut] @ W[:cut]
        for t, g in d.groupby("start"):
            end = t + cut - 1
            if end not in periods:
                k, b = calibration(lg, truth, s, hist, end + 1)
                z = get(folder / f"end{end}.parquet", lg)
                assert z.t.eq(end).all()
                p = z.pivot(index="player_id", columns="h", values="par")
                pos = z[z.h == 1].set_index("player_id").pos.loc[p.index]
                x = value(p.values, k, b, pos)
                adj = reprice(train(hist, truth, k, b, end + 1), pos, x)["balanced"]
                periods[end] = [pd.DataFrame(v, index=p.index) for v in [x, adj]]
            for key, table in zip(["raw", "adjusted"], periods[end]):
                par = table.reindex(g.player_id).fillna(0).values[:, : 10 - cut]
                d.loc[g.index, key + str(cut)] = d.loc[g.index, "zero" + str(cut)] + par @ W[cut:10]
    return d


def run(folder, rook=False):
    early = []
    late = []
    for lg in LG:
        if rook:
            d = pd.concat(
                [pd.read_parquet(folder / f"rook_{key}_{lg}.parquet") for key in ("early", "confirm")]
            )
            start = 2012
        else:
            d = pd.read_parquet(folder / f"vet_{lg}.parquet").query("start<=2016")
            start = 2014
        z = forecasts(folder, lg, d)
        dev = z[z.start < start]
        methods = ["raw3", "raw4", "raw5"]
        early.append(dev[methods].sub(dev.y, axis=0) ** 2)
        late.append(z[z.start >= start])
    choice = np.sqrt(pd.concat(early).mean())
    print("development", choice, "best", choice.idxmin(), flush=True)
    for lg, g in zip(LG, late):
        report(
            lg,
            g,
            ["raw5", "raw3", "raw4", "zero3", "zero4", "zero5", "adjusted3", "adjusted4", "adjusted5"],
            "y",
            True,
        )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
