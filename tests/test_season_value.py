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
    capture, active = [], []
    after = sim.simulate(*args, n_sims=31, seed=113, chunk=15, capture=capture, participation=active)
    assert np.concatenate(active).shape == (31, 3, 6)
    assert np.array_equal(before.slot, after.slot)
    assert np.array_equal(before.place, after.place)
    assert np.array_equal(before.week_maxpf, after.week_maxpf)
    assert np.array_equal(np.concatenate([a for _, _, a in capture])[:, 0], np.tile(np.arange(6), (31, 1)))


def test_standalone_export_is_public_and_replaces_failed_run(tmp_path):
    lid = next(iter(desk.LEAGUES))
    lg = dict(id=lid, updated='example', season=2026, last_scored=2, weekly={'live': 3},
              rosters=[dict(pid='1', pos='QB', name='Private', yexp=1), dict(pid='2', pos='K')], sims=50)
    replay = dict(through=2, live=3, rows={'n1': [0., 2.0]}, other='Private',
                  games={'n1': 1}, points={'n1': 12.55}, ownerSwing={'n1': -20.},
                  asOf='2026-01-07T10:00:00+00:00')
    path = tmp_path / f'season-{desk.LEAGUES[lid]}.json'
    desk.export_season(lg, replay, tmp_path)
    assert 'Private' not in path.read_text()
    assert json.loads(path.read_text())["schema"] == 2
    with pytest.raises(ValueError):
        desk.export_season(lg, dict(replay, ownerSwing={'other': 1}), tmp_path)
    with pytest.raises(ValueError):
        desk.export_season(lg, dict(replay, games={'n1': 4}), tmp_path)
    with pytest.raises(ValueError):
        desk.export_season(lg, dict(replay, points={'unknown': 12}), tmp_path)
    desk.export_season(lg, dict(replay, points={'n1': 12.55}), tmp_path)
    with pytest.raises(ValueError, match="Season dollars"):
        desk.export_season(lg, dict(replay, rows={'n1': [50., 0.]}), tmp_path)
    assert json.loads(path.read_text())['points'] == {'n1': 12.55}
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


