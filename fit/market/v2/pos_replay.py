"""Extend the paired SF 1.00/1.25 clean replay to the historical 1.50 catch rule."""

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "active"))
from sf_gap import Format, deal
from sim import solve


def build():
    lower = Path(os.environ["LOWER"])
    folder = Path(os.environ["T"])
    results = []

    class Rich(Format):
        def claims(self, own, seed, bids):
            return deal(self.pool, seed, "move:0.2:0.4")

    for y in range(2015, 2026):
        p = Rich("sf", y)
        with np.load(lower / "S" / f"sf{y}.npz") as z:
            a = p.source
            np.testing.assert_array_equal(z["pid"], a.pid)
            # Player scoring is linear in the reception bonus. Clip player-week
            # scores only after adding the extra quarter point.
            a.raw = a.raw + (a.raw - z["raw"])
            a.pts = a.raw.clip(min=0)
        p = Rich("sf", y)
        with np.load(lower / "O" / f"sf{y}.npz") as z:
            np.testing.assert_array_equal(z["pid"], p.pid)
            # Approximate projections by extending the same pregame change.
            p.exp = np.maximum(0, p.exp + (p.exp - z["exp"]))
            p.pre = p.pre + (p.pre - z["pre"])
        p.pool = Format("sf", y)
        p.pool.exp = p.exp.copy()
        p.pool.pre = p.pre.copy()
        p.pool.prep()
        results.append(
            solve(p, folder / f"rich-{y}.csv", 50173 + y * 251, 0.1, 0.2, 150)
        )
        print(y, flush=True)
    pd.concat(results).to_csv(folder / "sf150.csv", index=False)


if __name__ == "__main__":
    build()
