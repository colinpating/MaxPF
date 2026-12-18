"""The NFL prospect model's projections for the 2025 and 2026 draft classes (title odds over a player's first five
NFL seasons, each after the first counting 8% less, since Dec 7, 2026; three before; by league; TEs with the TE premium in
Super Dynasty), for rookies with too few NFL games to project
(roster_titles.py). Reads a clone of colinpating/NFL-prospect-model.

usage: python3 prospect_recent.py <prospect_model_dir> <out_csv>
"""
import json
import os
import sys

import pandas as pd

import nflweek

src, out = sys.argv[1:3]
base = nflweek.current().season
classes = (base - 1, base)
rows = []
for pos in ('qb', 'rb', 'wr', 'te'):
    for r in json.load(open(os.path.join(src, 'outputs', f'{pos}_players.json')))['rows']:
        if str(r.get('draft_class')) in tuple(map(str, classes)) and r.get('title_superflex') is not None:
            rows.append({'player': r['player'], 'pos': pos.upper(), 'draft_class': int(r['draft_class']), 'pick': r.get('pick'),
                         'title_sf': 100 * float(r['title_tep_superflex'] if pos == 'te' else r['title_superflex']),
                         'title_1qb': 100 * float(r['title_1qb'])})
# Future classes can be present with forecast draft slots only. Don't treat
# an entire pre-draft board as post-draft rookies.
actual = {r['draft_class'] for r in rows if r['pick'] is not None}
if actual != set(classes):
    raise ValueError(f'Prospect model missing drafted class {set(classes) - actual}')
pd.DataFrame(rows).drop_duplicates(['player', 'pos', 'draft_class']).to_csv(out, index=False)
print(len(rows), f'prospects from the {base-1} and {base} classes to', out)
