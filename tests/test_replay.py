"""League replay (fit/replay.py): what happened, read from a made-up Sleeper league, and the client that makes a past
season look like an earlier week.

  python -m pytest tests/test_replay.py
"""
import os
import sys

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'fit'))
from replay import AsOf, outcome                                    # noqa: E402
from maxpf.sleeper import BASE, Sleeper                              # noqa: E402

# 8 teams, 6 make the playoffs (seeds 1 and 2 have byes). Round 1: 3 beat 6, 5 beat 4. Round 2: 1 beat 3, 5 beat 2,
# and 4 beat 6 for 5th. Final: 5 beat 1; 3rd place: 2 beat 3. So the finish is 5, 1, 2, 3, 4, 6.
BRACKET = [
    {'m': 1, 'r': 1, 't1': 3, 't2': 6, 'w': 3, 'l': 6},
    {'m': 2, 'r': 1, 't1': 4, 't2': 5, 'w': 5, 'l': 4},
    {'m': 3, 'r': 2, 't1': 1, 't2': 3, 't2_from': {'w': 1}, 'w': 1, 'l': 3},
    {'m': 4, 'r': 2, 't1': 2, 't2': 5, 't2_from': {'w': 2}, 'w': 5, 'l': 2},
    {'m': 5, 'r': 2, 'p': 5, 't1': 6, 't2': 4, 't1_from': {'l': 1}, 't2_from': {'l': 2}, 'w': 4, 'l': 6},
    {'m': 6, 'r': 3, 'p': 1, 't1': 1, 't2': 5, 't1_from': {'w': 3}, 't2_from': {'w': 4}, 'w': 5, 'l': 1},
    {'m': 7, 'r': 3, 'p': 3, 't1': 3, 't2': 2, 't1_from': {'l': 3}, 't2_from': {'l': 4}, 'w': 2, 'l': 3},
]
MAXPF = {1: 2000, 2: 1900, 3: 1800, 4: 1700, 5: 1600, 6: 1500, 7: 1300, 8: 1400}


def fake(routes):
    def fetch(url):
        return routes.get(url.replace(BASE + '/', ''))
    return fetch


def league_routes():
    rosters = [{'roster_id': r, 'owner_id': f'u{r}', 'players': [f'p{r}a', f'p{r}b'],
                'settings': {'ppts': MAXPF[r], 'ppts_decimal': 50, 'wins': 9, 'losses': 5}} for r in MAXPF]
    users = [{'user_id': f'u{r}', 'display_name': f'Team {r}'} for r in MAXPF]
    # weeks 1-3: 1 v 2, 3 v 4, 5 v 6, 7 v 8; the lower roster id scores 100 + week, the other 90; each team's player
    # list changes every week (pX-wk)
    mups = {}
    for w in (1, 2, 3):
        mups[w] = [{'roster_id': r, 'matchup_id': (r + 1) // 2, 'points': (100 + w) if r % 2 else 90.0,
                    'players': [f'p{r}-{w}'], 'players_points': {f'p{r}-{w}': 10.0}, 'starters': [f'p{r}-{w}']}
                   for r in MAXPF]
    L = {'league_id': 'L1', 'season': '2024', 'status': 'complete', 'name': 'Test',
         'settings': {'playoff_week_start': 3, 'last_scored_leg': 17}}
    routes = {'league/L1': L, 'league/L1/rosters': rosters, 'league/L1/users': users,
              'league/L1/winners_bracket': BRACKET}
    routes.update({f'league/L1/matchups/{w}': m for w, m in mups.items()})
    return routes


def test_outcome_reads_the_bracket_and_the_draft_rule():
    c = Sleeper(fetch=fake(league_routes()))
    o = outcome(c, c.league('L1'))
    assert o['playoffs'].tolist() == [True] * 6 + [False] * 2
    assert o['place'].tolist() == [2, 3, 4, 5, 1, 6, 0, 0]
    # non-playoff teams by MaxPF, lowest first (7 then 8); then the 5th-place game's winner (4), its loser (6), 4th
    # place, ..., champion last
    assert o['slot'].tolist() == [7, 6, 5, 3, 8, 4, 1, 2]
    assert np.isclose(o['maxpf'][0], 2000.5)
    strict = outcome(c, c.league('L1'), fifth_winner_first=False)      # strictly by finish: 6th place first
    assert strict['slot'].tolist() == [7, 6, 5, 4, 8, 3, 1, 2]


def test_as_of_week_one():
    c = AsOf('L1', 1, db={}, fetch=fake(league_routes()))
    L = c.league('L1')
    assert L['status'] == 'in_season' and L['settings']['last_scored_leg'] == 1
    assert c.state()['week'] == 2 and c.state()['season'] == '2024'
    rs = {r['roster_id']: r for r in c.rosters('L1')}
    assert rs[1]['players'] == ['p1-2']                      # the roster on the eve of week 2 is week 2's list
    assert rs[1]['settings']['wins'] == 1 and rs[2]['settings']['losses'] == 1   # only week 1 is banked
    assert rs[1]['settings']['fpts'] == 101 and 'ppts' not in rs[1]['settings']
    assert c.matchups('L1', 1)[0]['points'] == 101           # week 1 keeps its points
    m2 = c.matchups('L1', 2)
    assert m2[0]['points'] == 0 and m2[0]['players_points'] == {} and m2[0]['matchup_id'] == 1   # week 2 is to come


def test_as_of_preseason():
    c = AsOf('L1', 0, db={}, fetch=fake(league_routes()))
    rs = {r['roster_id']: r for r in c.rosters('L1')}
    assert rs[3]['players'] == ['p3-1'] and rs[3]['settings']['wins'] == 0
    assert c.state()['season_type'] == 'pre'


def test_simulator_fifth_place_order():
    """The simulator's draft order: 6 playoff teams of 8, the 5th-place game's winner picking before its loser or not."""
    from maxpf.lineup import parse_slots
    from maxpf.sim import Player, Season, Team, simulate
    slots = parse_slots(['QB'])
    # one QB each; team i scores 10 * (i + 1) every week, so higher index always wins
    players = [Player(f'q{i}', f'Q{i}', 'QB', 'AAA', i, 10.0, 0.0, 1, 1.0, fixed={w: 10.0 * (i + 1) for w in (15, 16, 17)})
               for i in range(8)]
    teams = [Team(i + 1, f'T{i}', wins=float(i), losses=float(7 - i), pf=float(i)) for i in range(8)]

    def season(flag):
        return Season(weeks=[15, 16, 17], reg_weeks=[], schedule={}, byes={}, playoff_teams=6,
                      playoff_rounds=[[15], [16], [17]], fifth_winner_first=flag)
    for flag, want in ((True, {3: 3, 2: 4}), (False, {2: 3, 3: 4})):   # team: draft slot (two teams miss: slots 1-2)
        res = simulate(players, teams, slots, season(flag), n_sims=50, seed=1)
        # seeds 1-6 are teams 7..2; round 1: 3 v 6 (teams 5, 2) and 4 v 5 (teams 4, 3): teams 2 and 3 lose and play
        # for 5th, which team 3 wins
        assert (res.place[:, 3] == 5).all() and (res.place[:, 2] == 6).all()
        assert all((res.slot[:, t] == s_).all() for t, s_ in want.items())
