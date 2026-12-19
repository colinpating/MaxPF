import json

import pytest

from tools.refresh_tank_values import refresh


def test_rejoin_only_matching_snapshot(tmp_path):
    path = tmp_path / 'values.json'
    roster = [{'n': 'A', 'p': 'WR', 'o': 0, 't': [5, 2, 1], 't5': 8}, {'n': 'B', 'p': 'RB', 'o': 0}]
    odds = [dict(i=0, title=.12)]
    league = dict(name='League', teams=['me'], me=0)
    path.write_text(json.dumps(dict(built='2026-12-17', asof='2026-12-16', week=14,
                                    leagues=[dict(league, players=roster, maxpf_next=dict(rows=odds), years=[2027, 2028, 2029])])))
    tank = dict(season=2028, rows=[dict(player='A', pos='WR'), dict(player='B', pos='RB', later=9)],
                ladder=[dict(add='A'), dict(add='B')], base={'title': 12})
    snapshot = dict(generated='2026-12-16', leagues=[dict(league, last_scored=14, updated='2026-12-16',
                                                          now={}, next=dict(tank=tank, rows=odds))])
    refresh(snapshot, path)
    assert tank['rows'][0]['later'] == 3
    assert 'later' not in tank['rows'][1]
    assert tank['ladder'][-1]['later_sold'] == 3
    assert tank['base'] == {'title': 12}
    assert tank['ktc_asof'] == '2026-12-17'
    snapshot['leagues'][0].update(last_scored=18, reg_end=14)
    refresh(snapshot, path)
    odds[0]['title'] = .2
    with pytest.raises(ValueError, match='different simulation'):
        refresh(snapshot, path)
    snapshot['leagues'][0]['last_scored'] = 13
    with pytest.raises(ValueError):
        refresh(snapshot, path)
