"""No raw data required."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import Recipe, choices, design, history, om, signal
from report import paired


def test_top_two_threshold_and_ties():
    games = np.array([[3, 10, 12], [3, 10, 4], [12, 11, 12]])
    ppg = np.array([[24, 13, 10], [24, 13, 5], [10, 18, 14]])
    z, lev, valid = signal(Recipe("rate", "add", 8, "equal", 1), games, ppg, 8, 16)
    np.testing.assert_array_equal(valid, [True, False, True])
    np.testing.assert_allclose(lev[valid], [11.5, 16])
    np.testing.assert_allclose(z[valid], [3.5, 8])
    z, lev, valid = signal(Recipe("total", "add", 1, "raw", 1), games, ppg, 8, 16)
    np.testing.assert_allclose(z, [(50 + 48) / 32, (48 + 50) / 32, (110 + 72) / 32])


def test_missing_season_and_recovery():
    games = np.array([[0, 10, 14], [1, 12, 13], [13, 4, 5], [12, 8, 11]])
    ppg = np.array([[0, 15, 14], [10, 14, 12], [7, 15, 13], [16, 13, 12]])
    z, lev, valid = signal(Recipe("gap", "replace", 8, "half", 1), games, ppg, 8, 16)
    np.testing.assert_array_equal(valid, [False, True, False, False])
    assert lev[1] == 12 and z[1] == 4


def test_production_design_and_history():
    d = pd.DataFrame(
        dict(
            player_id=["a", "b"],
            t=2021,
            g=[5, 11],
            prev=[10, 12],
            exp=3,
            avail=0.65,
            n=18,
            h=2,
            age=28,
            pick=50,
            rec=2.0,
            now50=10.0,
            last50=12.0,
            **{"50": 10.8},
        )
    )
    whole = pd.DataFrame(
        dict(
            player_id=["a", "a", "b"],
            season=[2019, 2022, 2019],
            g=[14, 12, 14],
            **{r: [224.0, 1000.0, 140.0] for r in om.LV},
        )
    ).set_index(["player_id", "season"])
    d = history(d, whole)
    assert list(d.older50) == [16, 10]
    X = om.design(d, "50", "RB")
    for cfg in choices():
        z = design(d, "50", "RB", cfg)
        assert np.isfinite(z).all()
        assert np.array_equal(z[:, -5:], X[:, -5:])
        if cfg.mode == "replace":
            assert np.array_equal(
                np.delete(z, [1, 2, 3, 15], axis=1), np.delete(X, [1, 2, 3, 15], axis=1)
            )
        else:
            assert np.array_equal(np.delete(z, [-7, -6], axis=1), X)
    cfg = Recipe("rate", "replace", 8, "equal", 1)
    expected = om.design(d.assign(**{"50": [14.0, 11.0]}), "50", "RB")
    np.testing.assert_allclose(design(d, "50", "RB", cfg), expected)


def test_cluster_intervals_keep_rows_together():
    a = pd.DataFrame(
        {
            "player_id": list("abcd"),
            "t": [1, 1, 2, 2],
            "live": [1.0, 1.0, 3.0, 3.0],
            "new": [0.0, 0.0, 4.0, 4.0],
            "v": 0,
        }
    )
    s = paired(a, "new", [1, 2])
    assert s["lo"] == -1 and s["hi"] == 1 and s["b1"] == s["b0"] == 2
    assert s["delta"] == np.sqrt(8) - np.sqrt(5)


def test_maxpf_mixed_replacement():
    cfg = Recipe("total", "replace", 10, "raw", 1)
    g = np.array([[3, 16, 16], [12, 16, 16]])
    p = np.array([[20, 11, 13], [10, 8, 7]])
    lv = np.array([[8.0], [9.0]])
    z, level, mask = signal(cfg, g, p, lv, 16)
    np.testing.assert_array_equal(mask, [True, True])
    np.testing.assert_allclose(z, [4, 0.375])
    np.testing.assert_allclose(level, [12, 8.875])
