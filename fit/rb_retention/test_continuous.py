"""Public synthetic checks for the fourth retention study."""

import numpy as np
import pandas as pd

from continuous import apply, book4, change, combine, fitted, training
from study import arr


def sample():
    d = pd.DataFrame(
        {
            "player_id": ["a", "a", "b", "c", "d", "e", "f"],
            "entry": [2011, 2011, 2012, 2013, 2014, 2015, 2016],
            "year": [1, 2, 1, 1, 1, 1, 1],
            "pick": [3, 3, 30, 92, 100, 128, 300],
            "pos": "RB",
            "lg": "sf",
            "prod": np.arange(7) * 10,
        }
    )
    d["t"] = d.entry + d.year - 1
    for h in range(5):
        d[f"cash{h}"] = np.arange(7, 0, -1) * 0.5
        d[f"base{h}"] = 1.0
    return d


def test_dates_and_multiplicities():
    d = sample()
    q = training(d, 2016, "sf")
    assert q.entry.max() == 2013 and q.target.max() == 2015
    assert q.groupby(["player_id", "target"]).w.sum().eq(1.0).all()
    for h in range(5):
        d.loc[(d.t + h + 1 >= 2016) | (d.entry >= 2014), f"cash{h}"] = 1.0e10
    pd.testing.assert_frame_equal(q, training(d, 2016, "sf"))


def test_continuous_pick_and_undrafted_bottom():
    d = sample()
    for f in "AB":
        for degree in [1, 3]:
            spec = [f, degree, "fade", 2, 1, 0.5]
            model = fitted(training(d, 2016, "sf"), spec)
            for prod in [-100, 0, 100]:
                p = np.r_[np.arange(1.0, 301), np.nan]
                delta = change(p, np.full(len(p), prod), model)
                assert (np.diff(delta, axis=0) <= 0).all()
                assert delta[0, 0] > delta[-1, 0]
                np.testing.assert_array_equal(delta[-1], delta[-2])
                for pick in [32, 64, 100, 135, 180, 220, 260]:
                    diff = np.diff(
                        change(
                            np.array([pick - 1e-7, pick + 1e-7]),
                            np.full(2, prod),
                            model,
                        ),
                        axis=0,
                    )
                    assert abs(diff).max() < 1.0e-7
            assert (apply(d, model) >= 0).all()
            np.testing.assert_allclose(
                apply(d, model, 0)[d.year == 1], arr(d, "base")[d.year == 1]
            )
            np.testing.assert_allclose(apply(d, model)[:, -1], 1.0)
            d2 = d.assign(pos=["QB", "TE", "WR", "TE", "TE", "WR", "QB"])
            np.testing.assert_array_equal(apply(d2, model), arr(d2, "base"))


def test_directed_peer_horizons_and_unchanged_cohort():
    d = sample().iloc[[0, 2]].copy().reset_index(drop=True)
    d["t"] = 2016
    d["base0"] = [2, 1.5]
    d["base1"] = [0, 0.5]
    d["cash0"] = [3, 1]
    d["cash1"] = [2, 0]
    # Anchor A compares two years. B compares only one. Exclude selves and
    # the far pick regardless of how much prices move.
    p = pd.concat(
        [
            d.assign(kind="young"),
            d.iloc[[0]].assign(kind="pick", player_id="pick", base0=5.0),
        ]
    )
    pred = arr(d, "base")[None].copy()
    pred[0, 1, 0] = 3
    live = arr(d, "base")[None].copy()
    gain, n, flips, *_ = combine(
        book4(d, p, np.concatenate([pred, live]), [2, 1], validate=True)
    )
    np.testing.assert_array_equal(n, [1, 1])
    np.testing.assert_array_equal(flips, [[1, 0], [1, 0]])
    np.testing.assert_allclose(gain[:, 0], -37 * np.array([2 + 2 / 1.08, 2]))
    np.testing.assert_array_equal(gain[:, 1], 0)
