"""Small checks for the ten-year comparisons. No archived rows needed."""

import numpy as np
import pandas as pd
import pytest
from horizon import exact, scale, price, stats, X, PRICE


def example():
    a = pd.DataFrame(
        dict(
            player_id=["a", "a", "b", "c"],
            start=[2009, 2010, 2009, 2010],
            y10=[6.0, 12.0, 8.0, 4.0],
            pos=["RB", "RB", "WR", "WR"],
        )
    )
    a[X] = np.outer([1.0, 2.0, 2.0, 1.0], [1.0, 2.0, 4.0])
    z = a.iloc[:2].assign(player_id=["a", "z"], start=2014)
    return a, z


def test_least_squares_disjoint_and_delete_all_same_player():
    a, z = example()
    np.testing.assert_allclose(scale(a, z), [5, 2.5, 1.25])
    s = scale(a, z, True)
    np.testing.assert_allclose(s, [[4, 2, 1], [5, 2.5, 1.25]])
    np.testing.assert_allclose(scale(a, z.assign(y10=-999.0), True), s)
    np.testing.assert_allclose(price(z, s)[PRICE], [[4, 4, 4], [10, 10, 10]])
    with pytest.raises(AssertionError):
        scale(a, z.assign(start=2010))


def test_exact_whole_years_include_endpoint_mass():
    # All three samples being the same year happens 1/27 of the time per year.
    loss = np.array([[1, 16, 4], [1, 16, 4], [4, 9, 4], [9, 4, 4]])
    np.testing.assert_allclose(exact(loss, np.array([1, 1, 2, 3])), [[-1, 1], [0, 2]])


def test_slot_moments_price_the_real_selection():
    y = np.array([1.0, 2.0, 9.0, -2.0])
    row = pd.DataFrame(dict(p3=[1.0], p4=[2.0], p5=[3.0], y10=[y.mean()], var_y=[y.var()]))
    sq, bias = stats(row)
    e = np.arange(1, 4) - y[:, None]
    np.testing.assert_allclose(sq[0], (e**2).mean(0))
    np.testing.assert_allclose(bias[0], e.mean(0))