def test_roll_forward_identical_games_no_double_counting(monkeypatch):
    """A short invented league. Reveal one game, then playoffs, then final."""
    from tools.season_value import build
    # Hold the fixtures fixed here. Realized and future amounts telescope
    # exactly when both the games and schedule stay the same.
    monkeypatch.setattr("tools.season_value._calendars",
                        lambda season, n, teams: np.tile(np.arange(teams), (n, 1)))

    players = [sim.Player(str(i+1), 'Demo', 'QB', 'A', i, 20-i, 0, 0) for i in range(12)]
    db = {p.pid: {'position': 'QB'} for p in players}
    projected = {p.pid: {'pass_td': p.level} for p in players}
    games = [dict(players=[p.pid], starters=[p.pid], players_points={p.pid: p.level}, points=p.level,
                  roster_id=i+1, matchup_id=1+i % 6) for i, p in enumerate(players)]
    bracket = [dict(m=1, r=1, t1=4, t2=5), dict(m=2, r=1, t1=3, t2=6),
               dict(r=2, t1=1, t2_from={'w': 1}), dict(r=2, t1=2, t2_from={'w': 2})]
    client = SimpleNamespace(players=lambda: db, league=lambda _: {'scoring_settings': {'pass_td': 1}},
                             winners_bracket=lambda _: bracket,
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
        return build(L, client, [(x, x, x)], statuses={})['rows']['n1']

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


def test_blank_archive_is_not_a_cheap_displacement():
    """Submitted active starter with a blank, an inactive with a stale line,
    and a truly empty position must not be assigned the same forecast."""
    from tools.season_value import _week

    lg = SimpleNamespace(season=2026, last_scored=4, scoring={'rec': 1}, slots=parse_slots(['WR']))
    db = {pid: dict(position='WR') for pid in ('1', '2', '3', '4')}
    players = [sim.Player(pid, 'Demo', 'WR', 'A', i, 10, 0, 0) for i, pid in enumerate(db)]
    games = [dict(players=[pid], starters=[pid], players_points={pid: score})
             for pid, score in zip(db, [2, 5, 0, 0])]
    games.append(dict(players=[], starters=['0'], players_points={}))
    raw = {'1': {'rec': 7}, '2': {'stats': {}}, '3': {'rec': 24}, '4': {}}
    client = SimpleNamespace(week_projections=lambda *_: raw, week_stats=lambda *a, **kw: {})
    statuses = {'1': 'ACT', '2': 'ACT', '3': 'INA', '4': 'ACT'}

    def run():
        return _week(lg, client, db, 4, games, players, list(db), None,
                     {'2': [15, 14, 12], '3': [18]}, statuses)[0]

    loss, gain = run()
    assert gain[0, 1, 0] == 0     # 7 cannot bump a starter valued at 14
    assert gain[0, 0, 1] == 3     # an active, submitted player can still enter
    assert not gain[:, :, 2].any() and not loss[:, 2].any()
    assert gain[0, 3, 0] == 0     # no history: abstain
    assert gain[0, 4, 0] == 2     # real vacancy
    games[1]['players_points']['2'] = 0
    assert run()[1][0, 0, 1] == -2  # selection unchanged by the box score
    raw['1']['rec'] = 16
    assert run()[1][0, 1, 0] == 2   # a bona fide better projected option can start


def test_calendar_pairs_are_repeatable_and_preserve_divisions():
    from tools.season_value import _calendars

    season = sim.Season([1, 2, 3, 4], [1], {1: [(0, 3), (1, 4), (2, 5)]},
                        {}, 6, [[2], [3], [4]], division=[1, 1, 1, 2, 2, 2])
    order = _calendars(season, 100, 6)
    assert np.array_equal(order, _calendars(season, 100, 6))
    assert np.all(np.sort(order) == np.arange(6))
    assert np.all(np.array(season.division)[order] == season.division)
    assert len(np.unique(order, axis=0)) > 20
    teams = [sim.Team(i + 1, 'Demo') for i in range(6)]
    field = np.arange(24, dtype=float).reshape(1, 4, 6)
    paid = _prizes(teams, season, field, order[:1])
    assert np.array_equal(paid[:, order[0]], _prizes(teams, season, field[:, :, order[0]]))
    gain = np.zeros_like(field)
    gain[0, 0, 1] = 14
    future = np.zeros_like(field)
    future[0, 1:, 1] = 23
    loss = np.zeros_like(field)
    def marginal(change, future=None):
        return _margin(teams, season, field, loss, change, order=order[:1], future=future)
    assert marginal(gain, future) == pytest.approx(marginal(gain + future) - marginal(future))


def test_weekly_status_joins_public_ids_without_using_the_box_score():
    from io import BytesIO
    import pandas as pd
    from tools.season_value import game_status
    wire = BytesIO()
    pd.DataFrame(dict(week=[1, 1, 1], game_type=['REG', 'REG', 'POST'], gsis_id=['g1', None, 'g1'],
                      sleeper_id=[None, '2', '1'], status=['ACT', 'INA', 'RES'])).to_parquet(wire)
    lg = SimpleNamespace(raw=[{'gsis': 'g1', 'pid': '1'}], season=2026, last_scored=1,
                         fetch=lambda url: wire.getvalue())
    assert game_status(lg) == {1: {'1': 'ACT', '2': 'INA'}}
    lg.last_scored = 2
    with pytest.raises(ValueError, match="roster status"):
        game_status(lg)


def test_active_backup_qb_does_not_inherit_an_old_start():
    from tools.season_value import _week
    lg = SimpleNamespace(season=2026, last_scored=3, scoring={'pass_td': 4}, slots=parse_slots(['QB']))
    db = {pid: dict(position='QB') for pid in ['1', '2']}
    players = [sim.Player(pid, 'Demo', 'QB', 'A', i, 10, 0, 0) for i, pid in enumerate(db)]
    games = [dict(players=[pid], starters=[pid], players_points={pid: score})
             for pid, score in [('1', 0), ('2', 18)]]
    client = SimpleNamespace(week_projections=lambda *_: {'2': {'pass_td': 4}}, week_stats=lambda *a, **kw: {})
    (_, gain), _ = _week(lg, client, db, 3, games, players, list(db), None,
                         {'1': [20, 21]}, {'1': 'ACT', '2': 'ACT'})
    assert gain[0, 1, 0] == 0
    assert gain[0, 0, 1] == 0


def test_unrostered_te_uses_banked_rules_without_changing_forecast():
    from tools.season_value import _week
    lg = SimpleNamespace(season=2026, last_scored=1, scoring={'rec': .5, 'bonus_rec_te': .5},
                         slots=parse_slots(['TE']))
    db = {pid: dict(position='TE') for pid in ['1', '2']}
    players = [sim.Player('1', 'Demo', 'TE', 'A', 0, 10, 0, 0)]
    games = [dict(players=['2'], starters=['2'], players_points={'2': 3})]
    client = SimpleNamespace(week_projections=lambda *_: {'1': {'rec': 5}, '2': {'rec': 2}},
                             week_stats=lambda *a, **kw: {'1': {'rec': 4}})
    totals = {}
    (_, gain), _ = _week(lg, client, db, 1, games, players, ['1'], None,
                         production=totals, scoring={'rec': .5, 'bonus_rec_te': .75})
    assert gain[0, 0, 0] == 2
    assert totals == {'1': 4}
    assert lg.scoring['bonus_rec_te'] == .5


def test_history_and_live_use_the_same_starter_screen():
    from tools.season_value import starter_estimate
    for status in ('INA', 'RES', 'PUP'):
        assert starter_estimate(status, 13, True, 'WR', [11]) is None
    assert starter_estimate('ACT', 0, True, 'QB', [23, 24]) is None
    assert starter_estimate('ACT', 0, False, 'RB', [8, 7]) is None
    assert starter_estimate('ACT', 0, True, 'WR', [1, 11, 16, 14]) == 14
    assert starter_estimate('ACT', 5, True, 'WR', [11, 16, 14]) == 5


@pytest.mark.parametrize("key,nfl,draft", [("sf", 2.826129, 3.275353), ("1qb", 3.201067, 3.819286)])
def test_typical_cash_is_per_season_not_per_positive_week(key, nfl, draft):
    from tools.typical import dollars, split, LV, RULE
    for pos, bar in LV[RULE[key][0]].items():
        for rookie, rate in [(True, draft), (False, nfl)]:
            assert dollars(key, pos, rookie, 2 * bar + 4, 2) == pytest.approx(4 * rate, abs=.00001)
            assert dollars(key, pos, rookie, bar - 2, 1) == 0
            # A later bust eats into a good start. Missing the game costs nothing.
            scores = np.array([[bar - 4], [0.]])
            active = np.array([[True], [False]])
            first, later = split(key, pos, rookie, bar + 2, 1, scores, active)
            assert first == round(2 * rate, 2)
            assert first + later == pytest.approx(round(rate, 2))
            assert split(key, pos, rookie, 2 * bar + 4, 2, scores[:, :0], active[:, :0]) == [round(4 * rate, 2), 0]


def test_typical_live_and_playoff_games_once_without_owner_dependence():
    from tools.typical import build, dollars
    lid = next(lid for lid, k in desk.LEAGUES.items() if k == "sf")
    players = [sim.Player(str(i), 'Demo', 'TE', 'A', i, 10, 0, 0) for i in range(2)]
    for p in players:
        p.fixed = {2: 50}
    lg = SimpleNamespace(league_id=lid, season=2026, last_scored=1, live_week=2,
                         sim=SimpleNamespace(weeks=[1, 2, 3]), players=players,
                         scoring={"rec": .5, "bonus_rec_te": .5},
                         raw=[dict(pos='TE', pid=p.pid, owner=p.owner, yexp=1) for p in players])
    c = SimpleNamespace(week_stats=lambda _, w, **kw: {p.pid: dict(gp=1, rec=10) for p in players})
    x = np.array([[[99., 99.], [50., 50.], [12., 12.]]])
    out = build(lg, c, [(x, x, None)], [x > 0])
    assert out["games"] == {"n0": 2, "n1": 2}
    assert out["points"] == {"n0": 20, "n1": 20}
    assert out["rows"]["n0"] == out["rows"]["n1"]
    assert sum(out["rows"]["n0"]) == pytest.approx(round(dollars("sf", "TE", False, 32, 3), 2))


def test_owner_context_only_replaces_the_viewers_start():
    from tools.season_value import _viewer_swings
    teams = [sim.Team(i + 1, str(i), wins=10-i) for i in range(6)]
    season = sim.Season([1, 2, 3, 4], [1], {}, {}, 6, [[2], [3], [4]])
    table = np.array([[[100, 100, 20, 20, 10, 9], [0, 0, 70, 70, 50, 50],
                       [90, 90, 70, 70, 50, 50], [100, 80, 60, 40, 0, 0]]], float)
    assert _viewer_swings(teams, season, table, 0, {"9": {0: 10}, "8": {3: 21}}) == {
        "n9": 20., "n8": 2450.}
    assert table[0, 0, 0] == 100
