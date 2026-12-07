"""Playoff scenarios: paths through a team's own games and the other games that swing it, on made-up simulations
where the answer is known.

  python -m pytest tests/test_scenarios.py
"""
import os
import sys
from types import SimpleNamespace as NS

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))
from maxpf.report import playoff_scenarios, scenario_lines, standings
from maxpf.sim import Team


def league(n=20000, seed=0):
    """Four teams, one week left: 0 v 1 and 2 v 3. Team 0 is in if it wins, or if it loses and team 3 beats team 2;
    team 1 is in only by winning; teams 2 and 3 are settled."""
    rng = np.random.default_rng(seed)
    a01 = rng.random(n) < 0.6                     # team 0 beats team 1 60% of the time
    a23 = rng.random(n) < 0.3                     # team 2 beats team 3 30% of the time
    no = np.zeros(n, bool)
    po = np.zeros((n, 4), bool)
    po[:, 0] = a01 | ~a23
    po[:, 1] = ~a01
    po[:, 2] = True
    teams = [Team(1, 'A', wins=5, losses=3, pf=900.0), Team(2, 'B', wins=4, losses=4, pf=950.0),
             Team(3, 'C', wins=6, losses=2, pf=1000.0), Team(4, 'D', wins=1, losses=7, pf=700.0)]
    sim = NS(reg_weeks=[14], schedule={14: [(0, 1), (2, 3)]}, live={}, median_win=False, division=None)
    L = NS(teams=teams, sim=sim, live_week=None, playoff_teams=2)
    res = NS(n_sims=n, playoffs=po, games=[(14, 0, 1, a01, no), (14, 2, 3, a23, no)])
    return L, res, a01, a23


def test_paths_and_swings():
    L, res, a01, a23 = league()
    sc = playoff_scenarios(L, res)
    assert set(sc['teams']) == {0, 1}                       # 2 is in and 3 is out every time
    A = sc['teams'][0]
    assert A['own'] == [0]
    win, lose = A['rows']                                   # wins first
    assert win['path'] == [True] and win['record'] == '6-3' and win['p'] == 1.0 and win['games'] == []
    assert lose['path'] == [False] and lose['record'] == '5-4'
    assert abs(win['share'] - a01.mean()) < 1e-3 and abs(lose['p'] - (~a23).mean()) < 0.01
    (g,) = lose['games']                                    # losing, team 0 needs team 3 to beat team 2
    assert g['g'] == 1 and g['p_a'] == 0.0 and g['p_b'] == 1.0
    B = sc['teams'][1]
    assert [r['p'] for r in B['rows']] == [1.0, 0.0] and all(not r['games'] for r in B['rows'])
    lines = scenario_lines(L, sc, 0)
    assert lines[0].startswith('Win wk 14 (6-3): playoffs >99%')
    assert lines[2].strip().startswith('wk 14: D over C: >99% (if C wins: 0%)')


def test_noise_is_not_a_swing():
    L, res, a01, a23 = league()
    res.playoffs[:, 1] = np.random.default_rng(1).random(res.n_sims) < 0.5     # team 1: a coin flip, whatever happens
    sc = playoff_scenarios(L, res)
    assert all(not r['games'] for r in sc['teams'][1]['rows'])


def test_many_games_left_counts_wins():
    L, res, a01, a23 = league()
    L.sim.reg_weeks = [11, 12, 13, 14]
    no = np.zeros(res.n_sims, bool)
    rng = np.random.default_rng(2)
    extra = [(w, 0, 1, rng.random(res.n_sims) < 0.5, no) for w in (11, 12, 13)]
    res.games = extra + res.games
    sc = playoff_scenarios(L, res, max_path=3)
    rows = sc['teams'][0]['rows']
    assert all(r['path'] is None for r in rows) and [r['wins'] for r in rows] == sorted((r['wins'] for r in rows), reverse=True)
    assert abs(sum(r['share'] for r in rows) + sc['teams'][0]['other'] - 1) < 0.01
    assert rows[0]['record'] == f"{5 + rows[0]['wins']}-{3 + 4 - rows[0]['wins']}"


def test_standings_order():
    L, res, _, _ = league()
    st = standings(L, res)
    assert [r['i'] for r in st] == [2, 0, 1, 3]
    assert st[1]['left'] == [{'week': 14, 'opp': 1}] and st[0]['now'] is None
