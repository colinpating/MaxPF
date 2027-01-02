"""Offline checks for next-season scoring experiments."""
from dataclasses import replace

import numpy as np

from fit.roster_fixes import adjust, leaders, position_effects
from maxpf import lineup, model, sim


def player(pid, pos='RB', **kw):
    return sim.Player(pid, pid, pos, 'BUF', 0, 10., .3, 1, miss=.12, **kw)


def test_learning_uses_completed_games_only_and_counts_active_zero():
    players = [player('a'), player('r', draws=np.ones(4))]
    scores = np.array([[[20., 20.], [0., 0.], [0., 0.], [30., 30.]]])
    active = np.ones_like(scores, dtype=bool)
    active[:, 1] = False
    base = np.array([[10., 10.]])
    actual = sim.weekly_expectations(players, base, scores, active)
    np.testing.assert_array_equal(actual[:, 0], base)
    assert not actual[:, 1].any()
    params = model.params()['inseason_no_x']['RB']
    for i, k in enumerate([params['K1'], params['Kr']]):
        np.testing.assert_allclose(actual[0, 2, i], (10*k + 20) / (k+1))
        np.testing.assert_allclose(actual[0, 3, i], (10*k + 20) / (k+2))
    scores[:, 2:] = 999
    changed = sim.weekly_expectations(players, base, scores, active)
    np.testing.assert_array_equal(actual[:, :3], changed[:, :3])
    np.testing.assert_array_equal(base, [[10., 10.]])


def test_waiver_and_solo_profiles_do_not_learn():
    players = [replace(player('a'), nfl_team='WAIVER'), player('k', 'K'), player('d', 'DEF')]
    scores = np.full((1, 3, 3), 30.)
    active = np.ones_like(scores, dtype=bool)
    active[:, 1] = False
    out = sim.weekly_expectations(players, np.full((1, 3), 10.), scores, active)
    np.testing.assert_array_equal(out, active * 10)


def test_newly_earned_start_can_only_change_started_points():
    players = [player('a'), player('b')]
    base = np.array([[11., 10.]])
    scores = np.array([[[1., 25.], [4., 15.]]])
    active = np.ones_like(scores, dtype=bool)
    expected = sim.weekly_expectations(players, base, scores, active)
    slots = lineup.parse_slots(['RB'])
    args = ({'RB': np.array([0, 1])}, slots, lineup.count_vectors(slots, {'RB': 2}))
    mx, st = lineup.best_and_started(scores, expected, *args)
    fixed, old = lineup.best_and_started(scores, base[:, None] * active, *args)
    np.testing.assert_array_equal(mx, fixed)
    np.testing.assert_array_equal(st, [[1., 15.]])
    np.testing.assert_array_equal(old, [[1., 4.]])


def test_player_rate_and_game_interventions_change_only_requested_inputs():
    players = [player(str(i)) for i in range(35)] + [
        player('off', p_lost=1.), player('last'), player('w', 'WR'),
        replace(player('free'), nfl_team='WAIVER'), player('pick', draws=np.ones(5))]
    top = leaders(players)
    assert top == {str(i) for i in range(35)} | {'last', 'w'}
    rates = adjust(players, top, rb=1.05)
    games = adjust(players, top, games=1.04)
    for p, level, gp in zip(players, rates, games):
        if p.pid not in top:
            assert level is p and gp is p
            continue
        assert level == (replace(p, level=10.5) if p.pos == 'RB' else p)
        assert gp == replace(p, miss=gp.miss)
        assert gp.miss < p.miss


def test_position_effects_split_competing_flex_points_without_double_counting():
    players = [player('a'), player('b', 'WR')]
    forecast = np.array([[[8., 10.]], [[10., 8.]]])
    actual = np.array([[14., 12.]])
    base, final, effect = position_effects(lineup.parse_slots(['FLEX']), players, forecast, actual)
    assert (base, final) == (10., 14.)
    # RB first adds 4 then WR adds 0. WR first adds 2 then RB adds 2.
    np.testing.assert_allclose(effect[['QB', 'RB', 'WR', 'TE']], [0., 3., 1., 0.])
