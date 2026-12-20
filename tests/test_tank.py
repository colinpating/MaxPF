"""Tank sell list helpers (maxpf/tank.py): KTC Redux's spot values by draft year, and which picks count as the
manager's, on made-up drafts where the answer is known.

  python -m pytest tests/test_tank.py
"""
import json
import os
import sys
from types import SimpleNamespace as NS

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))
from maxpf.sim import Player
from maxpf.tank import gone, owned_value, spot_values


def test_spot_values_discount(tmp_path):
    rows = [[5.0, 4.0, 3.0, 2.0, 1.0], [1.0, 1.0, 1.0, 1.0, 1.0]]
    p = tmp_path / 'pv.json'
    p.write_text(json.dumps({'sf': {'spots_2027': rows, 'spots_2028': rows}}))
    v27 = spot_values(str(p), {'superflex': True}, 2027)
    v28 = spot_values(str(p), {'superflex': True}, 2028)
    d = 1.08
    assert np.isclose(v27[1], sum(d ** -h for h in range(5)))
    # a 2028 pick retains its fifth season, discounted back five years
    assert np.isclose(v28[1], sum(d ** -(h + 1) for h in range(5)))
    assert np.isclose(v28[0], 5 / d + 4 / d ** 2 + 3 / d ** 3 + 2 / d ** 4 + 1 / d ** 5)
    assert spot_values(str(p), {'superflex': False}, 2027) is None
    assert spot_values(str(tmp_path / 'missing.json'), {'superflex': True}, 2027) is None


def test_owned_value_follows_traded_picks():
    T = 3
    vals = np.arange(1, 2 * T + 1, dtype=float)                 # 1.01 = 1, ..., 2.03 = 6
    # manager 0 traded his 1st to team 2 and owns team 1's 2nd
    L = NS(teams=[0, 1, 2], draft_rounds=2, picks={(2028, 1, 0): 2, (2028, 2, 1): 0})
    slot = np.array([[1, 2, 3], [3, 1, 2]])                    # each sim: the slot of each original team
    v = owned_value(L, slot, 0, 2028, vals)
    # sim 0: own 2nd at slot 1 -> 2.01 (4) + team 1's 2nd at slot 2 -> 2.02 (5); sim 1: 2.03 (6) + 2.01 (4)
    assert np.allclose(v, [9.0, 10.0])
    L.draft_type = 'snake'                                      # round 2 runs backwards
    v = owned_value(L, slot, 0, 2028, vals)
    assert np.allclose(v, [6 + 5, 4 + 6])


def test_gone_keeps_the_column():
    p = Player('1', 'A', 'WR', 'SF', 0, 12.0, 0.2, 1, p_lost=0.1, draws=np.ones(4))
    g = gone(p)
    assert g.level == 0.0 and g.p_lost == 1.0 and g.draws.shape == (4,) and not g.draws.any()
    assert p.level == 12.0 and p.draws.all()               # the original is untouched


def test_rounds_past_the_values_dont_count():
    T = 3
    vals = np.arange(1, 2 * T + 1, dtype=float)                 # KTC Redux values two rounds; the league drafts three
    L = NS(teams=[0, 1, 2], draft_rounds=3, picks={})
    slot = np.array([[1, 2, 3]])
    assert np.allclose(owned_value(L, slot, 0, 2028, vals), [1 + 4])


def test_weekly_high_uses_starters_regular_only_and_shares_ties():
    from maxpf.sim import Team, Season, _finish
    s = Season([1, 2], [1], {}, {}, 0, [])
    act = np.array([[[99, 99], [20, 90]], [[55, 77], [92, 25]]])
    best = np.array([[[120, 100], [99, 108]], [[100, 82], [92, 30]]])
    r = _finish([Team(i, str(i)) for i in range(2)], s, best, act, {1: 0, 2: 1}, 2)
    np.testing.assert_equal(r.high_wins, [[.5, .5], [0, 1]])


def test_prize_cost_is_paired_all_finishes_and_weekly():
    from maxpf.tank import _measure, _diff
    league = NS(teams=[0], picks={}, draft_rounds=0)
    zeros = np.zeros((4, 1))
    sim = NS(slot=np.ones((4, 1)), maxpf=zeros, pf=zeros, playoffs=zeros,
             place=np.arange(1, 5)[:, None], high_wins=np.array([[0], [0], [.5], [1]]))
    kept = _measure(league, sim, 0, 2028, None)
    np.testing.assert_equal(kept['prizes'], [3700, 1250, 520, 40])
    sim.high_wins = sim.place = zeros
    change = _diff(_measure(league, sim, 0, 2028, None), kept)
    assert change['cost'] == -change['net'] == round(5510 / 4 / 37, 2)


def test_reprice_owned_slot_distribution_on_new_curve(tmp_path):
    from tools.refresh_tank_values import reprice
    p = tmp_path / 'prices.json'
    p.write_text(json.dumps({'sf': {'spots_2028': [[v * 1.08, 0, 0, 0, 0] for v in (15, 7, 4, 2)]}}))
    def scenario(n, cash):
        return dict(prizes=cash, slots={'1-1': [n, 4-n], '2-0': [2, 2]}, net_se=.1, pick_value=0)
    t = dict(basis='five-season-all-prizes', season=2028, curve=[], base=scenario(1, 111),
             rows=[scenario(2, 74)], ladder=[scenario(4, 0)], skip_waivers=scenario(1, 74))
    reprice(t, 'sf', p)
    assert t['base']['pick_value'] == 12 and t['ladder'][0]['pick_value'] == 18
    assert t['ladder'][0]['gain'] == 6 and t['ladder'][0]['net'] == 3
    assert t['ladder'][0]['gain_cash'] == 222
    assert 'net_se' not in t['ladder'][0]
    assert t['rows'][0]['net'] == 1 and t['skip_waivers']['net'] == -1
