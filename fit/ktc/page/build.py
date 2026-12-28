"""Builds index.html from template.html and the roster values (fit/ktc/roster_titles.py output).

usage: python3 build.py <roster_titles.json> <out.html>
"""
import json
from pathlib import Path
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(sys.argv[1]))
# The standalone finder also searches multi-player deals. Embed only player
# indexes, leaving the price payload and all manual lineup calculations intact.
holds = {}
cautions = {}
future = {}
for league in data['leagues']:
    key = league['key']
    report = Path(sys.argv[1]).parent / 'desk' / f'insights-{key}.json'
    if not report.exists():
        # Historical exports without a review remain usable manually.
        continue
    review = json.loads(report.read_text())
    if (review['league'], review['market'], review['week'], review['built'], review['rosters']) != (
            key, data['ktc_asof'], data['week'], data['built'], data['asof']):
        raise ValueError('Rebuild the review for this roster before generating Redux')
    holds[key] = sorted(map(int, review['checks']))
    cautions[key] = {
        'rb': [i for i, p in enumerate(league['players']) if p['n'] in review['rbFlags']],
        'provisional': review['provisional'],
    }
    needs = json.loads((report.parent / f'needs-{key}.json').read_text())
    if any(needs[k] != review[k] for k in ('review', 'run', 'league', 'years')):
        raise ValueError('Rebuild lineup reports together')
    future[key] = needs['future']
blob = json.dumps(data, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
html = open(os.path.join(here, 'template.html'), encoding='utf-8').read()
for marker, filename in [('/*OFFICE_CSS*/', 'office.css'), ('/*OFFICE_JS*/', 'office.js')]:
    assert html.count(marker) == 1
    with open(os.path.join(here, filename), encoding='utf-8') as asset:
        html = html.replace(marker, asset.read())
core = open(os.path.join(here, 'lineup.cjs'), encoding='utf-8').read().split('// Node exports')[0]
finder = (Path(here) / 'finder.cjs').read_text().split('// Browser code\n', 1)[1].split('// Node exports')[0]
html = html.replace('/*LINEUP*/', core + finder)
assert html.count('/*HOLDS*/') == 1
html = html.replace('/*HOLDS*/', json.dumps(holds, separators=(',', ':')))
assert html.count('/*CAUTIONS*/') == 1
html = html.replace('/*CAUTIONS*/', json.dumps(cautions, separators=(',', ':')))
html = html.replace('/*FUTURE*/', json.dumps(future, separators=(',', ':'), allow_nan=False))
assert html.count('/*DATA*/') == 1
open(sys.argv[2], 'w', encoding='utf-8').write(html.replace('/*DATA*/', blob))
print('wrote', sys.argv[2], len(html) + len(blob), 'bytes')
