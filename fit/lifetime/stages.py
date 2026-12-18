"""Recreate annual components, separately from the price archives."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from chain import panel, predict


def main(folder):
    b, grid, _ = panel(folder)
    rows = []
    for t in range(2006, 2025):
        d = predict(b, grid, t, 5)
        baseline = pd.read_parquet(folder / f"week{t}.parquet")
        keys = ["lg", "player_id", "h"]
        np.testing.assert_allclose(
            d.set_index(keys).par.sort_index(), baseline[baseline.h <= 5].set_index(keys).par.sort_index()
        )
        rows.append(d)
    pd.concat(rows, ignore_index=True).to_parquet(folder / "stages.parquet")
    b, grid, _ = panel(folder, True)
    for t in [2010, 2011]:
        predict(b, grid, t, 10, True, historical=True).to_parquet(folder / f"end{t}.parquet")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
