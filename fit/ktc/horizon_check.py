"""Are seasons 4 and 5 projected as well as seasons 1-3? (Nov 30, 2026)

recal.py fits its factors on three-season totals, but the page adds up five. This holds out base seasons 2016-2020
(the ones with five seasons since), projects each player's next five seasons with dynasty_title.py's comparables,
recalibrates them the way recal.py does, and sets each season against the title odds the replays measured for it.

Found: the five-season totals came out about right for players under 25 and about a quarter too high past 28, mostly
in seasons 3-5 (players past 28 fade faster than their comparables did on average). A correction for each season
(1-5) and age band (under 25, 25-27, 28 and up), shrunk toward 1 with a quarter of the cell's weight, fixes that held
out a season at a time (28 and up, actual over projected: 0.79 to 0.94 Super Dynasty, 0.77 to 0.93 Die Nasty) while
players rank the same (0.568 and 0.567; 0.505 and 0.502). Refitted once dynasty_title.predict adjusted for age too
(Nov 30): 0.82 to 0.95 and 0.81 to 0.94; past 28 it now cuts seasons 3-5 to 0.86, 0.82 and 0.64 of the projection in
Super Dynasty. recal.apply uses it (season_age_<league>.json).

usage: python3 horizon_check.py [sf|1qb]     (writes season_age_<league>.json beside it and /tmp/nfl/ktc/horizon_<league>.csv)
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dynasty_title as T                      # reads the league from the command line
import recal

AB, AL = [0, 25, 28, 45], ['<25', '25-28', '28+']
SHRINK_W = 0.25


def rows():
    comps_all = {p: T.B[(T.B.pos == p) & (T.B.t <= 2024) & (T.B.t >= 2013)] for p in T.LV}
    m = pd.read_csv(os.path.join(HERE, f'replay_title_odds_{T.LG}.csv')).set_index(['pid', 'season']).d_title * 100
    out = []
    for t in range(2016, 2021):
        for p in T.LV:
            cm = T.fit_curve(p, t)
            c = comps_all[p][comps_all[p].t != t]
            tg = comps_all[p][(comps_all[p].t == t) & (comps_all[p].level_raw > T.LV[p] - 4) & (comps_all[p].g + comps_all[p].g_prev >= 4)]
            for _, x in tg.iterrows():
                cx = c[c.player_id != x.player_id]
                pr = T.with_curve([T.predict(cx, h, x) for h in range(1, 6)], x, cm)
                if p == 'QB':
                    pr = [T.QB_MIX * v + (1 - T.QB_MIX) * T.flat(x) for v in pr]
                out.append(dict(player_id=x.player_id, pos=p, t=t, age=x.age, pick=x.pick, exp=x.exp,
                                **{f'p{h}': pr[h - 1] for h in range(1, 6)},
                                **{f'a{h}': m.get((x.player_id, t + h), 0.0) for h in range(1, 6)}))
    return pd.DataFrame(out)


def recal_factor(tr, X):
    """recal.py's factor for each row of X, fitted on tr's first three seasons."""
    tr = tr.assign(pred3=tr.p1 + tr.p2 + tr.p3, act3=tr.a1 + tr.a2 + tr.a3)
    cal, cell = recal.factors(tr)
    rd = pd.cut(X.pick, recal.ROUNDS, labels=recal.RLAB)
    band = pd.cut(X.age, recal.BANDS, labels=recal.LAB)
    return np.array([cell.get((p, r if y else b), cal[p]) for p, b, r, y in zip(X.pos, band, rd, recal.young(X.exp))])


def season_age(tr):
    f = recal_factor(tr, tr)
    ab = pd.cut(tr.age, AB, labels=AL)
    g = {}
    for a in AL:
        m = (ab == a).values
        g[a] = []
        for h in range(1, 6):
            num, den = tr[f'a{h}'].values[m].sum(), (tr[f'p{h}'].values[m] * f[m]).sum()
            k = SHRINK_W * den
            g[a].append(round(float((num + k) / (den + k)), 3))
    return g


if __name__ == '__main__':
    H = rows()
    H.to_csv(f'/tmp/nfl/ktc/horizon_{T.LG}.csv', index=False)
    print(f'{T.LG}: {len(H)} players, base seasons 2016-2020')
    for scheme in ('recal', 'recal + season x age'):
        parts = []
        for t in sorted(H.t.unique()):
            tr, te = H[H.t != t], H[H.t == t].copy()
            f = recal_factor(tr, te)
            g = season_age(tr) if scheme != 'recal' else None
            ab = pd.cut(te.age, AB, labels=AL)
            te['r5'] = sum(te[f'p{h}'].values * f * (np.array([g[a][h - 1] for a in ab]) if g else 1.0) for h in range(1, 6))
            te['a5'] = sum(te[f'a{h}'] for h in range(1, 6))
            parts.append(te)
        O = pd.concat(parts)
        r = np.mean([spearmanr(q.r5, q.a5)[0] for _, q in O.groupby('t')])
        calb = ' '.join(f'{a} {q.a5.sum() / q.r5.sum():.2f}' for a, q in O.groupby(pd.cut(O.age, AB, labels=AL), observed=True))
        print(f'  {scheme:22s} held out: five-season rank {r:.3f}, actual/projected by age: {calb}')
    g = season_age(H)
    for a in AL:
        print(f'  {a}: seasons 1-5 x', g[a])
    json.dump({'about': 'horizon_check.py: after recal, each season (1 = 2027) times this, by age band at the base season '
                        '(September 2026); fitted on base seasons 2016-2020 against the replays\' measured title odds',
               'bands': AB, 'labels': AL, 'factors': g}, open(os.path.join(HERE, f'season_age_{T.LG}.json'), 'w'), indent=1)
