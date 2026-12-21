"""Software invariants on fictional games only. No sealed NFL results here."""
import json
from types import SimpleNamespace

import numpy as np
import pytest

from maxpf import sim
from maxpf.lineup import parse_slots
from tools import desk
from tools.season_value import _check_bracket, _forecast_starters, _margin, _prizes, _swaps


def test_prize_replay():
    teams = [sim.Team(i + 1, str(i), wins=10-i) for i in range(6)]
    season = sim.Season([1, 2, 3, 4], [1], {}, {}, 6, [[2], [3], [4]])
    table = np.array([[[100, 100, 20, 20, 10, 9],
                       [0, 0, 70, 70, 50, 50],
                       [90, 90, 70, 70, 50, 50],
                       [100, 80, 60, 40, 0, 0]]], float)
    # Byes, third-place game, split regular high. No playoff highs.
    assert _prizes(teams, season, table).tolist() == [[3720, 1270, 500, 0, 0, 0]]
    loss = np.zeros_like(table)
    gain = np.zeros_like(table)
    gain[0, 3, 1] = 21
    assert _margin(teams, season, table, loss, gain) == (3700-1250)/6
    gain[0, 3, 1] = 0
    gain[0, 0, 0] = -.1
    assert _margin(teams, season, table, loss, gain) == -20/6
    # Donor removal in both arms. A one-point loss breaks the weekly tie.
    loss[0, 0, 0] = gain[0, 0, 0] = 1
    assert _margin(teams, season, table, loss, gain) == 20/6


def test_swaps_use_expectations_and_respect_live_locks():
    slots = parse_slots(['QB', 'RB', 'WR', 'TE', 'FLEX'])
    pos = np.array(['QB', 'RB', 'WR', 'TE', 'RB', 'WR', 'WR', 'WR', 'QB'])
    owners = np.array([0]*7 + [1, 1])
    exp = np.array([[16, 14, 10, 2, 6, 4, 3, 8, 9]], float)
    scores = np.array([[30, 15, 11, 9, 21, 5, 55, 1, 44]], float)
    starters = [_forecast_starters(exp, pos, np.arange(7), slots)]
    loss, gain = _swaps(slots, pos, owners, starters, exp, scores, np.arange(9), np.zeros(9, bool))
    # No hindsight: WR projected 4 beats the 55-point bench WR. The incoming
    # WR can replace a flex RB but not the only TE, the second QB can't start.
    assert loss[0, 4] == gain[0, 0, 4] == 21-5
    assert gain[0, 0, 7] == 1-21
    assert gain[0, 0, 8] == 0
    locked = np.arange(9) == 4
    _, live = _swaps(slots, pos, owners, starters, exp, scores, np.arange(9), locked)
    assert live[0, 0, 7] == 0


def test_real_bracket_must_match_divisions():
    teams = [sim.Team(i + 1, str(i), wins=10-i) for i in range(6)]
    season = sim.Season([2, 3, 4], [], {}, {}, 6, [[2], [3], [4]], division=[1, 1, 1, 2, 2, 2])
    lg = SimpleNamespace(teams=teams, sim=season, reg_end=1, last_scored=1, league_id='demo')
    # Division winners 1 and 4 get the byes, team 2 is the third seed.
    bracket = [dict(m=1, r=1, t1=3, t2=5), dict(m=2, r=1, t1=6, t2=2),
               dict(r=2, t1=1, t2_from={'w': 1}), dict(r=2, t1=4, t2_from={'w': 2})]
    client = SimpleNamespace(winners_bracket=lambda _: bracket)
    _check_bracket(lg, client)
    bracket[0]['t1'] = 4
    with pytest.raises(ValueError, match="bracket"):
        _check_bracket(lg, client)


def test_capture_does_not_change_simulation():
    players = [sim.Player(str(i), 'Example', 'QB', 'BUF', i, 12., .1, 1) for i in range(6)]
    teams = [sim.Team(i + 1, str(i)) for i in range(6)]
    season = sim.Season([1, 2, 3], [], {}, {}, 6, [[1], [2], [3]], fixed_points={1: list(range(6))})
    args = players, teams, parse_slots(['QB']), season
    before = sim.simulate(*args, n_sims=31, seed=113, chunk=15)
    capture = []
    after = sim.simulate(*args, n_sims=31, seed=113, chunk=15, capture=capture)
    assert np.array_equal(before.slot, after.slot)
    assert np.array_equal(before.place, after.place)
    assert np.array_equal(before.week_maxpf, after.week_maxpf)
    assert np.array_equal(np.concatenate([a for _, _, a in capture])[:, 0], np.tile(np.arange(6), (31, 1)))


