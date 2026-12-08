"""How good are the players managers in Colin's leagues actually pick up and start, against who was available? (Dec 8, 2026;
Colin, on the replays' waiver pickups: "Cant you sim who actually is available based on roster size or go back historical
rosters and pick ups?" and "Pretty slim pickings?")

From the leagues' Sleeper history (tools/collect_league_history.py, the data-league branch): each week from week 2, a pickup
start is a player a team starts who wasn't on its roster the week before and came by waiver or free agency (not trade).
Who was available: every QB, RB, WR and TE with a Sleeper projection that week who was on no roster the week before.
A pickup's rank is his place among them at his position by Sleeper's projection for that week (1 = the best available).
The replays (fit/calibrate_levels.py, CL_WAIVER_RANK) let every team start the k-th best available each week, so the ranks
actual pickups reached say what k fits these leagues.

usage: python3 -I fit/waiver_history.py <league_history_dir> <sleeper_dir>
"""
import os
import sys

import numpy as np
import pandas as pd

H, SD = sys.argv[1], sys.argv[2]
POS = ('QB', 'RB', 'WR', 'TE')
L = pd.read_csv(os.path.join(H, 'leagues.csv'), dtype={'league_id': str})
W = pd.read_csv(os.path.join(H, 'weeks.csv.gz'), dtype={'league_id': str, 'player_id': str})
T = pd.read_csv(os.path.join(H, 'transactions.csv.gz'), dtype={'league_id': str, 'player_id': str})
SP = pd.read_csv(os.path.join(SD, 'sleeper_players.csv.gz'), dtype=str)
PR = pd.read_csv(os.path.join(SD, 'sleeper_projections.csv.gz'), dtype={'player_id': str}, usecols=['season', 'week', 'player_id', 'pts_half_ppr'])
posof = SP.set_index('player_id').position.to_dict()
proj = PR.set_index(['season', 'week', 'player_id']).pts_half_ppr.to_dict()
W['pos'] = W.player_id.map(posof)
name = L.set_index('league_id').name.to_dict()
adds = T[(T.action == 'add') & T.type.isin(['waiver', 'free_agent']) & (T.status == 'complete')]
addset = set(zip(adds.league_id, adds.season, adds.roster_id, adds.player_id, adds.week))

rows = []
for (lid, yr), g in W.groupby(['league_id', 'season']):
    played = g.groupby('week').points.apply(lambda s: (s.fillna(0) != 0).any())
    weeks = [w for w in sorted(g.week.unique()) if played.get(w, False)]
    ros = {w: g[g.week == w] for w in weeks}
    pp = PR[PR.season == yr]
    for w in weeks:
        if w == 1 or w - 1 not in ros:
            continue
        prev = ros[w - 1]
        on_prev = set(prev.player_id)
        prev_by = prev.groupby('roster_id').player_id.apply(set).to_dict()
        cur = ros[w]
        pool = pp[(pp.week == w) & (pp.pts_half_ppr > 0.5) & ~pp.player_id.isin(on_prev)].assign(pos=lambda d: d.player_id.map(posof))
        starts = cur[(cur.starter == 1) & cur.pos.isin(POS)]
        for r in starts.itertuples():
            if r.player_id in prev_by.get(r.roster_id, set()):
                continue
            if not any((lid, yr, r.roster_id, r.player_id, wk) in addset for wk in (w - 1, w)):
                continue                                        # came by trade, or not a completed pickup
            pr = proj.get((yr, w, r.player_id), np.nan)
            q = pool[pool.pos == r.pos].pts_half_ppr.sort_values(ascending=False).values
            rank = int((q > pr).sum()) + 1 if np.isfinite(pr) else np.nan
            rows.append(dict(league=name.get(lid), season=yr, week=w, roster_id=r.roster_id, player_id=r.player_id, pos=r.pos,
                             proj=pr, best_free=q[0] if len(q) else np.nan, third_free=q[2] if len(q) > 2 else np.nan,
                             rank=rank, points=r.points, n_free=len(q)))
    for w in weeks:
        pass
X = pd.DataFrame(rows)
teamweeks = W[W.pos.notna()].groupby(['league_id', 'season']).apply(lambda g: g[['week', 'roster_id']].drop_duplicates().shape[0], include_groups=False)
print(f'{len(X)} pickup starts in {int(teamweeks.sum())} team-weeks')
for lg, g in X.groupby('league'):
    tw = int(teamweeks[[k for k in teamweeks.index if name.get(k[0]) == lg]].sum())
    print(f'\n== {lg}: seasons {sorted(g.season.unique())}, {tw} team-weeks')
    for q in POS:
        x = g[(g.pos == q) & g['rank'].notna()]
        if not len(x):
            print(f'  {q}: none'); continue
        rk = x['rank']
        print(f'  {q}: {len(x)} pickup starts ({100 * len(x) / tw:.1f} per 100 team-weeks); rank among available: median {rk.median():.0f} '
              f'(middle half {rk.quantile(.25):.0f}-{rk.quantile(.75):.0f}), best available {100 * (rk == 1).mean():.0f}%, top 3 {100 * (rk <= 3).mean():.0f}%, '
              f'top 6 {100 * (rk <= 6).mean():.0f}%; projected {x.proj.mean():.1f} against the best available {x.best_free.mean():.1f} and the 3rd {x.third_free.mean():.1f}; '
              f'scored {x.points.mean():.1f}')
X.to_csv(os.path.join(H, 'pickup_starts.csv'), index=False)
