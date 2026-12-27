"""Rebuild pick prices after a same-roster simulation correction, without refitting players.

Run from current/ with latest.json. Uses the saved per-slot curves, board and
KTC quotes. Normal refresh.sh creates these objects directly from the fits.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ['KTC_FILE'] = str(Path('ktc.csv').resolve())
import roster_titles as rt
from pick_values import DATA, PROSPECT_ROOT, pick_rows
from tools import rookie_sync


def main(snapshot):
    rookie_sync.sync(PROSPECT_ROOT, data=Path(DATA))
    d = json.loads(Path(snapshot).read_text())
    picks = json.loads(Path('pick_values.json').read_text())
    report = json.loads(Path('roster_titles.json').read_text())
    if report['asof'] != d['generated'][:10]:
        raise ValueError('Not the same roster release')
    rt.PICKS = picks
    for lg in report['leagues']:
        key = lg['key']
        source, = [l for l in d['leagues'] if l['name'] == lg['name']]
        players = [p for p in lg['players'] if p['p'] != 'PICK']
        if (source['teams'] != lg['teams'] or source['me'] != lg['me'] or
                sorted((p['n'], p['p'], p['o']) for p in players) !=
                sorted((r['name'], r['pos'], r['owner']) for r in source['rosters'] if r['pos'] in lg['lineup'])):
            raise ValueError('Rosters changed')
        data = picks[key]
        rookie_sync.check_curve(DATA, key, data)
        updated = pick_rows(source, np.array(data['spots_2027']), np.array(data['spots_2028']))
        # The first draft order hasn't changed. Keep the full-fit rounding.
        if not all(all(a[k] == b[k] for k in ('season', 'round', 'frm', 'owner', 'exp', 'lo', 'hi')) for a, b in
                   zip(updated, data['picks'], strict=True) if a['season'] == 2027):
            raise ValueError('Rebuild both draft curves')
        if data['spots_2029'] != data['spots_2028']:
            raise ValueError('Expected one generic curve for both future drafts')
        data['picks'] = [b if a['season'] == 2027 else a for a,b in zip(updated, data['picks'])]
        suf = '' if key == 'sf' else '_1qb'
        g = pd.read_csv(f'ktc_vs_dynasty_title{suf}.csv')
        curve = rt.pays(g.title5, g.ktc)
        rows, lg['ktc_picks'] = rt.priced_picks(source, key, lambda k,v: int(round(k - rt.at(curve, v))))
        lg['players'] = sorted(players + rows, key=lambda z: -(z.get('t5') or -1))
        lg['trades'] = rt.league_trades(source, lg['players'])
        lg['maxpf_next']['rows'] = [{k:r[k] for k in ('i','playoffs','title','exp_pick')} for r in source['next']['rows']]
    for name, obj in [('pick_values',picks),('roster_titles',report)]:
        Path(name+'.json').write_text(json.dumps(obj, allow_nan=False, separators=(',',':')))


if __name__ == '__main__':
    main(sys.argv[1])
