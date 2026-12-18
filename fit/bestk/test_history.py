"""No raw data required."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import Recipe, choices, design, history, om, signal
from report import paired


def test_rate_threshold_and_total_ranking():
    games = np.array([[3, 10, 12, 16, 11], [3, 10, 12, 0, 0]])
    p = np.array([[24, 13, 10, 9, 11], [24, 13, 10, 22, 20]])
    z, l, ok = signal(Recipe("rate3", "add", 8, "equal", 1), games, p, 8, 16, 0.5)
    np.testing.assert_array_equal(ok, [True, False])
    np.testing.assert_allclose(l[0], 34 / 3)
    np.testing.assert_allclose(z[0], 10 / 3)
    z, l, ok = signal(Recipe("total4", "add", 1, "raw", 1), games, p, 8, 16, 0.5)
    np.testing.assert_array_equal(ok, [True, False])
    np.testing.assert_allclose(z[0], (48 + 50 + 24 + 33) / 64)
    # A 12-game effort beats 16 games at a lower rate, but not a 3-game outlier.
    z, l, ok = signal(Recipe("total3", "replace", 1, "rate", 1), games, p, 8, 16, 0.5)
    np.testing.assert_allclose(l[0], 16)
    np.testing.assert_array_equal(ok, [True, True])


def test_drop_changes_calendar_weights_only_by_removal():
    g = np.array([[4, 16, 0, 12, 14], [4, 0, 0, 0, 0]])
    p = np.array([[14, 11, 0, 8, 19], [18, 0, 0, 0, 0]])
    for count, expected in [
        (4, (14 * 4 + 11 * 8) / 12),
        (5, (14 * 4 + 11 * 8 + 19 * 14 / 16) / (12 + 14 / 16)),
    ]:
        _, l, ok = signal(
            Recipe("drop" + str(count), "replace", 1, "rate", 1), g, p, 8, 16, 0.5
        )
        np.testing.assert_allclose(l[0], expected)
        np.testing.assert_array_equal(ok, [True, False])


def test_short_only_and_absences():
    g = np.array([[3, 16, 0, 2, 14], [0, 9, 12, 0, 9], [3, 1, 0, 0, 0]])
    p = np.array([[14, 11, 0, 8, 19], [0, 8, 10, 0, 11], [7, 7, 0, 0, 0]])
    for style, expected in [
        ("current", (11 * 8 + 8 / 4 + 19 * 14 / 16) / (8 + 1 / 4 + 14 / 16)),
        ("all", (11 * 8 + 19 * 14 / 16) / (8 + 14 / 16)),
        ("fewest", (14 * 3 + 11 * 8 + 19 * 14 / 16) / (11 + 14 / 16)),
    ]:
        _, l, ok = signal(Recipe("short5", "replace", 9, style, 1), g, p, 8, 16, 0.5)
        np.testing.assert_allclose(l[0], expected)
        np.testing.assert_array_equal(ok, [True, False, style != "all"])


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
    assert list(d.old2_50) == [16, 10]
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
    cfg = Recipe("rate3", "replace", 8, "equal", 1)
    expected = om.design(d.assign(**{"50": [10.8, 32 / 3]}), "50", "RB")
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


def test_recipes_cover_all_cells_once_per_label():
    cfgs = list(choices())
    assert len(cfgs) == len({c.label for c in cfgs}) == 220
    assert len({(c.kind, c.mode) for c in cfgs}) == 12
