"""Control the timing, identity and scoring of trade and waiver scenarios."""
from types import SimpleNamespace as NS

import numpy as np
import pandas as pd
import pytest

from fit import movement as m
from fit.move_results import shrink
from maxpf import lineup, sim


def test_past_only_and_omit_each_target_history():
    paths = [m.Path(year, family, ()) for year in (2024, 2025, 2026) for family in ('a', 'b')]
    assert m.earlier(paths, 2025, 'a') == [paths[1]]
    assert m.earlier(paths, 2026, 'b') == [paths[0], paths[2]]
    with pytest.raises(ValueError, match='earlier'):
        m.earlier(paths, 2024, 'z')


def test_realistic_recipient_no_duplicate_moves_or_wrong_position():
    players = [NS(pos=p) for p in ('QB', 'WR', 'WR', 'WR', 'WR', 'TE')]
    owners = np.array([[0, 0, 0, 0, 1, 1], [1, 1, 1, 1, 0, 0]])
    profile = np.array([1., 1., 1., .2, .9, 1.]), np.array([28., 28., 23., 29., 23., 25.]), None
    moves = (m.Move(0, 1, 'WR', 1., 23.), m.Move(0, 2, 'WR', 1., 23.),
             m.Move(0, 2, 'WR', 1., 23.), m.Move(1, 2, 'WR', 1., 23.))
    order = np.array([[0, 1, 2], [1, 0, 2]])
    after = m.transfer(owners, players, profile, [m.Path(2025, 'x', (moves,))],
                       np.zeros(2, int), 0, order)
    # Exact age match sells first. The next good WR goes too. A weak third
    # and the QB stay. The buyer can only sell their own original WR.
    np.testing.assert_array_equal(after, [[0, 2, 1, 0, 2, 1], [1, 2, 0, 1, 2, 0]])
    np.testing.assert_array_equal(owners[0], [0, 0, 0, 0, 1, 1])


@pytest.mark.parametrize('extra', [['FLEX','SUPER_FLEX'], ['FLEX', 'K', 'DEF']])
def test_moving_players_matches_fresh_legal_lineup_in_each_draw(extra):
    slots = lineup.parse_slots(['QB', 'RB', 'WR', 'TE'] + extra)
    pos = np.array(['QB', 'QB', 'RB', 'RB', 'WR', 'TE', 'WR', 'TE', 'K', 'DEF'] * 3)
    rng = np.random.default_rng(117)
    owner = rng.integers(-1, 3, size=(9, len(pos)))
    scores, expected = rng.random((2, 9, 7, len(pos)))
    pairs = np.where(np.ones((9, 3), bool))
    mx, pf = m.lineups(slots, pos, owner, scores, expected, pairs)
    for k, (r, t) in enumerate(zip(*pairs)):
        groups = {p: np.flatnonzero((owner[r] == t) & (pos == p)) for p in set(pos)}
        choices = lineup.count_vectors(slots, {p: len(v) for p, v in groups.items()})
        gold = lineup.best_and_started(scores[r], expected[r], groups, slots, choices)
        np.testing.assert_allclose([mx[k], pf[k]], gold)


def test_trade_keeps_player_form_and_does_not_change_earlier_weeks():
    slots = lineup.parse_slots(['RB'])
    pos = np.array(['RB'] * 3)
    previous = np.array([[0, 1, 1]])
    owners = np.array([[1, 1, 1]])
    scores = np.tile([12., 15., 9.], (1, 3, 1))
    expected = np.tile([11., 4., 5.], (1, 3, 1))
    baseline = np.array([[[[12., 15.]] * 3], [[[12., 9.]] * 3]])
    moved = m.rescore(baseline, owners, previous, scores, expected, slots, pos, 2, 3)
    np.testing.assert_array_equal(moved[:, :, :2], baseline[:, :, :2])
    np.testing.assert_array_equal(moved[:, 0, -1], [[0., 15.], [0., 12.]])
    np.testing.assert_array_equal(baseline[:, 0, -1], [[12., 15.], [12., 9.]])


def test_wire_keeps_original_draws_and_only_withholds_eligible_options():
    winter = np.tile(np.repeat([0, 1], 5), (2, 1))
    cols = np.array([[1,2,3,4], [6,7,8,9]])
    eligible = np.array([[False, True], [True, False]])
    selected = m.wire(winter, cols, eligible, np.array([[0, 2], [1, 3]]))
    np.testing.assert_array_equal(np.where(selected != winter), ([0,1], [8,2]))
    assert np.sum(m.wire(winter, cols, eligible) < 0) == 8
    assert not (winter < 0).any()


