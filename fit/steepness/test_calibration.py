"""Synthetic controls. No private, cached or production data required."""

import numpy as np
import pandas as pd
from annual import W, labels
from calibration import GRID, adjust, effect, powers, slopes, summarize, tiers
from markets import forecasts, player_interval, rerank, shares


def test_shifted_years_with_identical_errors():
    a = pd.DataFrame({"t": [1, 1, 2, 2], "live": [0.0, 2, 10, 12], "v": [3.0, 7, 2, 6]})
    a["raw"] = a.live * 2
    r = slopes(a)
    np.testing.assert_allclose(
        [r[k] for k in ["live", "raw", "changelo", "changehi"]], [2, 1, -1, -1]
    )
    a["raw"] = a.live
    r = effect(a, "live", "raw")
    assert r["lo"] == r["hi"] == 0


def test_calendar_cut_and_single_discount():
    a = pd.DataFrame(
        [
            {"t": t, "player_id": i, "h": h, "season": t + h, "f": i, "v": i + 1}
            for i in [1, 2, 3]
            for t in range(2016, 2025)
            for h in range(1, min(2025 - t, 5) + 1)
        ]
    )
    q = summarize(a, ["f", "v"])
    np.testing.assert_allclose(q.query("t==2016").f, [i * sum(W) for i in [1, 2, 3]])
    np.testing.assert_allclose(q.query("t==2024").f, [1, 2, 3])
    z = adjust(a)
    a.loc[a.season >= 2021, "v"] *= 1000
    u = adjust(a)
    for k in ["power", "dev_n", "dev_old", "dev_new"]:
        assert z[k] == u[k]
    assert z["new"] < u["new"]


def test_scale_and_ranking_are_separable():
    g = pd.DataFrame({"live": [2.0, 0.0, 6.0, 4.0], "mkt": [3.0, 2.0, 1.0, 2.0]})
    shape = rerank(g, "live", "mkt", 12)
    rank = rerank(g, "mkt", "live", 12)
    np.testing.assert_allclose(shape, [3.0, 1.5, 4.5, 3.0])
    np.testing.assert_allclose(rank, [6.0, 3.0, 0.0, 3.0])
    np.testing.assert_allclose(
        powers(g.live.values, g.live.values, W[:4]).T @ W[:4],
        np.full(len(GRID), W[:4] @ g.live.values),
    )


def test_rank_ties_and_signed_direction():
    g = pd.DataFrame(
        {"t": 2020, "player_id": np.arange(200), "v": np.arange(200), "price": 1.0}
    )
    np.testing.assert_allclose(
        shares(g, "price", "v"), np.array([12, 24, 36, 78, 50]) / 200
    )
    d = list(tiers(g, "price"))
    assert d[0]["n"] == 20 and d[-1]["bias"] == 1.0 - 99.5


def test_absent_and_short_seasons():
    s = pd.DataFrame(
        {
            "player_id": np.arange(26),
            "pos": "RB",
            "season": 2019,
            "50": np.arange(26),
            "g": 1,
        }
    ).set_index(["player_id", "season"])
    hit, top = labels(s, [1, 2, 3, 26], [2019] * 4, "50", {"RB": 2})
    np.testing.assert_array_equal(hit, [0, 0, 1, 0])
    np.testing.assert_array_equal(top, [0, 1, 1, 0])


def test_market_scale_cannot_see_current_season():
    a = pd.DataFrame(
        [
            {
                "t": t,
                "h": h,
                "player_id": i,
                "live": 1.0 + i,
                "raw": 2.0 + i,
                "ktc": i**2,
                "v": 3.0 + i,
            }
            for t in range(2020, 2025)
            for i in range(5)
            for h in range(1, 2026 - t)
        ]
    )
    for mode, expected in [("next", [2022, 2023, 2024]), ("prefix", [2023, 2024])]:
        runs = list(forecasts(a, ["ktc"], mode))
        assert [g.t.min() for g in runs] == expected
        for i, t in enumerate(expected):
            b = a.copy()
            b.loc[b.t + b.h >= t, "v"] += 1000
            changed = list(forecasts(b, ["ktc"], mode))[i]
            pd.testing.assert_frame_equal(
                runs[i].drop(columns="v"), changed.drop(columns="v")
            )


def test_career_draws_keep_both_years_of_each_player():
    a = pd.DataFrame(
        {
            "player_id": [1, 2, 2, 1],
            "v": 0.0,
            "old": [1.0, 2.0, 1.0, 2.0],
            "new": [4.0, 2.0, 4.0, 2.0],
        }
    )
    expected = np.sqrt(10) - np.sqrt(2.5)
    np.testing.assert_allclose(player_interval(a, "old", "new"), [expected, expected])
