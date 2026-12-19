"""The NFL prospect model's projections for the 2025 and 2026 draft classes (career prices allocated over a player's first five
NFL seasons, each after the first counting 8% less, since Dec 7, 2026; three before; by league; TEs at 1.00 per catch in
Super Dynasty), for rookies with too few NFL games to project
(roster_titles.py). Reads a clone of colinpating/NFL-prospect-model.

usage: python3 prospect_recent.py <prospect_model_dir> <out_csv>
"""
import json
import os
import sys

import pandas as pd

src, out = sys.argv[1:3]
rows = []
for pos in ('qb', 'rb', 'wr', 'te'):
    doc = json.load(open(os.path.join(src, 'outputs', f'{pos}_players.json')))
    if doc.get('price_basis') != 'career-relative-2025':
        raise ValueError(f'{pos}: refresh the prospect exports with career pricing first')
    if not any(x.get('label') == 'Payout value' for x in doc.get('meta', [])):
        raise ValueError(f'{pos}: expected payout prices. Refresh the prospect exports first.')
    for r in doc['rows']:
        if str(r.get('draft_class')) in ('2025', '2026') and r.get('title_superflex') is not None:
            rows.append({'player': r['player'], 'pos': pos.upper(), 'draft_class': int(r['draft_class']), 'pick': r.get('pick'),
                         'title_sf': 100 * float(r['title_tep_superflex'] if pos == 'te' else r['title_superflex']),
                         'title_1qb': 100 * float(r['title_1qb'])})
            rows[-1].update({k: v for k, v in r.items() if k.startswith('title_points_')})
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prospect_years import annual_prices
data = pd.DataFrame(rows)
for key in ('sf', '1qb'):
    if len(data):
        annual_prices(data, key, data['title_' + key])
data.drop_duplicates(['player', 'pos', 'draft_class']).to_csv(out, index=False)
print(len(rows), 'prospects from the 2025 and 2026 classes to', out)
