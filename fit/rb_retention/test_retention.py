"""Research invariants, independent of private caches."""

import json

import numpy as np
import pandas as pd

from evaluate_retention import WIN, weights, wrank
from study import HOME, book, scope, slower


def test_scope_and_knots():
    base = np.full((6, 5), 2.0)
    changed = base + 1.0
    pos = ["QB", "TE", "WR", "RB", "RB", "RB"]
    years = np.array([1, 1, 2, 1, 2, 3])
    curve = json.loads((HOME.parent / "blend/dated.json").read_text())
    for week, x in zip([0, 1, 4, 8, 14, 17], [0, *curve["progress"]["RB"], 1, 1]):
        result = scope(base, changed, pos, years, week)
        assert (result[:3] == 2.0).all()
        assert (result[5] == 2.0).all()
        assert (result[:, 4] == 2.0).all()
        np.testing.assert_allclose(result[3, :4], 2 + x)
        assert (result[4] == [3, 3, 3, 2, 2]).all()
        if week in (1, 4, 8, 14):
            for adj in [-1e-6, 1e-6]:
                np.testing.assert_allclose(
                    result, scope(base, changed, pos, years, week + adj), atol=1e-6
                )


def test_no_prior_and_draft_endpoint():
    keep = slower(
        np.ones((2, 5)),
        np.ones((2, 5)),
        np.array([0.0, 1.0]),
        np.array([300, 1]),
        "plain",
        0.0,
    )
    np.testing.assert_array_equal(keep, np.ones((2, 5)))


def test_fixed_peers_ties_and_unchanged_calls():
    def data(prices, rewards):
        v = pd.DataFrame({"base0": prices, "cash0": rewards, "t": 2017})
        for j in range(1, 5):
            v[f"base{j}"] = v[f"cash{j}"] = np.nan
        return v

    a = data([4], [3])
    b = data([3, 4, 5, 5.01, 4], [0, 1, 4, -100, 7])
    b.loc[4, "t"] = 2018
    new = np.array([[[6.0]], [[4.0]]])
    gain, n, flips, *_ = book(a, b, 1, new)
    assert n[0] == 3 and flips.tolist() == [[2, 0]]
    np.testing.assert_allclose(gain[0], [0, 0])
    b.loc[2, "cash0"] = 2
    gain, *_ = book(a, b, 1, new)
    np.testing.assert_allclose(gain[0], [37 * 2 / 3, 0])


def test_cluster_weights_and_midranks():
    d = pd.DataFrame(
        {
            "entry": [2001, 2001, 2001, 2002],
            "player_id": ["a", "a", "b", "c"],
            "tier": [1, 1, 1, 2],
        }
    )
    wc, wp = weights(d)
    np.testing.assert_allclose(wc[0], [0.125, 0.125, 0.25, 0.5])
    np.testing.assert_allclose(wc[:, 1], wc[:, 0])
    np.testing.assert_allclose(wp[:, 1], wp[:, 0])
    np.testing.assert_allclose(wp.sum(1), 1.0)
    np.testing.assert_allclose(
        wrank(np.array([1, 1, 4]), np.array([[0.25, 0.25, 0.5]])), [[0.25, 0.25, 0.75]]
    )


def test_results_match_decision():
    checks = pd.read_csv(HOME / "checks.csv")
    main = checks[
        (checks.prior == "p")
        & (checks["sample"] == "primary")
        & (checks.metric == "decision")
    ]
    assert WIN == "residual" and len(main) == 6
    assert ((main.class_lo < 0) & (main.class_hi > 0)).all()
    guard = pd.read_csv(HOME / "guard.csv")
    assert guard.query("segment=='wrqb'").flips.sum() == 0
    assert set(guard.lg) == {"sf", "1qb"}


def test_rank_counts_each_player_once_within_checkpoint():
    from scipy.stats import spearmanr

    from evaluate_retention import rank

    d = pd.DataFrame(
        {
            "entry": [2009] * 7,
            "year": [1] * 4 + [2] * 3,
            "player_id": list("abcdabc"),
            "tier": [1] * 7,
        }
    )
    p = np.array([4, 2, 3, 1, 1, 2, 3])
    y = np.array([1, 2, 3, 4, 1, 2, 3])
    # d has only one checkpoint. In the second draw b occurs twice and c drops out.
    wc = np.repeat(weights(d)[0][:1], 2, axis=0)
    wp = wc * np.array([[1] * 7, [1, 2, 0, 1, 1, 2, 0]])
    cls, ply = rank(d, p[:, None], y, (wc, wp))
    exact = (spearmanr(p[:4], y[:4]).statistic + 1) / 2
    ix = [0, 1, 1, 3]
    repeated = (spearmanr(p[ix], y[ix]).statistic + 1) / 2
    np.testing.assert_allclose(cls[:, 0], exact)
    np.testing.assert_allclose(ply[:, 0], [exact, repeated], atol=1e-14)
