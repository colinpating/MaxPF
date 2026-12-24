"""Proxy, missing information, direction and settlement checks."""

import numpy as np
import pandas as pd
from fit.rb_efficiency.routes import opportunities
from fit.rb_efficiency.workload import setup, fit_fold, LIMIT
from fit.rb_efficiency.route_study import ARMS
from fit.rb_efficiency.test_efficiency import fixture
from fit.rb_efficiency.scoring import pairs


def test_no_current_or_future_participation_leaks():
    q = pd.DataFrame(
        dict(
            t=[2018, 2019, 2020, 2021],
            week=10,
            total=60,
            passes=38,
            offense_snaps=35,
            carries=[8, 10, 11, 7],
            targets=[4, 3, 5, 7],
            seen=35,
            actual=[17, 20, 20, 25],
        )
    )
    orig = opportunities(q)
    q.loc[2:, "actual"] = 1
    q.loc[2:, "seen"] = np.nan
    alt = opportunities(q)
    assert orig.routes.iloc[0] == orig.simple.iloc[0]
    np.testing.assert_allclose(orig.routes[:3], alt.routes[:3])
    assert orig.routes.iloc[3] != alt.routes.iloc[3]


def test_route_bounds_and_missing_feed():
    q = pd.DataFrame(
        dict(
            t=[2026] * 3,
            week=2,
            total=65,
            passes=38,
            offense_snaps=[5, 1, 80],
            carries=[5, 0, 20],
            targets=[0, 1, 5],
            seen=np.nan,
            actual=np.nan,
        )
    )
    a = opportunities(q)
    assert list(a.routes[:2]) == [0, 1]
    assert a.routes.iloc[2] == a.simple.iloc[2]
    assert not a.valid.any()


def test_role_effect_nonnegative_and_missing_is_neutral():
    a = fixture()
    a["routes"] = np.arange(len(a)) + 5.0
    a["yprr"] = a.ypc - 3.5
    a["tprr"] = 0.15 * a.yprr
    arm = ARMS["both"]

    def update(d):
        b, cloud, price = fit_fold(d, setup(d, arm), 1, 2021, 14, arm)
        z, f = cloud[0]
        return (np.clip(b[0] + z @ f[0][0], 0, LIMIT) - b[0]) @ price

    ref = update(a)
    for k in arm:
        d = a.copy()
        d.loc[d.t == 2021, k] += 0.1
        diff = update(d) - ref
        assert diff.min() >= -1e-10
        assert diff.max() > 0
    a.loc[a.t >= 2020, "routes"] = 0
    np.testing.assert_allclose(update(a), 0)


def test_direct_comparison_freezes_live_pair_eligibility():
    a = pd.DataFrame(
        dict(
            t=2019,
            pid=list("abc"),
            player_id=list("abc"),
            anchor=[True, False, False],
            kind="young",
            old=[100, 120, 140],
            previous=[150, 100, 140],
            new=[90, 100, 140],
            earned=0,
            market=0,
            blend=[1, 6, 0],
        )
    )
    assert list(pairs(a, "previous").blend) == [5]
