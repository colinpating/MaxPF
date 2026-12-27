"""Copy the NFL prospect model's latest rookie board into this repo: data/prospect_model_<year>.csv. The simulation
uses its projected NFL draft slots, and its values when a manager's own picks go down his board (the hub page does this
for Colin's team); tools/consensus_board.py builds everyone else's draft order (data/rookies_<year>.csv).

Takes the newest forecasts/<year>/<pos>_<date>.csv for each position from the specified forecast directory, including
the player and his projected NFL pick (consensus rank); his dynasty value by format comes from the model's outputs at
the replacement levels measured for Colin's leagues (since Nov 29, 2026: the _m fields for backs, receivers and TEs,
and each league's value for QBs), falling back to the snapshot's value; and the value each adds to an average
team over his first five seasons, each after the first counting 8% less (the model's target since Dec 7, 2026; his
first three before), by league (title_sf, title_1qb; title_tep_* with the TE premium; the model's title_ fields). The
two league prices include the relative career adjustment in $3,700 units. title_points_* carry the five
undiscounted contributions to those prices in $37 units.
Alternate TE settings retain title probabilities.

Also writes rookies_<year>_consensus_sources.csv next to <out_csv>: the published rookie rankings and mocks behind
everyone else's draft order, one row per player per list, from the prospect model's boards/dynasty_mocks_<year>.json
(since Nov 30, 2026: one list for both projects, and the same rule, so the prospect model's 2027 class tab and
tools/consensus_board.py give the same order). Names are written after the model's aliases.

usage: python3 -I tools/export_rookies.py <prospect_model_dir> <year> <out_csv>
"""
import glob, json, os, sys
import pandas as pd

SRC, YEAR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
rows = []
for pos in ('qb', 'rb', 'wr', 'te'):
    files = sorted(glob.glob(os.path.join(SRC, 'forecasts', YEAR, f'{pos}_*.csv')),
                   key=lambda f: (os.path.basename(f).split('_')[1][:10], int(os.path.splitext(os.path.basename(f))[0].split('_')[2])
                                  if len(os.path.splitext(os.path.basename(f))[0].split('_')) > 2 else 1))
    if not files:
        if '--strict' in sys.argv:
            raise ValueError(f'{pos}: missing {YEAR} prospect forecast')
        continue
    f = files[-1]
    d = pd.read_csv(f)
    op = os.path.join(SRC, 'outputs', f'{pos}_players.json')
    doc = json.load(open(op)) if os.path.exists(op) else {}
    o = pd.DataFrame(doc['rows']) if doc else pd.DataFrame(columns=['player', 'draft_class'])
    if 'title_points_sf_1' in o and doc.get('price_basis') != 'career-adjacent-2025':
        raise ValueError(f'{pos}: refresh the prospect exports with career pricing first')
    if 'title_points_sf_1' in o and not any(x.get('label') == 'Payout value' for x in doc.get('meta', [])):
        raise ValueError(f'{pos}: update the prospect repo before importing its payout prices')
    o = o[o.draft_class == int(YEAR)]
    if '--strict' in sys.argv:
        # The projection and the payout path come from different files.
        # Never attach a new forecast to yesterday's annual estimates.
        rank = 'mdd_rank' if pos == 'wr' else 'consensus_rank'
        if (d.empty or d.player.duplicated().any() or o.player.duplicated().any()
                or set(d.player) != set(o.player) or rank not in o
                or not d.consensus_rank.eq(d.player.map(o.set_index('player')[rank])).all()
                or not all(f'title_points_{key}_{i}' in o for key in ('sf','1qb') for i in range(1,6))):
            raise ValueError(f'{pos}: incomplete or mismatched {YEAR} forecast and model outputs')
    o = o.drop_duplicates('player').set_index('player')
    g = lambda name, col, default: float(o.at[name, col]) if name in o.index and col in o and pd.notna(o.at[name, col]) else default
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
                     # Five-year value added to an average team, each season after the first counting 8%
                     # less (three until Dec 7, 2026), by league (TEs with and without the TE premium), from the model's
                     # title_ fields (since Nov 29, 2026)
                     'title_sf': g(r.player, 'title_superflex', float('nan')), 'title_1qb': g(r.player, 'title_1qb', float('nan')),
                     'title_tep_sf': g(r.player, 'title_tep_superflex' if pos == 'te' else 'title_superflex', float('nan')),
                     'title_tep_1qb': g(r.player, 'title_tep_1qb' if pos == 'te' else 'title_1qb', float('nan')),
                     'source': os.path.basename(f)})
        if any(c.startswith('title_points_') for c in o.columns):
            for key in ('sf', '1qb'):
                for i in range(1, 6):
                    col = f'title_points_{key}_{i}'
                    rows[-1][col] = float(o.at[r.player, col])
out = pd.DataFrame(rows).sort_values('value_sf', ascending=False)
if any(c.startswith('title_points_') for c in out):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fit', 'ktc'))
    from prospect_years import annual_prices
    annual_prices(out, 'sf', 100 * out.title_tep_sf)
    annual_prices(out, '1qb', 100 * out.title_1qb)
    out['price_unit'] = 'payout37'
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
