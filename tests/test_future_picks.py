"""Third-draft rights, cash and timing. No external data or network."""
import json
from pathlib import Path

import numpy as np
import pytest

from maxpf.league import pick_inventory, pick_transfers
from maxpf.sleeper import Sleeper
from maxpf.tank import spot_values

CURRENT = Path(__file__).resolve().parents[1] / 'fit' / 'ktc' / 'current'


def test_third_right_goes_to_final_owner():
    ids = {3: 0, 8: 1, 12: 2}
    trade = dict(season='2029', round=1, roster_id=12, previous_owner_id=8, owner_id=3)
    changes = pick_transfers([trade, dict(trade, season=2026)], 2026, ids)
    assert changes == {(2029, 1, 2): 0}
    inventory = pick_inventory(2026, 5, len(ids), changes)
    assert len(inventory) == 3 * 5 * len(ids)
    assert [r for r in inventory if r['from'] != r['owner']] == [
        {'season': 2029, 'round': 1, 'from': 2, 'owner': 0}]
    with pytest.raises(ValueError, match='Conflicting'):
        pick_transfers([trade, dict(trade, owner_id=8)], 2026, ids)
    assert Sleeper(fetch=lambda _: []).traded_picks('league') == []
    with pytest.raises(ValueError):
        Sleeper(fetch=lambda _: None).traded_picks('league')


def test_unknown_order_is_not_the_previous_order():
    from fit.ktc.pick_values import pick_rows

    # A deterministic prior order is no reason to carry a lottery win forward.
    order = {'probs': np.eye(12)}
    rights = pick_inventory(2026, 2, 12, {(2029, 2, 0): 1})
    league = dict(season=2026, pick_owners=rights, now=order, next=order)
    curve = np.arange(24 * 5, dtype=float).reshape(24, 5)
    rows = pick_rows(league, curve, curve)
    assert rows[24]['t'] == [0] + list(curve[0])
    assert rows[48]['t'] == [0, 0] + list(curve[:12].mean(axis=0))
    assert rows[60]['t'] == [0, 0] + list(curve[12:].mean(axis=0))
    assert rows[60]['owner'] == 1 and rows[60]['frm'] == 0
    assert all((r['exp'], r['lo'], r['hi']) == (6.5, 2, 11) for r in rows[48:])
    for invalid in (rights[:48], rights[:-1] + [rights[0]], rights + [rights[-1]]):
        with pytest.raises(ValueError, match='MaxPF'):
            pick_rows(dict(league, pick_owners=invalid), curve, curve)


def test_published_third_prices_include_both_years_outside_lineup():
    curve = CURRENT / 'pick_values.json'
    raw = json.loads(curve.read_text())
    for lg in json.loads((CURRENT / 'roster_titles.json').read_text())['leagues']:
        key, year = lg['key'], lg['years'][2]
        fmt = {'superflex': key == 'sf'}
        earlier = spot_values(curve, fmt, year - 1)
        later = spot_values(curve, fmt, year)
        np.testing.assert_allclose(later, earlier / 1.08)
        rows = [p for p in lg['players'] if p.get('season') == year]
        assert len(rows) == len(later)
        split = np.array(raw[key][f'spots_{year}']).reshape(-1, 12, 5).mean(axis=1)
        for p in rows:
            h = p['rd'] - 1
            expected = split[h] / 1.08 ** np.arange(2, 7)
            assert p['generic'] and p['t'][:2] == [0, 0]
            np.testing.assert_allclose(p['t'][2:], expected[:3], atol=2e-6)
            assert abs(p['extra'] - sum(expected[3:])) < 2e-6
            assert abs((sum(p['t']) + p['extra'] - sum(expected)) * 37) < .005
            assert abs(p['t5'] - sum(expected)) < .051
