"""Small checks for chronology, discounting and cohort accounting."""

import numpy as np
import pandas as pd
from cause import split
from chain import W
from production_check import options
from reprice import add_prices, reprice
from vet_cal import train


def test_training_cut_and_repeated_horizons():
    # Base 2012, only the 2011 result has matured. Forecast rows can share it.
    q = pd.DataFrame(
        dict(
            player_id=["a"] * 4, pos=["QB"] * 4, t=[2010, 2009, 2011, 2011], h=[1, 2, 1, 6], par=[1, 2, 3, 4]
        )
    )
    truth = pd.Series([5.0, 1000.0], index=pd.MultiIndex.from_tuples([("a", 2011), ("a", 2012)]))
    z = train(q, truth, 0.5, {"QB": 0}, 2012)
    np.testing.assert_allclose(z.p, [0.5, 1.0])
    np.testing.assert_allclose(z.v, [5.0, 5.0])
    np.testing.assert_allclose(z.w, W[:2])


def test_completed_prefix_includes_absences_but_no_estimates():
    d = pd.DataFrame(dict(player_id=["a", "b"], start=[2023, 2024]))
    truth = pd.Series(
        [2.0, -1.0, 10000.0], index=pd.MultiIndex.from_tuples([("a", 2023), ("a", 2025), ("b", 2026)])
    )
    a = np.ones((2, 10))
    z = add_prices(d, truth, a, {"same": a}, "same")
    np.testing.assert_allclose(z.yp, [2 - W[2], 0])
    np.testing.assert_allclose(z.same, [W[:3].sum(), W[:2].sum()])
    assert np.isnan(z.loc[1, "y3"]) and z.y5.isna().all()
    assert np.isclose(z.loc[0, "y3"], z.loc[0, "yp"])
    assert np.allclose(z.v10, W[:10].sum())


def test_unchanged_when_calibrated_and_no_upward_adjustment():
    z = pd.DataFrame(dict(pos=["WR", "WR"], h=[1, 2], year=[1, 2], p=[1.0, 5.0], v=[1.0, 5.0], w=W[:2]))
    x = np.arange(20.0).reshape(2, 10)
    for v in reprice(z, ["WR", "TE"], x).values():
        np.testing.assert_allclose(v, x)
    for v in options(z.assign(v=z.v * 1.4), ["WR", "TE"], x).values():
        assert (v <= x).all() and (v >= 0).all()


def test_accounting_under_zero_survivors():
    g = pd.DataFrame(
        dict(
            w=[0.5],
            k=[0.5],
            survival=[0.5],
            n=[3.0],
            good=[2.0],
            par=[6.0],
            active=[0],
            g=[0],
            ok=[0],
            earned=[0],
            price=[2.5],
            real=[0],
        )
    )
    a = split(g)
    assert np.all(a[:4] > 0)
    np.testing.assert_allclose(a.sum(), 2.5)