def test_standalone_export_is_public_and_replaces_failed_run(tmp_path):
    lid = next(iter(desk.LEAGUES))
    lg = dict(id=lid, updated='example', season=2026, last_scored=2, weekly={'live': 3},
              rosters=[dict(pid='1', pos='QB', name='Private'), dict(pid='2', pos='K')], sims=50)
    replay = dict(through=2, live=3, rows={'n1': [-1.5, 2.0]}, other='Private')
    path = tmp_path / f'season-{desk.LEAGUES[lid]}.json'
    desk.export_season(lg, replay, tmp_path)
    assert 'Private' not in path.read_text()
    with pytest.raises(ValueError):
        desk.export_season(lg, dict(replay, rows={'n2': [0, 0]}), tmp_path)
    desk.export_season(lg, None, tmp_path)
    assert json.loads(path.read_text())['failed'] and 'rows' not in json.loads(path.read_text())


def test_no_shifting_a_locked_flex_to_create_a_vacancy():
    slots = parse_slots(['QB', 'RB', 'WR', 'TE', 'FLEX', 'SUPER_FLEX'])
    # The starting RB projects below the incoming WR but the other RB
    # is locked at flex. The locked WR at superflex also blocks a QB.
    pos = np.array(['QB', 'RB', 'WR', 'TE', 'RB', 'WR', 'WR', 'QB'])
    owners = np.array([0]*6 + [1, 1])
    exp = np.array([[15, 1, 12, 4, 8, 6, 9, 14]], float)
    starters = [np.arange(6)[None, :]]
    locked = np.array([False]*4 + [True, True, False, False])
    _, gain = _swaps(slots, pos, owners, starters, exp, exp, np.arange(8), locked)
    assert gain[0, 0, 6:].tolist() == [0, 0]
    _, free = _swaps(slots, pos, owners, starters, exp, exp, np.arange(8), ~np.ones_like(locked))
    assert free[0, 0, 6:].tolist() == [8, 13]


def test_roll_forward_identical_games_no_double_counting():
    """A short invented league. Reveal one game, then playoffs, then final."""
    from tools.season_value import build

    players = [sim.Player(str(i+1), 'Demo', 'QB', 'A', i, 20-i, 0, 0) for i in range(12)]
    db = {p.pid: {'position': 'QB'} for p in players}
    projected = {p.pid: {'pass_td': p.level} for p in players}
    games = [dict(players=[p.pid], starters=[p.pid], players_points={p.pid: p.level}, points=p.level,
                  roster_id=i+1, matchup_id=1+i % 6) for i, p in enumerate(players)]
    bracket = [dict(m=1, r=1, t1=4, t2=5), dict(m=2, r=1, t1=3, t2=6),
               dict(r=2, t1=1, t2_from={'w': 1}), dict(r=2, t1=2, t2_from={'w': 2})]
    client = SimpleNamespace(players=lambda: db, winners_bracket=lambda _: bracket,
                             matchups=lambda *a, **kw: games[::-1],
                             week_stats=lambda *a, **kw: projected, week_projections=lambda *a: projected)

    def replay(through, live=False):
        teams = [sim.Team(i+1, 'Demo', wins=int(through and i < 6), pf=p.level if through else 0)
                 for i, p in enumerate(players)]
        weeks = [2, 3, 4] if through else [1, 2, 3, 4]
        season = sim.Season(weeks, [] if through else [1], {1: [(i, i+6) for i in range(6)]},
                            {}, 6, [[2], [3], [4]], live={1: ()} if live else {})
        players[0].fixed = {1: 20} if live else None
        L = SimpleNamespace(season=2026, league_id='demo', players=players, teams=teams,
                            raw=[dict(pos='QB', pid=p.pid) for p in players], scoring={'pass_td': 1},
                            sim=season, slots=parse_slots(['QB']), playoff_teams=6, reg_end=1,
                            last_scored=through, live_week=1 if live else None)
        x = np.tile(np.arange(20, 8, -1, dtype=float), (3, len(weeks), 1))
        return build(L, client, [(x, x, x)])['rows']['n1']

    initial = replay(0)
    assert initial[0] == 0 and initial[1] > 0
    assert replay(0, live=True) == replay(1)
    assert replay(1)[0] > 0 and replay(1)[1] > 0
    assert sum(replay(1)) == pytest.approx(sum(initial), abs=.01)
    assert replay(4) == initial[::-1]


def test_replacing_a_dual_eligible_receiver_removes_his_score():
    from tools.season_value import _week

    lg = SimpleNamespace(season=2026, last_scored=1, scoring={'rec': 1}, slots=parse_slots(['WR']))
    db = {'1': dict(position='WR'), '2': dict(position='DB', fantasy_positions=['DB', 'WR'])}
    players = [sim.Player('1', 'Demo', 'WR', 'A', 0, 10, 0, 0)]
    games = [dict(players=[pid], starters=[pid], players_points={pid: score})
             for pid, score in [('1', 7), ('2', -2)]]
    client = SimpleNamespace(week_projections=lambda *_: {'1': {'rec': 6}, '2': {'rec': 3}},
                             week_stats=lambda *a, **kw: {})
    (_, gain), _ = _week(lg, client, db, 1, games, players, ['1'], None)
    assert gain[0, 1, 0] == 9
