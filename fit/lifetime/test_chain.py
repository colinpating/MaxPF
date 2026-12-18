"""Small hand-computable checks that require no archives."""

import pandas as pd
import numpy as np
from score import actual, boot, value
from chain import W


def test_known_zero_never_becomes_imputation():
    g = pd.DataFrame({"player_id": ["a", "b", "c"], "start": [2016, 2022, 2025]})
    truth = pd.Series(
        [5.0, 3.0, 100.0], index=pd.MultiIndex.from_tuples([("a", 2025), ("b", 2023), ("b", 2026)])
    )
    end = pd.DataFrame(
        {"player_id": ["b", "b", "a"], "pos": "QB", "t": 2025, "h": [1, 2, 1], "par": [20.0, 10.0, 50.0]}
    )
    z = actual(g, truth, 2025, end, 0.1, {"QB": -0.5})
    assert z.shape == (3, 10)
    assert z[0, -1] == 5 and z[1, 1] == 3 and z[1, 3] == 0
    np.testing.assert_allclose(z @ W[:10], [5 * W[9], 3 * W[1] + 2 * W[4] + 0.75 * W[5], 0])


def test_price_and_round_bootstrap():
    np.testing.assert_allclose(
        value(np.array([[10.0, 20.0]]), 0.1, {"RB": -0.8}, pd.Series(["RB"])), [[0.6, 2.0]]
    )
    for player in [False, True]:
        np.testing.assert_allclose(boot([[4, 1], [4, 1], [4, 1]], np.array([1, 1, 2]), player), [[-1, -1]])
