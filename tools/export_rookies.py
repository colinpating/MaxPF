"""Copy the NFL prospect model's latest rookie board into this repo: data/prospect_model_<year>.csv. The simulation
uses its projected NFL draft slots; tools/consensus_board.py builds the draft order (data/rookies_<year>.csv).

Takes the newest forecasts/<year>/<pos>_<date>.csv for each position from a clone of colinpating/NFL-prospect-model:
the player, his projected NFL pick (consensus rank) and his dynasty value by format.

usage: python3 -I tools/export_rookies.py <prospect_model_dir> <year> <out_csv>
"""
import glob, os, sys
import pandas as pd

SRC, YEAR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
rows = []
for pos in ('qb', 'rb', 'wr', 'te'):
    files = sorted(glob.glob(os.path.join(SRC, 'forecasts', YEAR, f'{pos}_*.csv')),
                   key=lambda f: (os.path.basename(f).split('_')[1][:10], int((os.path.splitext(f)[0].split('_') + ['1'])[2])
                                  if len(os.path.splitext(os.path.basename(f))[0].split('_')) > 2 else 1))
    if not files:
        continue
    f = files[-1]
    d = pd.read_csv(f)
    for r in d.itertuples():
        v = float(r.model_value3)
        rows.append({'player': r.player, 'pos': pos.upper(), 'college': r.college, 'proj_pick': float(r.consensus_rank),
                     'value': v,
                     'value_sf': float(getattr(r, 'value_superflex', v)) if pos == 'qb' else v,
                     'value_1qb': float(getattr(r, 'value_1qb', v)) if pos == 'qb' else v,
                     'value_tep': float(getattr(r, 'value_tep', v)) if pos == 'te' else v,
                     'source': os.path.basename(f)})
out = pd.DataFrame(rows).sort_values('value_sf', ascending=False)
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
out.to_csv(OUT, index=False)
print(f'{len(out)} prospects from', sorted(set(out.source)))
