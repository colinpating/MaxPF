"""No target playoffs or later weeks enter the movement diagnostics."""
import numpy as np
import pytest

from fit.move_grade import grade, labels, standings


@pytest.fixture
def peer(tmp_path, monkeypatch):
    monkeypatch.setenv('C', str(tmp_path / 'peers'))
    monkeypatch.setenv('S', str(tmp_path / 'base'))
    from fit import peer_replay
    return peer_replay


def league(**settings):
    return dict(league_id='test', settings=dict(start_week=1, playoff_week_start=15,
                                                 playoff_teams=6, **settings))


def week(scores):
    return [dict(roster_id=i + 1, matchup_id=1 + i // 2, points=x) for i, x in enumerate(scores)]


def test_through_week_median_and_head_to_head_ties(peer, monkeypatch):
    def games(i, w):
        assert w == 1
        return week([40, 40, 30, 20, 10, 0, 60, 60, 70, 80, 90, 100])
    monkeypatch.setattr(peer, 'week', games)
    monkeypatch.setattr(peer, 'rosters', lambda _: pytest.fail('Future record requested'))
    table = standings(league(league_average_match=1), 1)
    assert table['wins'].sum() == 6
    assert table['wins'][0] == .25 and table['wins'][6] == .75
    assert table['rank'][0] == table['rank'][1]
    assert table['rank'][-1] == 1
    with pytest.raises(ValueError, match='regular season'):
        standings(league(), 15)


def test_actual_median_tie_and_missing_opponent(peer, monkeypatch):
    games = week([0, 1, 2, 3, 4, 5, 5, 6, 7, 8, 9, 10])
    monkeypatch.setattr(peer, 'week', lambda i, w: games)
    table = standings(league(league_average_match=1), 1)
    assert table['wins'][5] == .75
    assert table['wins'][6] == .25
    games[0]['matchup_id'] = None
    with pytest.raises(ValueError, match='schedule'):
        standings(league(), 1)


def test_division_winner_and_native_nonplayoff_order(peer, monkeypatch):
    # Every odd index wins. Division two contains only losing teams, so its
    # PF leader gets a berth ahead of the lowest-scoring winner.
    def games(i, w):
        assert 1 <= w <= 14
        return week(range(12))
    rows = [dict(settings=dict(fpts=14 * t, fpts_decimal=0, ppts=300 - t, ppts_decimal=0,
                               wins=14 * (t % 2), losses=14 * (1 - t % 2), ties=0,
                               division=1 if t % 2 else 2)) for t in range(12)]
    monkeypatch.setattr(peer, 'week', games)
    monkeypatch.setattr(peer, 'rosters', lambda _: rows)
    target = dict(league(divisions=2), bracket_overrides_id='flag')
    result = labels(target)
    assert result['override'] and result['divisions']
    assert result['playoffs'][10] and not result['playoffs'][1]
    assert np.isnan(result['slot'][10]) and result['slot'][8] == 1 and result['slot'][0] == 6
    np.testing.assert_array_equal(standings(target, 14)['rank'], result['rank'])
    probs = grade(result, result['playoffs'], result['slot'] == 1, result['slot'] <= 3, result['wins'])
    assert set(probs) == {'playoff_brier', 'top1_brier', 'top3_brier', 'wins_se'}
    assert not any(v.any() for v in probs.values())
    rows[0]['settings']['ppts'] -= 1
    with pytest.raises(ValueError, match='MaxPF tie'):
        labels(target)
    rows[0]['settings']['wins'] = 1
    with pytest.raises(ValueError, match='records'):
        labels(target)


def test_grade_requires_finite_probabilities_and_win_scale():
    truth = dict(playoffs=np.arange(12) >= 6, slot=np.arange(1, 13), wins=np.zeros(12))
    p = np.full(12, .5)
    score = grade(truth, p, p, p)
    assert np.all(score['playoff_brier'] == .25)
    with pytest.raises(ValueError, match='probabilities'):
        grade(truth, p, p[:, None], p)
    with pytest.raises(ValueError, match='probabilities'):
        grade(truth, p, p, np.full(12, np.nan))
    with pytest.raises(ValueError, match='normalized'):
        grade(truth, p, p, p, np.full(12, 17))


def test_true_tie_at_playoff_boundary_has_no_assumed_winner(peer, monkeypatch):
    monkeypatch.setattr(peer, 'week', lambda i, w: week([10.] * 12))
    rows = [dict(settings=dict(fpts=140, fpts_decimal=0, ppts=150 + i, ppts_decimal=0,
                               wins=0, losses=0, ties=14)) for i in range(12)]
    monkeypatch.setattr(peer, 'rosters', lambda _: rows)
    with pytest.raises(ValueError, match='playoff cutoff'):
        labels(league())
