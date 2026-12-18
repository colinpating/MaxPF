"""Fictitious rows, no player archive needed."""

import numpy as np
import pandas as pd
from longrun import GRID, actuals, factors, ratio


def fixture():
    return pd.DataFrame(
        {
            "player_id": ["a", "a", "b", "c", "d"],
            "age": [22, 24, 22, 28, 24],
            "pos": ["WR", "WR", "WR", "WR", "RB"],
            "y5": [5.0, 8.0, 4.0, 5.0, 7.0],
            "y10": [20.0, 13.0, 8.0, 6.0, 7.0],
        }
    )


def test_self_deletion_and_unknown_future():
    a = fixture()
    z = a.iloc[[0, 1]].copy()
    f = factors(a, z)
    b = a.iloc[2:]
    expected = factors(b, z.assign(y5=np.nan, y10=np.nan))
    for key in GRID:
        np.testing.assert_allclose(f[key], expected[key])
    np.testing.assert_allclose(f["league"], 21 / 16)
    np.testing.assert_allclose(f["pos", 0, "raw"], 14 / 9)
    np.testing.assert_allclose(f["pos", 0, "relative"], (14 / 9) / (21 / 16))
    np.testing.assert_allclose(f["band", 0, "raw"], [2, 14 / 9])


def test_local_and_parent_shrinkage():
    a = fixture()
    f = factors(a, a.iloc[[0]])
    parent = (14 + 50 * 21 / 16) / (9 + 50)
    assert 1 < parent < 14 / 9
    np.testing.assert_allclose(f["band", 50, "raw"], (8 + 50 * parent) / 54)
    np.testing.assert_allclose(
        f["2", 0, "raw"], (8 + 6 * np.exp(-4.5)) / (4 + 5 * np.exp(-4.5))
    )
    np.testing.assert_allclose(
        ratio(np.array([[0, 3], [-1, 4], [8, -5]]), 1.2), [1.2, 1.2, 0.0]
    )


def test_annual_outcomes_absence_negative_and_tenth_year():
    d = fixture().iloc[[0]][["player_id"]].assign(start=2016)
    y = pd.Series(
        [2.0, -1.0, 4.0],
        index=pd.MultiIndex.from_tuples([("a", 2016), ("a", 2020), ("a", 2025)]),
    )
    q = actuals(d, y)
    np.testing.assert_allclose(q.y5, 2 - 1.08**-4)
    np.testing.assert_allclose(q.y10, 2 - 1.08**-4 + 4 * 1.08**-9)
