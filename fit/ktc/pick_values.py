"""Draft picks in title odds over 2027-31, for the trade-check page (roster_titles.py adds them to each league).

A pick is worth the title odds its player adds over his first seasons inside 2027-31 (five for a 2027 pick, four for a
2028 pick), averaged over the rookies taken at that spot in past rookie drafts. Those drafts are rebuilt from the NFL
classes of 2013-2021 (five seasons of results each): each class's QBs, RBs, WRs and TEs in order of what their position
and NFL draft slot were worth on average in that league's scoring (a smooth fit over all nine classes), which is roughly
how rookie drafts run once the NFL draft is done. Values by spot are smoothed over neighbouring spots and kept from
rising down the board. Each pick's spot follows the MaxPF page's odds of each team's draft slot (both leagues draft in
the same order every round).

usage: python3 pick_values.py <latest.json> <out.json>     (prints the value of each spot in both leagues)
"""
import json
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, '/home/claude/maxpf'); sys.path.insert(0, '/home/claude/maxpf/fit')
from history import weekly

LEAGUES = {'sf': dict(LV=dict(QB=14.79725, RB=9.018, WR=9.7785, TE=9.09225), K=0.0712, TE_BONUS=0.75),
           '1qb': dict(LV=dict(QB=18.01575, RB=9.018, WR=9.7785, TE=7.77475), K=0.0862, TE_BONUS=0.0)}
CLASSES = list(range(2013, 2022))
H, TEAMS, ROUNDS = 5, 12, 4
UDFA = 300.0                     # undrafted: valued like the latest picks, as MaxPF does


def kern(x, y, x0, bw):
    w = np.exp(-0.5 * ((np.asarray(x)[None, :] - np.asarray(x0)[:, None]) / bw) ** 2)
    return (w * np.asarray(y)[None, :]).sum(1) / w.sum(1)


def slot_values(d, P, lg):
    """(ROUNDS * TEAMS, H) title odds a season, years 1-5 after the draft, for each overall spot in a rookie draft."""
    pts = d.pts + np.where(d.position == 'TE', lg['TE_BONUS'] * d.receptions.fillna(0), 0.0)
    S = d.assign(pl=pts).groupby(['player_id', 'season']).agg(g=('pts', 'size'), pts=('pl', 'sum'))
    R = P[P.rookie_season.isin(CLASSES) & P.position.isin(list(lg['LV']))].copy()
    R['pick'] = R.draft_pick.fillna(UDFA).clip(upper=UDFA)
    for h in range(1, H + 1):
        key = list(zip(R.gsis_id, R.rookie_season.astype(int) + h - 1))
        g = np.array([S.g.get(k, 0) for k in key], float)
        p = np.array([S.pts.get(k, 0.0) for k in key])
        R[f'y{h}'] = lg['K'] * np.maximum(0.0, p - R.position.map(lg['LV']).values * g)
    R['y'] = R[[f'y{h}' for h in range(1, H + 1)]].sum(axis=1)
    # what a position and NFL slot are worth on average: smooth in log(pick), by position, fitted on the other classes
    # so a class's own results don't move its own order
    R['exp'] = 0.0
    for pos, g in R.groupby('position'):
        for c in CLASSES:
            tr, te = g[g.rookie_season != c], g[g.rookie_season == c]
            if len(te):
                R.loc[te.index, 'exp'] = kern(np.log(tr.pick), tr.y, np.log(te.pick), 0.35)
    R = R.sort_values(['rookie_season', 'exp'], ascending=[True, False])
    R['spot'] = R.groupby('rookie_season').cumcount() + 1
    n = ROUNDS * TEAMS
    top = R[R.spot <= n]
    raw = top.groupby('spot')[[f'y{h}' for h in range(1, H + 1)]].mean().reindex(range(1, n + 1)).fillna(0.0).values
    spots = np.arange(1, n + 1)
    V = np.column_stack([np.minimum.accumulate(kern(spots, raw[:, h], spots, 2.0)) for h in range(H)])
    mix = top.groupby('spot').position.agg(lambda s: ''.join(sorted(s.str[0]))).reindex(spots).fillna('')
    return V, mix


def pick_rows(L, V):
    """Every pick of the next two drafts with its owner, where it should land and its title odds by season."""
    yrs = list(range(L['season'] + 1, L['season'] + 1 + H))
    probs = {L['season'] + 1: np.array(L['now']['probs']), L['season'] + 2: np.array(L['next']['probs'])}
    out = []
    for po in L['pick_owners']:
        s, r, o = po['season'], po['round'], po['from']
        pr = probs[s][o] / probs[s][o].sum()
        spot = TEAMS * (r - 1) + np.arange(TEAMS)           # 0-based overall spot for each slot this round
        lag = s - yrs[0]                                   # a 2028 pick's player starts a season into 2027-31
        t = [0.0] * H
        for h in range(H - lag):
            t[h + lag] = float(pr @ V[spot, h])
        cum = np.cumsum(pr)
        lo, hi = int(np.searchsorted(cum, 0.1)) + 1, int(np.searchsorted(cum, 0.9)) + 1
        out.append(dict(season=s, round=r, frm=o, owner=po['owner'], exp=round(float(pr @ np.arange(1, TEAMS + 1)), 2),
                        lo=lo, hi=hi, t=[round(x, 2) for x in t], t5=round(sum(t), 1)))
    return out


def main():
    latest, out = sys.argv[1:3]
    D = json.load(open(latest))
    d = weekly('/tmp/nfl/raw', 2012, 2026)
    d = d[(d.week <= 17) & d.position.isin(['QB', 'RB', 'WR', 'TE'])]
    P = pd.read_parquet('/tmp/nfl/raw/players.parquet').drop_duplicates('gsis_id')
    res = {}
    for L in D['leagues']:
        key = 'sf' if 'superflex' in L['slots'] else '1qb'
        V, mix = slot_values(d, P, LEAGUES[key])
        tot = V.sum(axis=1)
        print(f"{L['name']}: title odds over five seasons by overall spot (positions taken there, 2013-21)")
        for r in range(ROUNDS):
            print('  round', r + 1, ' '.join(f'{tot[r * TEAMS + j]:4.1f}' for j in range(TEAMS)),
                  '|', ' '.join(mix.iloc[r * TEAMS + j] for j in range(0, TEAMS, 3)))
        res[key] = dict(spots=[[round(float(x), 3) for x in row] for row in V], picks=pick_rows(L, V))
    json.dump(res, open(out, 'w'), separators=(',', ':'))
    print('wrote', out)


if __name__ == '__main__':
    main()
