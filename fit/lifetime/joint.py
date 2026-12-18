"""Second specification for robustness. Fit and calibrate the entire ten-year panel jointly."""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
from chain import panel, predict, W
from score import calibration, get, boot, value, outcomes


def run(folder, lg):
    truth = outcomes(folder, lg)
    s = pd.read_parquet(folder / "season.parquet")
    hist = get(folder / "joint.parquet", lg)
    v = pd.read_parquet(folder / f"vet_{lg}.parquet")
    parts = []
    for start, g in v.groupby("start"):
        t = start - 1
        q = hist[hist.t == t].pivot(index="player_id", columns="h", values="par").loc[g.player_id].values
        k, b = calibration(lg, truth, s, hist, t, horizon=10)
        v10 = value(q, k, b, g.pos)
        parts.append(g.assign(joint=v10 @ W[:10], joint5=v10[:, :5] @ W[:5]))
    z = pd.concat(parts)
    for i, j in [(2010, 2013), (2014, 2016), (2017, 2025), (2022, 2025)]:
        g = z[z.start.between(i, j)]
        e = g[["old", "new", "joint5", "joint"]].values - g.y.values[:, None]
        print(
            lg,
            i,
            j,
            len(e),
            "old,extended,joint5,joint10",
            np.sqrt((e**2).mean(0)).round(4),
            "bias",
            e.mean(0).round(4),
            boot(e**2, g.start.values).flatten(),
        )
    # Reveal only the first nine, observed completely through 2016 base.
    v9 = []
    for t, g in v[v.start.between(2014, 2017)].groupby("start"):
        z9 = get(folder / f"week{t - 1}.parquet", lg)
        k, b = calibration(
            lg, truth, s, pd.concat([get(folder / f"week{y}.parquet", lg) for y in range(2006, t - 1)]), t - 1
        )
        p = z9.pivot(index="player_id", columns="h", values="par").loc[g.player_id].values[:, :9]
        y = sum(
            W[j] * truth.reindex(pd.MultiIndex.from_arrays([g.player_id, g.start + j])).fillna(0).values
            for j in range(9)
        )
        v9.append(np.column_stack([g.old, value(p, k, b, g.pos) @ W[:9]]) - y[:, None])
    print(lg, "observed 9 RMSE, bias", np.sqrt((np.vstack(v9) ** 2).mean(0)), np.vstack(v9).mean(0))


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if sys.argv[2] == "build":
        b, g, s = panel(folder)
        pd.concat([predict(b, g, t, 10) for t in range(2006, 2025)]).to_parquet(
            folder / "joint.parquet", index=False
        )
    else:
        run(folder, sys.argv[2])
