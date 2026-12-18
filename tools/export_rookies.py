"""Copy the NFL prospect model's latest rookie board into this repo: data/prospect_model_<year>.csv. The simulation
uses its projected NFL draft slots, and its values when a manager's own picks go down his board (the hub page does this
for Colin's team); tools/consensus_board.py builds everyone else's draft order (data/rookies_<year>.csv).

Takes the newest forecasts/<year>/<pos>_<date>.csv for each position from a clone of colinpating/NFL-prospect-model:
the player and his projected NFL pick (consensus rank); his dynasty value by format comes from the model's outputs at
the replacement levels measured for Colin's leagues (since Nov 29, 2026: the _m fields for backs, receivers and TEs,
and each league's value for QBs), falling back to the snapshot's value; and the title odds each adds to an average
team over his first five seasons, each after the first counting 8% less (the model's target since Dec 7, 2026; his
first three before), by league (title_sf, title_1qb and title_tep_* with the TE premium). The
draft values are over the same five seasons. With the PAR export, trade_sf and trade_1qb are the league-specific
trade forecasts. Keep title_* on the original model for the simulated manager's draft order.

Also writes rookies_<year>_consensus_sources.csv next to <out_csv>: the published rookie rankings and mocks behind
everyone else's draft order, one row per player per list, from the prospect model's boards/dynasty_mocks_<year>.json
(since Nov 30, 2026: one list for both projects, and the same rule, so the prospect model's 2027 class tab and
tools/consensus_board.py give the same order). Names are written after the model's aliases.

usage: python3 -I tools/export_rookies.py <prospect_model_dir> <year> <out_csv>
"""
import glob, json, os, sys
import numpy as np
import pandas as pd

SRC, YEAR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
par = os.path.exists(os.path.join(SRC, 'boards', 'trade_par.json')) and int(YEAR) >= 2027
rows = []
for pos in ('qb', 'rb', 'wr', 'te'):
    files = sorted(glob.glob(os.path.join(SRC, 'forecasts', YEAR, f'{pos}_*.csv')),
                   key=lambda f: (os.path.basename(f).split('_')[1][:10], int((os.path.splitext(f)[0].split('_') + ['1'])[2])
                                  if len(os.path.splitext(os.path.basename(f))[0].split('_')) > 2 else 1))
    if not files:
        if par:
            raise ValueError(f"Missing {pos} board for {YEAR}")
        continue
    f = files[-1]
    d = pd.read_csv(f)
    op = os.path.join(SRC, 'outputs', f'{pos}_players.json')
    o = pd.DataFrame(json.load(open(op))['rows']) if os.path.exists(op) else pd.DataFrame(columns=['player', 'draft_class'])
    o = o[o.draft_class == int(YEAR)]
    if par and (o.player.duplicated().any() or d.player.duplicated().any() or set(o.player) != set(d.player)):
        raise ValueError(f'PAR board does not match the {pos} {YEAR} snapshot')
    o = o.drop_duplicates('player').set_index('player')
    g = lambda name, col, default: float(o.at[name, col]) if name in o.index and col in o and pd.notna(o.at[name, col]) else default
    # A partial prospect refresh would mix pricing methods across positions. Keep archived boards readable.
    if par:
        required = ['par_superflex', 'par_1qb', 'title_tep_superflex' if pos == 'te' else 'title_superflex', 'title_1qb']
        if o.reindex(columns=required).isna().any().any():
            raise ValueError(f'Incomplete PAR export for {pos} {YEAR}. Rebuild the prospect outputs first.')
    for r in d.itertuples():
        v0 = float(r.model_value3)
        v = g(r.player, 'capcar_value3_m', v0) if pos != 'qb' else v0
        vsf = g(r.player, 'value_superflex', float(getattr(r, 'value_superflex', v))) if pos == 'qb' else v
        # a QB's value depends on the league: value_sf and value_1qb; value and value_tep repeat the superflex one (until
        # Dec 12, 2026 they held the model's fit-scale value, about twice as big, which no code read but a sort on value would)
        rows.append({'player': r.player, 'pos': pos.upper(), 'college': r.college, 'proj_pick': float(r.consensus_rank),
                     'value': vsf,
                     'value_sf': vsf,
                     'value_1qb': g(r.player, 'value_1qb', float(getattr(r, 'value_1qb', v))) if pos == 'qb' else v,
                     'value_tep': g(r.player, 'value_tep_m', float(getattr(r, 'value_tep', v))) if pos == 'te' else vsf,
                     # title odds added to an average team over his first five seasons, each after the first counting 8%
                     # less (three until Dec 7, 2026), by league (TEs with and without the TE premium), from the model's
                     # title_ fields (since Nov 29, 2026)
                     'title_sf': g(r.player, 'title_superflex', float('nan')), 'title_1qb': g(r.player, 'title_1qb', float('nan')),
                     'title_tep_sf': g(r.player, 'title_tep_superflex' if pos == 'te' else 'title_superflex', float('nan')),
                     'title_tep_1qb': g(r.player, 'title_tep_1qb' if pos == 'te' else 'title_1qb', float('nan')),
                     'source': os.path.basename(f)})
out = pd.DataFrame(rows).sort_values('value_sf', ascending=False)
if par:
    # Redux prices include the SF TE scoring change. The manager still drafts by the previous
    # measured-level curve. Reproduce its rounding so consensus breaks exactly the same ties.
    out['trade_sf'] = out.title_tep_sf
    out['trade_1qb'] = out.title_1qb
    curves = json.load(open(os.path.join(SRC, 'boards', 'title_odds.json')))
    for fmt, league in [('sf', 'superflex'), ('1qb', '1qb')]:
        c = curves[league]
        for prefix in ('', 'tep_'):
            v = out['value_' + fmt]
            if prefix:
                v = v.where(out.pos != 'TE', out.value_tep)
            out['title_' + prefix + fmt] = np.round(c['c'] + c['a'] * (np.maximum(0., v) / 100) ** c['g'], 4)
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
out.to_csv(OUT, index=False)
print(f'{len(out)} prospects from', sorted(set(out.source)))

# the rankings and mocks behind the consensus order, from the prospect model's list
mf = os.path.join(SRC, 'boards', f'dynasty_mocks_{YEAR}.json')
if os.path.exists(mf):
    M = json.load(open(mf))
    lists = []
    for m in M['mocks']:
        fmt = 'sf' if m['format'] == 'superflex' else '1qb'
        name = f"{m['source']} {'superflex' if fmt == 'sf' else '1QB'} {m['kind']}" + (' (TE premium)' if m['tep'] else '')
        for k, (player, pos, school) in enumerate(m['picks'], start=1):
            lists.append({'source': name, 'format': fmt, 'classes': str(m['classes']), 'date': m['date'], 'url': m['url'],
                          'rank': k, 'player': M['aliases'].get(player, player), 'pos': pos})
    lists = pd.DataFrame(lists)
    assert lists.groupby(['source', 'format']).ngroups == len(M['mocks']), 'two lists would share a name'
    sp = os.path.join(os.path.dirname(os.path.abspath(OUT)), f'rookies_{YEAR}_consensus_sources.csv')
    lists.to_csv(sp, index=False)
    print(f'{lists.source.nunique()} rankings and mocks ({len(lists)} rows) from {os.path.basename(mf)} to {sp}')
else:
    print(f'no {mf}: the consensus sources were left as they are')
