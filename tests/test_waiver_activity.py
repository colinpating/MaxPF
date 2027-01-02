"""The historical activity test must use only transactions known before each cutoff."""
from datetime import datetime, timezone
import numpy as np
import pandas as pd

from fit.waiver_activity import Tracking, contrast, standings, window


def transaction(num, when, kind, **fields):
    return dict(dict(transaction_id=str(num), status='complete', status_updated=when, type=kind), **fields)


def test_weekly_windows_and_pickup_clock():
    a, b = window(2024, 8)
    assert datetime.fromtimestamp(a / 1000, timezone.utc) == datetime(2024, 10, 22, 12, tzinfo=timezone.utc)
    assert datetime.fromtimestamp(b / 1000, timezone.utc) == datetime(2024, 10, 27, 17, tzinfo=timezone.utc)
    add = transaction(3, a, 'waiver', adds={'x': 1}, leg=7, created=a - 1)
    rows = [transaction(1, a - 1, 'free_agent', adds={'y': 2}),
            transaction(2, a + 1, 'waiver', status='failed', adds={'z': 2}),
            add, add, transaction(4, b, 'free_agent', drops={'x': 1})]
    t = Tracking(2024, [], rows)
    assert t.through(a)[2]['free_agent'] == 1
    assert 'x' not in t.claims
    assert t.through(b, start=a) == {1: {'waiver': 1}}
    assert t.claims == {'x': (1, a), 'y': (2, a - 1)}
    t.through(b + 1)
    assert 'x' not in t.claims


def test_ownership_and_claims_follow_trades_only_when_completed():
    a, b = window(2025, 11)
    prior = dict(season='2026', round=1, roster_id=1, owner_id=2)
    back = dict(prior, owner_id=1, previous_owner_id=2)
    t = Tracking(2025, [prior], [
        transaction(1, a - 1, 'waiver', adds={'x': 1}),
        transaction(2, a + 100, 'trade', drops={'x': 1}, adds={'x': 2},
                    draft_picks=[back, dict(back, round=2, owner_id=3)]),
        transaction(3, b + 1, 'trade', draft_picks=[back])])
    t.through(a)
    assert t.first[1] == 2 and t.claims['x'][0] == 1
    assert t.through(b) == {1: {'sold': 1}, 2: {'bought': 1}}
    assert t.first[1] == 1 and not t.claims and not t.broken
    t.through(b + 2)
    assert t.broken == 1


def test_matchups_and_median_count_ties_before_ranking():
    games = [dict(matchup_id=k, points=p) for k, p in [(1, 7), (2, 10), (1, 7), (2, 6)]]
    np.testing.assert_array_equal(standings(games, False)[0], [.5, 1., .5, 0.])
    np.testing.assert_array_equal(standings(games, True)[0], [1., 2., 1., 0.])


def test_missing_teammates_do_not_reweight_weeks():
    from fit.waiver_activity import OUTCOMES
    rows = [dict(year=2026, pair=1, week=w, rank=r, **dict.fromkeys(OUTCOMES, v))
            for w, r, v in [(9, 1, 1), (9, 6, 1), (9, 8, 5), (10, 1, 1), (10, 8, 1), (10, 12, 1)]]
    assert contrast(pd.DataFrame(rows)).iloc[0].adds == 2


def test_pick_activity_gap_accounts_for_managers_already_ahead():
    from fit.waiver_activity import OUTCOMES, by_incentive
    rows = [dict(history=h, pair=h, week=8, rank=r, own=own, prior=100., expected=1510.,
                 **dict.fromkeys(OUTCOMES, 3 + h - own - (own and r > 6)))
            for h in range(5) for r in [1, 9] for own in [True, False]]
    result = by_incentive(pd.DataFrame(rows))
    np.testing.assert_allclose(result.gap, [-1., -2., -1., -1.])
    np.testing.assert_allclose(result.se, 0., atol=1e-10)
