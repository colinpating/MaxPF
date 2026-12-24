"""Invariants on generated data. No football caches needed."""

import numpy as np
import pandas as pd

from fit.rb_efficiency.panel import VOLS, FEATS, ROLE, PAR
from fit.rb_efficiency.scoring import pairs
from fit.rb_efficiency.workload import CONTROL, LIMIT, fit_fold, setup


def fixture():
    rand = np.random.default_rng(367)
    n = 160
    a = pd.DataFrame(rand.uniform(0.5, 2, (n, len(CONTROL))), columns=CONTROL)
    a["t"] = np.repeat(range(2015, 2023), 20)
    a["player_id"] = np.tile(np.arange(20), 8)
    a["week"] = 14
    a["pts"] = a.ppg * a.games
    a["pick"] = np.arange(n) + 1
    a["mates"] = rand.uniform(3.0, 5.0, n)
    for k in set(VOLS):
        a[k] = rand.integers(3, 100, n)
    for col in FEATS:
        a[col] = rand.uniform(0, 1, n)
    a["ypc"] = a.ypc + 4.0
    for k, b in zip(ROLE, LIMIT):
        a[k + "1"] = b * (a.ypc - 4)
    for k in PAR:
        a[k + "1"] = a.games1 * 3
    return a


def change(a):
    baseline, grid, slopes = fit_fold(a, setup(a), 1, 2021, 14)
    result = []
    for z, coeff in grid:
        for b, (beta, _) in zip(baseline, coeff):
            assert beta.min() >= 0 and slopes.min() >= 0
            result.append((np.clip(b + z @ beta, 0, LIMIT) - b) @ slopes)
    return np.array(result)


def test_cannot_see_future_or_unfinished_season():
    a = fixture()
    b = change(a)
    a.loc[a.t >= 2020, [q + "1" for q in ROLE + PAR]] = 1e5
    a.loc[a.t > 2021, FEATS] = 1e4
    np.testing.assert_allclose(change(a), b)


def test_better_rate_cannot_cost_money_and_context_matters():
    a = fixture()
    start = change(a)
    for k in FEATS:
        v = a.copy()
        v.loc[v.t == 2021, k] += 0.2
        assert (change(v) >= start - 1e-10).all()
    a.loc[a.t == 2021, "mates"] -= 1
    assert np.max(change(a) - start) > 0.01


def test_missing_tracking_is_neutral():
    a = fixture()
    a.loc[a.t == 2021, "tracked"] = 0
    a.loc[a.t == 2021, "ngs"] = np.nan
    y = change(a)
    a.loc[a.t == 2021, "ngs"] = 55
    np.testing.assert_allclose(y, change(a))


def test_hold_peers_fixed_reprice_both_and_score_ties():
    a = pd.DataFrame(
        dict(
            player_id=list("abcde"),
            pid=list("abcde"),
            anchor=[True, False, False, False, False],
            old=[200, 150, 149, 190, 205],
            new=[210, 220, 250, 210, 205],
            t=2019,
            kind="young",
            blend=[5, 0, 0, 9, 3],
            earned=0,
            market=0,
        )
    )
    r = pairs(a).set_index("q")
    assert list(r.index) == list("bde")
    assert list(r.blend) == [-5, 2, 2]
