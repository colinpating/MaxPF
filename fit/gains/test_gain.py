"""Offline checks of the research harness. python -m pytest fit/gains"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from redux import trends, scores, augment, om


def test_trend_date_and_direction():
    d = pd.DataFrame(
        dict(player_id=["a"] * 3 + ["b"] * 2, season=[2021] * 5, week=[1, 2, 3, 1, 2], pts=[0, 9, 600, 9, 0])
    )
    a = trends(d, 2, "pts")
    assert a.loc[("a", 2021), "d1"] == 0.5
    assert np.allclose(a.iloc[0], -a.iloc[1])
    d.loc[d.week == 3, "pts"] = -600
    pd.testing.assert_frame_equal(a, trends(d, 2, "pts"))


def test_knots_unchanged():
    x = np.arange(30).reshape(2, 15).astype(float)
    extra = pd.DataFrame({"d3_125": [1.0, 2.0]})
    new = augment(x, extra, "125", 3, 0.2)
    n = len(om.KNOTS)
    assert np.array_equal(x[:, -n:], new[:, -n:])
    assert np.allclose(new[:, -n - 1], [0.2, 0.4])


def test_no_current_or_future_discount_labels(monkeypatch):
    # Change a label that has not finished at the cutoff. Scores should change, forecasts must not.
    h = pd.DataFrame(
        dict(
            player_id=["x", "y", "x", "x"],
            t=[2018, 2019, 2020, 2020],
            h=[1, 1, 1, 2],
            pos=["WR"] * 4,
            exp=[1, 1, 3, 3],
            age=[22, 22, 24, 24],
            live=[1.0] * 4,
            v=[2.0, 20.0, 1.0, 3.0],
        )
    )
    monkeypatch.setattr(om, "rate", lambda *args: 1.0)
    whole = pd.DataFrame({"season": [2019]}).set_index("season")
    a = scores(h, whole, "sf", ["live"], 2020, 2021, 2022)
    h.loc[h.t + h.h >= 2020, "v"] = -10
    b = scores(h, whole, "sf", ["live"], 2020, 2021, 2022)
    assert np.isclose(a.v.iloc[0], 1 + 3 / 1.08)
    assert np.array_equal(a.live, b.live)
    assert not np.array_equal(a.v, b.v)
