"""Invariants for the offline replay."""

import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import shape, reception_points, values, calibrate
from components import ridge_many
from evaluate import panels, ARMS


def test_premium_only_for_te():
    d = pd.DataFrame(dict(pos=["WR", "RB", "TE", "TE", "TE"], rule=["125", "100", "125", "100", "50"]))
    f = pd.DataFrame(dict(via_pass=[5.0] * 5, via_run=[2.0] * 5, rec=[4.0] * 5))
    np.testing.assert_allclose(reception_points(d), [0.5, 0.5, 1.25, 1, 0.5])
    np.testing.assert_allclose(shape(d, f)[0], [7, 7, 10, 9, 7])


def test_weighted_persistence():
    train = np.array([[0, 0], [1, 0], [2, 0]], float)
    pred = ridge_many(
        train, np.array([0, 1, 2]), np.ones(3), np.array([[1.0, 100], [2.0, 100]]), [0.01, 10000]
    )
    assert np.allclose(pred[0], 1)
    assert pred[1, 0] > 1.98 and pred[1, 1] < 1.001


def test_scales_and_zero_appearance():
    d = pd.DataFrame(
        dict(
            league=["sf"] * 3,
            pos=["WR"] * 3,
            player_id=["a", "b", "a"],
            t=[2021] * 3,
            h=[1, 1, 2],
            truth=[20.0, 0.0, 0.0],
            rate=[1.0] * 3,
            gamehat=[10.0] * 3,
            games=[8, 0, 0],
            slope=[0.1] * 3,
            disc=[-0.5] * 3,
            title=[1, 0, 0],
            **{k: [10.0] * 3 for k in ARMS}
        )
    )
    p = dict(panels(d))
    assert len(p["PAR/g"]) == 1 and p["PAR/g"].truth.iat[0] == 2.5
    assert len(p["PAR"]) == 2 and p["PAR"].live.iat[1] == 10
    assert np.isclose(p["trade"].live.iat[0], 0.75 * (1 + 1 / 1.08))
    assert np.isclose(p["cumPAR"].live.iat[0], 10 * (1 + 1 / 1.08))


def test_calibration_never_uses_unfinished_labels():
    q = pd.DataFrame(
        dict(
            pos=["TE"] * 6,
            rule=["125"] * 6,
            rate=np.ones(6),
            lv=8.0,
            pick=50.0,
            age=25.0,
            exp=2.0,
            w=1.0,
            h=[1, 1, 2, 1, 1, 1],
            games=12.0,
            truth=20.0,
            t=[2014, 2015, 2015, 2016, 2017, 2018],
        )
    )
    d = pd.DataFrame(dict(via_pass=np.arange(6.0) + 2, via_run=0.0, rec=3.0, targets=4.0, carries=0.0))
    a = calibrate(q, d)
    q.loc[q.t + q.h >= 2017, "truth"] = 1000.0
    b = calibrate(q, d)
    for k in a:
        np.testing.assert_allclose(a[k][3:5], b[k][3:5])
