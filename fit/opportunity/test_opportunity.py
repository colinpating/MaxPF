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


def test_product_interactions_and_zero_volume():
    from attribution import split

    a = np.array([[3, 4, 5, 6], [10, 2, 0, 1]], dtype=float)
    b = np.array([[4, 1, 4, 0], [5, 2, 0, 1]], dtype=float)
    parts = split(a, b)
    assert np.allclose(parts[1], 0)
    np.testing.assert_allclose(parts, -split(b, a))


def test_expected_points_ignore_play_outcomes():
    from build import attach

    hist = pd.DataFrame(
        dict(kind=["rec"], field=[3], depth=[2], n=[100], yards=[635], catch=[59], td=[7])
    ).set_index(["kind", "field", "depth"])
    plays = hist.reset_index().assign(yardline_100=10, n=1, td=0, catch=0, yards=0)
    a = attach(plays, hist)
    b = attach(plays.assign(td=1, catch=1, yards=10), hist)
    cols = ["xrec", "xrun", "xry", "xcy", "xcatch"]
    np.testing.assert_allclose(a[cols], b[cols])
    assert a.rzrec.iat[0] == 1 and a.glrec.iat[0] == 0
    assert np.isclose(a.xrec.iat[0], 0.07)


def test_identical_rates_tie_under_all_loss_weights():
    from model import losses

    d = pd.DataFrame(
        dict(
            t=[2016],
            h=[1],
            games=[10.0],
            player_id=["test"],
            gamehat=[8.0],
            truth=[3.0],
            title=[1.0],
            disc=[-0.5],
            slope=[0.1],
        )
    )
    assert np.allclose(losses(d, np.array([[1.0, 1.0]])), [1, 1])


def test_reception_weights_and_subsequent_years():
    from live import om
    from model import reception_points

    for league in om.RULE:
        d = pd.DataFrame(
            [(r, p) for r in om.RULE[league] for p in ("TE", "WR", "RB")], columns=["rule", "pos"]
        )
        actual = reception_points(d).values.reshape(5, 3)
        assert np.all(actual[:, 1:] == 0.5)
        assert np.allclose(actual[:, 0], [1.25, 1, 1, 1, 1] if league == "sf" else [0.5] * 5)


def test_components_ignore_unfinished_labels(monkeypatch):
    import components as c

    b = pd.DataFrame(
        dict(
            player_id=["a", "b", "c", "d"],
            pos="RB",
            t=[2012, 2012, 2013, 2014],
            h=[1, 2, 1, 1],
            w=1.0,
            games=10.0,
        )
    )
    labels = pd.DataFrame(
        dict(
            g=[10.0] * 4,
            drop=350.0,
            rush=260.0,
            routes=180.0,
            snapdrop=350.0,
            snaptargets=40.0,
            carries=125.0,
            receptions=30.0,
            targets=40.0,
            receiving_yards=300.0,
            rushing_yards=500.0,
            receiving_tds=1.0,
            rushing_tds=5.0,
        )
    )
    monkeypatch.setattr(c, "profiles", lambda b: (labels,))
    monkeypatch.setattr(c, "inputs", lambda *args: pd.DataFrame({"x": [1.0, 1.0, 2.0, 3.0]}))

    def predict():
        return c.predict(b, 2014, {"test": (0.55, 0.2, 1)})

    a = predict()
    labels.loc[1:, "rushing_yards"] = 1000.0
    pd.testing.assert_frame_equal(a, predict())
    labels.loc[0, "rushing_yards"] = 625.0
    assert predict().ypc.iat[0] > a.ypc.iat[0]
