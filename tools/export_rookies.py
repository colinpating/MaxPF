"""Copy the NFL prospect model's latest rookie board into this repo: data/prospect_model_<year>.csv. The simulation
uses its projected NFL draft slots, and its values when a manager's own picks go down his board (the hub page does this
for Colin's team); tools/consensus_board.py builds everyone else's draft order (data/rookies_<year>.csv).

Takes the newest forecasts/<year>/<pos>_<date>.csv for each position from a clone of colinpating/NFL-prospect-model:
the player and his projected NFL pick (consensus rank); his dynasty value by format comes from the model's outputs at
the replacement levels measured for Colin's leagues (since Nov 29, 2026: the _m fields for backs, receivers and TEs,
and each league's value for QBs), falling back to the snapshot's value; and the title odds each adds to an average
team over his first three seasons, by league (title_sf, title_1qb; title_tep_* with the TE premium; the model's title_
fields).

usage: python3 -I tools/export_rookies.py <prospect_model_dir> <year> <out_csv>
"""
import glob, json, os, sys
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
    op = os.path.join(SRC, 'outputs', f'{pos}_players.json')
    o = pd.DataFrame(json.load(open(op))['rows']) if os.path.exists(op) else pd.DataFrame(columns=['player', 'draft_class'])
    o = o[o.draft_class == int(YEAR)].drop_duplicates('player').set_index('player')
    g = lambda name, col, default: float(o.at[name, col]) if name in o.index and col in o and pd.notna(o.at[name, col]) else default
    for r in d.itertuples():
        v0 = float(r.model_value3)
        v = g(r.player, 'capcar_value3_m', v0) if pos != 'qb' else v0
        rows.append({'player': r.player, 'pos': pos.upper(), 'college': r.college, 'proj_pick': float(r.consensus_rank),
                     'value': v,
                     'value_sf': g(r.player, 'value_superflex', float(getattr(r, 'value_superflex', v))) if pos == 'qb' else v,
                     'value_1qb': g(r.player, 'value_1qb', float(getattr(r, 'value_1qb', v))) if pos == 'qb' else v,
                     'value_tep': g(r.player, 'value_tep_m', float(getattr(r, 'value_tep', v))) if pos == 'te' else v,
                     # title odds added to an average team over his first three seasons, by league (TEs with and without
                     # the TE premium), from the model's title_ fields (since Nov 29, 2026)
                     'title_sf': g(r.player, 'title_superflex', float('nan')), 'title_1qb': g(r.player, 'title_1qb', float('nan')),
                     'title_tep_sf': g(r.player, 'title_tep_superflex' if pos == 'te' else 'title_superflex', float('nan')),
                     'title_tep_1qb': g(r.player, 'title_tep_1qb' if pos == 'te' else 'title_1qb', float('nan')),
                     'source': os.path.basename(f)})
out = pd.DataFrame(rows).sort_values('value_sf', ascending=False)
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
out.to_csv(OUT, index=False)
print(f'{len(out)} prospects from', sorted(set(out.source)))
