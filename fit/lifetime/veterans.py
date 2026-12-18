"""Frozen forecast at Week 14. Score complete windows separately from estimated windows."""

from pathlib import Path
import sys
import pandas as pd
from chain import W
from score import get, history, actual, calibration, checkpoint, caps, describe, value, outcomes


def run(folder, lg):
    s = pd.read_parquet(folder / "season.parquet")
    truth = outcomes(folder, lg)
    hist = history(folder, lg)
    final = get(folder / "calendar.parquet", lg)
    k25, b25 = calibration(lg, truth, s, hist, 2026)
    rows = []
    for t in range(2009, 2025):
        q = hist[hist.t == t]
        d = q[q.h == 1][["player_id", "pos", "age", "exp"]].assign(start=t + 1)
        k, b = calibration(lg, truth, s, hist, t)
        par = q.pivot(index="player_id", columns="h", values="par").loc[d.player_id].values
        assert par.shape == (len(d), 10)
        pred = value(par, k, b, d.pos)
        a = actual(d, truth, 2025, final, k25, b25)
        d = d.assign(
            old=pred[:, :5] @ W[:5],
            new=pred @ W[:10],
            first=a[:, :5] @ W[:5],
            y=a @ W[:10],
            observed=min(10, 2025 - t),
        )
        d["tail"] = d.new - d.old
        rows.append(d)
    z = pd.concat(rows, ignore_index=True)
    # Early price-only control. No future outcomes enter it.
    means = z[z.start <= 2013].groupby("pos")["tail"].mean()
    z["constant"] = z.old + z.pos.map(means)
    z.to_parquet(folder / f"vet_{lg}.parquet", index=False)
    for i, j in [(2010, 2013), (2014, 2016), (2010, 2016), (2017, 2017), (2017, 2025), (2022, 2025)]:
        g = z[z.start.between(i, j)]
        print("VETERAN", lg, i, j, len(g), g.observed.sum(), flush=True)
        describe(g)
        if i == 2010 and j == 2016:
            caps(g, truth)
        if j == 2016:
            checkpoint(g, truth, folder, lg, s, hist)


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2])
