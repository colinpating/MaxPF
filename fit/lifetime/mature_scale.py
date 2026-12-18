"""Temporal check using only already completed ten-season veteran labels at each Week 14."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd
from chain import LG, W, panel, predict
from score import calibration, outcomes, history
from horizon import X, H, data, price, scale, report, matrix, actual_array


def earlier(folder, lg):
    early = pd.concat([pd.read_csv(folder / "vintage" / f"{lg}_{t}.csv") for t in (2002, 2003, 2004)])
    v = early.set_index(["pid", "season"]).d_title * 100
    assert v.index.is_unique and set(early.season) == {2002, 2003, 2004}
    return pd.concat([v, outcomes(folder, lg)])


def crossfit(b, grid, base, first):
    # Recreate early inputs at the historical Week 14. Train as of the confirmation date
    # with no records for the fold's players. Only the scale uses these predictions.
    d = b[b.t.between(first, base - 11)].copy()
    assert (d.t + 10 < base).all()
    fold = pd.util.hash_pandas_object(d.player_id, index=False) % 5
    train = grid[grid.t + grid.h < base]
    rows = []
    for _, g in d.groupby(fold):
        q = train[~train.player_id.isin(g.player_id)]
        # predict() uses t solely as a selection key and outcome cutoff. Features are frozen.
        # Its input needs unique forecast rows, not unique player IDs across historical bases.
        key = g.player_id + ":" + g.t.astype(str)
        pred = predict(g.assign(player_id=key, t=base), q, base, 5)
        rows.append(pred)
    v = pd.concat(rows, ignore_index=True)
    d["start"] = d.t + 1
    d["row"] = d.player_id + ":" + d.t.astype(str)
    return d, v


def run(folder, first=2001):
    b, grid, s = panel(folder)
    tr = {lg: earlier(folder, lg) for lg in LG}
    test = {lg: data(folder, lg)[1] for lg in LG}
    chunks = {lg: [] for lg in LG}
    for base in [2013, 2014, 2015]:
        d, forecast = crossfit(b, grid, base, first)
        for lg in LG:
            truth = tr[lg]
            truth = truth[truth.index.get_level_values(1) < base]
            # Same historical annual rate and low-price adjustment as the test rows.
            k, beta = calibration(lg, truth, s, history(folder, lg), base)
            p = matrix(forecast[forecast.lg == lg], d.assign(player_id=d.row), k, beta)
            old = d.copy()
            old[X] = np.column_stack([p[:, :h] @ W[:h] for h in H])
            old["y10"] = actual_array(old, truth, 10) @ W[:10]
            g = test[lg].query("start==@base+1")
            print(lg, base, len(old), scale(old, g), flush=True)
            chunks[lg].append(price(g, scale(old, g, True)))
    for lg in LG:
        z = pd.concat(chunks[lg], ignore_index=True)
        report(lg, z, True)
        if first == 2001:
            z.to_parquet(folder / f"mature_scale_{lg}.parquet")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
    run(Path(sys.argv[1]), 2002)
