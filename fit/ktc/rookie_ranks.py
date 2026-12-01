"""Where real rookie drafts put each class's players: FantasyPros' expert consensus rookie rankings (1QB) and superflex
dynasty rankings (rookies only), as DynastyProcess archives them (github.com/dynastyprocess/data, files/db_fpecr.parquet),
from the last ranking before September of each class's rookie year, 2021-2025. Each ranked rookie is matched to his
NFL draft slot (nflverse players), so pick_values.py can order older classes the way rookie drafts actually run.

Positions are the ones each player was drafted at (nflverse draft_picks; players lists today's).

usage: python3 -I rookie_ranks.py <db_fpecr.parquet> <players.parquet> <draft_picks.csv> <out.csv>
"""
import re
import sys

import numpy as np
import pandas as pd

norm = lambda s: re.sub(r'\s+', ' ', re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', re.sub(r"[^a-z ]", '', str(s).lower().replace('-', ' ')))).strip()
# FantasyPros' names that differ from nflverse's beyond punctuation and suffixes (Dec 1, 2026: both were left unranked before)
FP_ALIAS = {'ken walker': 'kenneth walker', 'dwayne eskridge': 'dee eskridge'}
fp_key = lambda s: FP_ALIAS.get(norm(s), norm(s))

fp, pl, dpk, out = sys.argv[1:5]
d = pd.read_parquet(fp, columns=['ecr_type', 'player', 'pos', 'ecr', 'scrape_date'])
d['date'] = pd.to_datetime(d.scrape_date)
P = pd.read_parquet(pl).drop_duplicates('gsis_id')
DP = pd.read_csv(dpk, low_memory=False).dropna(subset=['gsis_id']).drop_duplicates('gsis_id').set_index('gsis_id').position
P['position'] = P.gsis_id.map(DP).fillna(P.position).replace({'FB': 'RB'})
P = P[P.position.isin(['QB', 'RB', 'WR', 'TE'])]
rows = []
for y in range(2021, 2026):
    R = P[P.rookie_season == y].copy()
    R['key'] = R.display_name.map(norm)
    R['pick'] = R.draft_pick.fillna(300.0).clip(upper=300.0)
    for lg, et in (('1qb', 'drk'), ('sf', 'dsf')):
        w = d[(d.ecr_type == et) & (d.date >= f'{y}-05-01') & (d.date < f'{y}-09-01')]
        if w.empty:
            continue
        t = w[w.date == w.date.max()].copy()
        t['key'] = t.player.map(fp_key)
        t = t[t.key.isin(set(R.key))].sort_values('ecr')           # the class's rookies, in the experts' order
        t['rank'] = np.arange(1, len(t) + 1)
        m = R.merge(t[['key', 'rank']], on='key', how='left')
        for _, x in m.iterrows():
            rows.append(dict(season=y, league=lg, player=x.display_name, pos=x.position,
                             pick=x.pick, rank=x['rank'], ranked=pd.notna(x['rank']), n_ranked=len(t), date=str(w.date.max().date())))
O = pd.DataFrame(rows)
O.to_csv(out, index=False)
for (y, lg), g in O.groupby(['season', 'league']):
    top = g[g.ranked].sort_values('rank').head(8)
    print(y, lg, g.date.iloc[0], 'ranked', int(g.ranked.sum()), 'of', len(g), '|', '; '.join(f"{p} {pos} {int(k)}" for p, pos, k in zip(top.player, top.pos, top.pick)))