def test_simulated_standings_do_not_read_future_games():
    season = NS(schedule={w: [(0,1),(2,3)] for w in range(1, 15)},
                median_win=True, division=None, playoff_teams=2)
    pf = np.tile([3., 2., 1., 0.], (2, 14, 1))
    pf[1, 7:, :] = [0., 501., 100., 999.]
    order, wins = m.standings(pf, season, 7)
    np.testing.assert_array_equal(order[0], order[1])
    np.testing.assert_array_equal(wins[0], [7., 3.5, 3.5, 0.])
    np.testing.assert_array_equal(m.standings(pf, season, 14)[0][:, 0], [0, 1])


def test_following_first_and_season_unrelated_to_held_draft(tmp_path, monkeypatch):
    monkeypatch.setenv('C', str(tmp_path/'cache'))
    monkeypatch.setenv('S', str(tmp_path/'source'))
    from fit.move_replay import own_first
    L = NS(season=2026, picks={(2027, 1, 1): 2, (2028, 1, 3): 2, (2028, 2, 4): 3})
    assert np.flatnonzero(~own_first(L)).tolist() == [3]


def test_mean_reversion_cannot_use_target_history_or_later_outcomes():
    def league(y, h, slope):
        return [dict(year=y, history=h, active=True, verified=True, mx=v, actual=v*slope, variant='base')
                for v in (0., 10.)]
    prior = pd.DataFrame(league(2024, 'a', .4) + league(2024, 'b', .9) + league(2025, 'a', .7))
    result = shrink(pd.DataFrame(league(2025, 'b', .2)), prior)
    assert result.slope.iloc[0] == pytest.approx(.4)


def test_donor_ignores_failed_trades_rookies_and_postseason(tmp_path, monkeypatch):
    monkeypatch.setenv('C', str(tmp_path/'peer'))
    monkeypatch.setenv('S', str(tmp_path/'source'))
    from fit import move_replay as r
    players = [NS(pid='vet', pos='WR', nfl_team='BUF')]
    monkeypatch.setattr(r.ns, 'build', lambda *a, **k: (players, None, None))
    monkeypatch.setattr(m, 'profiles', lambda *a: ([1.], [25.], np.arange(12)))
    monkeypatch.setattr(r, 'dates', lambda y: [pd.Timestamp(d, tz='UTC') for d in ('2025-09-04','2025-10-21','2025-12-09')])

    def standing(a, w):
        assert w == 7
        return {'rank': np.arange(12, 0, -1)}

    monkeypatch.setattr(r.move_grade, 'standings', standing)

    def transaction(day, seller, buyer, pid='vet', status='complete'):
        ms = pd.Timestamp(day, tz='UTC').value // 10**6
        return dict(transaction_id=day, status_updated=ms, type='trade', status=status,
                    adds={pid: buyer}, drops={pid: seller})
    rows = [transaction('2025-02-01', 1, 3), transaction('2025-03-01', 3, 4),
            transaction('2025-05-01', 4, 5, 'rookie'), transaction('2025-09-10', 4, 5, status='failed'),
            transaction('2025-11-01', 4, 8), transaction('2025-12-11', 8, 9)]
    monkeypatch.setattr(r, 'cached', lambda i, path: rows if path == 'transactions/1' else [])
    path = r.donor(dict(season='2025', league_id='peer'), 'a', NS(season=2024), None)
    assert path.windows == ((m.Move(0, 3, 'WR', 1., 25.),), (), (m.Move(8, 4, 'WR', 1., 25.),))


def test_forecast_preserves_normal_batches_and_empty_trade_path(tmp_path, monkeypatch):
    monkeypatch.setenv('C', str(tmp_path/'peer'))
    monkeypatch.setenv('S', str(tmp_path/'source'))
    from fit import move_replay as r
    L = NS(reg_end=14, sim=NS(playoff_rounds=[[15], [16], [17]], median_win=True),
           playoff_teams=6, slots=lineup.parse_slots(['RB', 'WR', 'SUPER_FLEX']), teams=[
               sim.Team(i + 1, str(i)) for i in range(12)],
           M={q: 10. for q in lineup.CORE}, M_now={}, raw=[])
    players = [sim.Player(f'{i}{q}', 'p', q, 'WAIVER', i, 6., .2, 1) for q in lineup.CORE for i in range(12)]
    # Cross the default 500-draw engine chunk boundary.
    gold = r.ns.simulate_next(L, players, 502, seed=17, batches=1)
    mock = [m.Path(2024, 'h', ((), (), ()))]
    frame = r.forecast(L, players, mock, 502, 17, np.zeros(12, bool), batches=1)
    for name in ('base', 'moves', 'random', 'own', 'weekly'):
        values = frame[frame.variant == name]
        np.testing.assert_array_equal(values.mx, gold.maxpf.mean(0))
        np.testing.assert_array_equal(values.pf, gold.pf.mean(0))
        np.testing.assert_array_equal(values.playoff, gold.playoffs.mean(0))
    for name in ('skip', 'wire'):
        assert frame[frame.variant == name].mx.mean() < gold.maxpf.mean()
