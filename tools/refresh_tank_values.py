"""Rejoin a matching Redux build to a saved MaxPF run without rerunning simulations.

python -I tools/refresh_tank_values.py path/to/latest.json > /tmp/latest.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from maxpf.schedule import counted_week
from tools.publish import KTC_REDUX, with_ktc


def refresh(snapshot, path=KTC_REDUX):
    source = json.loads(Path(path).read_text())
    if not source.get('built') or source['asof'] != snapshot['generated'][:10]:
        raise ValueError("Redux must use this MaxPF roster date")
    for league in snapshot['leagues']:
        matches = [g for g in source['leagues'] if g['name'] == league['name']]
        if len(matches) != 1:
            raise ValueError("Expected one matching league")
        g = matches[0]
        first = league['season'] + 1 if 'season' in league else g['years'][0]
        if (g['years'][0] != first or g['maxpf_next'].get('season', first) != first
                or source.get('season', first - 1) != first - 1
                or ('season' in league and g['years'] != list(range(first, first + 5)))):
            raise ValueError("MaxPF and Redux cover different seasons")
        end = league.get('reg_end', max(league['last_scored'], source['week']))
        week = league['last_scored']
        if source.get('complete'):
            week = min(counted_week(first - 1), week)
        if (league.get('error') or league['next'].get('error') or league['updated'] != snapshot['generated']
                or min(week, end) != min(source['week'], end) or g['teams'] != league['teams']
                or g['me'] != league['me']):
            raise ValueError("League data stale or teams changed")
        # The date alone cannot distinguish two simulations on the same day.
        saved = {row['i']: row for row in league['next']['rows']}
        odds = g['maxpf_next']['rows']
        if (len(odds) != len(saved) or not odds or
                any(any(saved.get(row['i'], {}).get(key) != value for key, value in row.items())
                    for row in odds)):
            raise ValueError("Redux and MaxPF contain different simulation results")
        for tab in ('now', 'next'):
            tank = league[tab].get('tank')
            if not tank:
                continue
            if tank['season'] != first + (tab == 'next'):
                raise ValueError("Tank draft does not match the Redux window")
            if (tank.get('ktc_asof') or '') > source['built']:
                raise ValueError("Refusing an older Redux build")
            ours = [(p['n'], p['p']) for p in g['players'] if p['o'] == g['me']]
            for row in tank['rows']:
                if ours.count((row['player'], row['pos'])) != 1:
                    raise ValueError("Check player identity and ownership before refreshing")
                for field in ('t5', 'later', 'k'):
                    row.pop(field, None)
            with_ktc(tank, g['name'], g['me'], path, first=first)
            if tank.get('ktc_asof') != source['built']:
                raise ValueError("Redux join failed")
    return snapshot


if __name__ == '__main__':
    json.dump(refresh(json.loads(Path(sys.argv[1]).read_text())), sys.stdout, separators=(',', ':'))
