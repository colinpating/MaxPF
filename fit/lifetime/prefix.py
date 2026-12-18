"""No imputation. Use every actual season available, 5–10 seasons, for both forecasts."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd
from chain import W, LG
from score import outcomes, history, calibration, boot, value


def test(folder, lg):
    y = outcomes(folder, lg)
    s = pd.read_parquet(folder / "season.parquet")
    h = history(folder, lg)
    data = []
    for t in range(2013, 2021):
        k, b = calibration(lg, y, s, h, t)
        q = h[(h.t == t) & (h.h <= 2025 - t)].copy()
        q["v"] = value(q.par, k, b, q.pos) * W[q.h - 1]
        q["old"] = q.v.where(q.h <= 5, 0)
        q["actual"] = (
            y.reindex(pd.MultiIndex.from_arrays([q.player_id, q.t + q.h])).fillna(0).values * W[q.h - 1]
        )
        q["first"] = q.actual.where(q.h <= 5, 0)
        a = q.groupby(["t", "player_id", "pos"], as_index=False)[["v", "old", "actual", "first"]].sum()
        data.append(a)
    z = pd.concat(data)
    for label, a in [("complete", z[z.t <= 2015]), ("partial", z[z.t >= 2016]), *z.groupby("t")]:
        e = a[["old", "v"]].values - a.actual.values[:, None]
        tail = a.v - a.old
        base = a.old - a["first"]
        error = tail - (a.actual - a["first"])
        # Increase in MSE = own tail error minus MSE of no tail, plus cross term.
        own = (error**2 - (a.actual - a["first"]) ** 2).mean()
        cross = 2 * (tail * base).mean()
        np.testing.assert_allclose(own + cross, np.diff((e**2).mean(0))[0])
        print(
            lg,
            label,
            len(a),
            "RMSE",
            np.sqrt((e**2).mean(0)).round(4),
            "bias",
            e.mean(0).round(4),
            "CI",
            boot(e**2, a.t.values).flatten(),
            "tail and interaction",
            round(own, 3),
            round(cross, 3),
        )


if __name__ == "__main__":
    for lg in LG:
        test(Path(sys.argv[1]), lg)
