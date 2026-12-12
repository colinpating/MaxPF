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
    # a 2028 pick's first season is 2028 (one year out) and its fifth falls past 2031
    assert np.isclose(v28[1], sum(d ** -(h + 1) for h in range(4)))
    assert np.isclose(v28[0], 5 / d + 4 / d ** 2 + 3 / d ** 3 + 2 / d ** 4)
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
