"""Allow separate position slopes as a diagnostic and quantify the prize breakdown."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares


def diagnostic(a):
    cash = a.cash.to_numpy()
    points = a.pts.to_numpy()
    games = a.g.to_numpy()

    def residual(p):
        level, rate = p
        return cash - rate * np.maximum(0, points - games * level)

    # Multiple starts, same bounds and response as the linear title fit.
    runs = [
        least_squares(residual, [start, 3.7], bounds=([0, 37 * np.exp(-10)], [40, 37]))
        for start in (4, 9, 14, 19)
    ]
    return min(runs, key=lambda r: r.cost).x


def main(folder):
    rows = []
    for lg in ["sf", "1qb", "premium"]:
        for m in ["base", "exact", "mix"] + (
            ["league", "mixleague"] if lg == "1qb" else []
        ):
            d = pd.read_csv(folder / f"{lg}_{m}.csv")
            np.testing.assert_allclose(
                d.cash,
                d["first"] * 3700 + d.second * 1250 + d.third * 500 + d.high * 40,
                atol=1e-9,
            )
            np.testing.assert_allclose(d.cash / 37, d.payout * 100, atol=1e-9)
            for pos, g in d.groupby("pos"):
                level, k = diagnostic(g)
                avg = g[["first", "second", "third", "high", "playoffs", "cash"]].mean()
                rows.append(
                    dict(lg=lg, mode=m, pos=pos, n=len(g), level=level, rate=k, **avg)
                )
    pd.DataFrame(rows).to_csv(folder / "positions.csv", index=False)


if __name__ == "__main__":
    main(Path(os.environ["PAYOUT_OUT"]))
