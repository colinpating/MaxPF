"""No-network checks for the historical roster replay."""
from datetime import datetime, timezone
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fit import roster_history as history


def transfer(year, prior, owner, pick_year=2026):
    stamp = datetime(year, 10, 1, tzinfo=timezone.utc).timestamp() * 1000
    return dict(type='trade', status='complete', status_updated=stamp, draft_picks=[
        dict(season=str(pick_year), roster_id=3, round=2, previous_owner_id=prior, owner_id=owner)
    ])


def test_draft_ownership_is_frozen_before_offseason_and_includes_prior_seasons():
    trades = [transfer(2026, 7, 4), transfer(2024, 3, 5), transfer(2025, 5, 7),
              transfer(2024, 3, 1, 2025), dict(transfer(2025, 5, 8), status='failed')]
    assert history._rights(trades, 2026) == [dict(season=2026, roster_id=3, round=2, owner_id=7)]
    with pytest.raises(ValueError, match='Broken chain'):
        history._rights([transfer(2025, 5, 7)], 2026)


def test_replay_slot_uses_maxpf_for_missed_playoffs_and_real_bracket_for_other_teams():
    rosters = [dict(roster_id=i, settings=dict(ppts=1000, ppts_decimal=12-i)) for i in range(1, 13)]
    bracket = [dict(t1=1, t2=2, w=1, l=2, p=1), dict(t1=3, t2=4, w=3, l=4, p=3),
               dict(t1=5, t2=6, w=5, l=6, p=5)]
    field, slot = history._finish(rosters, bracket)
    assert field.tolist() == [True] * 6 + [False] * 6
    assert slot.tolist() == [12, 11, 10, 9, 7, 8, 6, 5, 4, 3, 2, 1]
    field, regular = history._finish(rosters, bracket, include_playoff_results=False)
    assert np.isnan(regular[field]).all()
    np.testing.assert_array_equal(regular[~field], slot[~field])
    bracket[0].update(w=None, l=None)
    _, slot = history._finish(rosters, bracket)
    assert np.isnan(slot[:2]).all()
    with pytest.raises(ValueError, match='Incomplete'):
        history._finish(rosters, bracket[1:])


def test_replay_refuses_cache_inside_repository():
    with pytest.raises(ValueError, match='outside MaxPF'):
        history.Cache(Path(__file__).parent / 'data')
