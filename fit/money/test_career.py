"""Checks independent of the private prospect checkout and of weekly downloads."""

from pathlib import Path
import sys
import json

import numpy as np
import pandas as pd

K = Path(__file__).resolve().parents[1] / "ktc"
sys.path.insert(0, str(K))
import one_method as om


def test_career_table():
    table = json.loads((K / "career.json").read_text())
    for lg, rows in table.items():
        assert set(rows["live"]) == set(om.POS)
        for group in rows.values():
            for curve in group.values():
                assert set(curve) == set(map(str, range(16, 60)))
                assert all(np.isfinite(f) and f > 0 for f in curve.values())
        # Use age entering the first forecast year and the player's own exclusion.
        pid, curve = next(iter(rows["excluded"].items()))
        actual = om.career_scale(lg, ["QB", "WR"], [33.9, 22.1], [pid, None])
        np.testing.assert_allclose(actual, [curve["33"], rows["live"]["WR"]["22"]])


def test_annual_totals_on_board():
    frame = pd.read_csv(K.parents[1] / "data/prospect_model_2027.csv")
    for lg, field in [("sf", "title_tep_sf"), ("1qb", "title_1qb")]:
        annual = frame[[f"title_points_{lg}_{i}" for i in range(1, 6)]]
        np.testing.assert_allclose(
            annual.values @ (1.08 ** -np.arange(5)),
            100 * frame[field],
            rtol=0,
            atol=0.000051,
        )
