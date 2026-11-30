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
Super Dynasty. Refitted Nov 30 after the age curves were tried and taken out again: 0.82 to 0.95 and 0.81 to 0.94;
past 28, seasons 3-5 at 0.86, 0.82 and 0.64. recal.apply uses it (season_age_<league>.json).

The top pulled in (Nov 30, Colin: "ok to fix the top projections"): after recal and the season-by-age correction, the
held-out five-season projections above about 15 ran high (top 6 a base season at 0.81 of projection, Die Nasty 0.77)
and those below a little low; top_fit sets one line with a knee at 15 (Super Dynasty: x 1.095 below, x 0.428 above;
Die Nasty 1.097, 0.487), tested a base season at a time (top 6 to 1.07 and 0.95, squared error 69.8 to 68.3 and 57.9
to 57.0, order unchanged), written to season_age_<league>.json as "top" for recal.apply. Refitted with touchdowns at
usage (dynasty_title.py, Nov 30): x 1.096 and 0.431 (1.104, 0.472); five-season rank 0.573 (0.515). Refitted again for
the Marcel-style projection (QBs, WRs, TEs): x 1.161 and 0.330 (1.146, 0.343); five-season rank 0.590 (0.526).

Also tested (Nov 30), the last scheme printed, not used: a correction for veterans by weighted games behind their level.
Veterans with 40-60 (a lot of missed time) came out at 0.62 of their projection, those with 81+ at 1.18; correcting for
it ranked players about the same (0.570 against 0.567), but the first gap swings from 0.25 to 1.11 season to season and
the second is mostly Travis Kelce.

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
EB, EL = [0, 40, 60, 81, 999], ['<40', '40-60', '60-81', '81+']   # weighted games behind the level (3:2:1, week 12)
KNEE = 15                      # five-season title odds above this are pulled in (fitted below; 10-18 about as good)
TIERS = [(0, 6), (6, 12), (12, 24), (24, 48), (48, 96), (96, 999)]
SHRINK_W = 0.25


def rows():
    comps_all = {p: T.B[(T.B.pos == p) & (T.B.t <= 2024) & (T.B.t >= 2013)] for p in T.LV}
    m = pd.read_csv(os.path.join(HERE, f'replay_title_odds_{T.LG}.csv')).set_index(['pid', 'season']).d_title * 100
    out = []
    for t in range(2016, 2021):
        for p in T.LV:
            c = comps_all[p][comps_all[p].t != t]
            tg = comps_all[p][(comps_all[p].t == t) & (comps_all[p].level_sel > T.LV[p] - 4) & (comps_all[p].g + comps_all[p].g_prev >= 4)]
            M = T.marcel([T.marcel_fit(c, h, T.LV[p]) for h in range(1, 6)], tg, T.LV[p]) if p in T.MARCEL_POS else None
            for i, (_, x) in enumerate(tg.iterrows()):
                if p not in T.MARCEL_POS:
                    cx = c[c.player_id != x.player_id]
                    pr = [T.predict(cx, h, x) for h in range(1, 6)]
                else:
                    pr = list(M[i])
                if p == 'QB':
                    pr = [T.QB_MIX * v + (1 - T.QB_MIX) * T.flat(x) for v in pr]
                out.append(dict(player_id=x.player_id, pos=p, t=t, age=x.age, pick=x.pick, exp=x.exp, n=x.n,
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


def projected5(fr, X):
    """X's five-season title odds after recal and the season-by-age correction, both fitted on fr."""
    f = recal_factor(fr, X)
    g = season_age(fr)
    ab = pd.cut(X.age, AB, labels=AL)
    return sum(X[f'p{h}'].values * f * np.array([g[a][h - 1] for a in ab]) for h in range(1, 6))


def evidence(tr):
    """Veterans (past their first two seasons; recal already sets the young by draft round): after recal and the
    season-by-age correction, actual over projected five-season title odds by weighted games behind the level, shrunk
    toward 1 with a quarter of the bin's weight."""
    r = projected5(tr, tr)
    a = sum(tr[f'a{h}'].values for h in range(1, 6))
    eb = pd.cut(tr.n, EB, labels=EL, right=False).astype(str).values
    vet = ~recal.young(tr.exp)
    out = {}
    for e in EL:
        m = (eb == e) & vet
        den = r[m].sum()
        out[e] = round(float((a[m].sum() + SHRINK_W * den) / (den + SHRINK_W * den)), 3)
    return out


def top_fit(r, a, k=KNEE):
    """Least squares, no intercept: actual five-season title odds = below x min(r, k) + above x max(0, r - k)."""
    X = np.c_[np.minimum(r, k), np.maximum(0, r - k)]
    below, above = np.linalg.lstsq(X, a, rcond=None)[0]
    return float(below), float(above)


def top_apply(r, below, above, k=KNEE):
    return below * np.minimum(r, k) + above * np.maximum(0, r - k)


def by_tier(O, col):
    tier = O.groupby('t')[col].rank(ascending=False, method='first')
    return ' '.join(f'{lo + 1}-{hi}: {O.act5[(tier > lo) & (tier <= hi)].sum() / O[col][(tier > lo) & (tier <= hi)].sum():.2f}'
                    for lo, hi in TIERS)


if __name__ == '__main__':
    H = rows()
    H.to_csv(f'/tmp/nfl/ktc/horizon_{T.LG}.csv', index=False)
    print(f'{T.LG}: {len(H)} players, base seasons 2016-2020')
    for scheme in ('recal', 'recal + season x age', '+ weighted games'):      # the last tested, not used (see above)
        parts = []
        for t in sorted(H.t.unique()):
            tr, te = H[H.t != t], H[H.t == t].copy()
            f = recal_factor(tr, te)
            g = season_age(tr) if scheme != 'recal' else None
            ab = pd.cut(te.age, AB, labels=AL)
            r5 = sum(te[f'p{h}'].values * f * (np.array([g[a][h - 1] for a in ab]) if g else 1.0) for h in range(1, 6))
            if scheme == '+ weighted games':
                ev = evidence(tr)
                vet = ~recal.young(te.exp)
                r5 = r5 * np.where(vet, [ev[e] for e in pd.cut(te.n, EB, labels=EL, right=False).astype(str)], 1.0)
            te['r5'] = r5
            te['act5'] = sum(te[f'a{h}'] for h in range(1, 6))
            parts.append(te)
        O = pd.concat(parts).reset_index(drop=True)
        if scheme == 'recal + season x age':
            OH = O
        r = np.mean([spearmanr(q.r5, q.act5)[0] for _, q in O.groupby('t')])
        calb = ' '.join(f'{a} {q.act5.sum() / q.r5.sum():.2f}' for a, q in O.groupby(pd.cut(O.age, AB, labels=AL), observed=True))
        cale = ' '.join(f'{a} {q.act5.sum() / q.r5.sum():.2f}' for a, q in O.groupby(pd.cut(O.n, EB, labels=EL, right=False), observed=True))
        V = O[~recal.young(O.exp)]
        calv = ' '.join(f'{a} {q.act5.sum() / q.r5.sum():.2f}' for a, q in V.groupby(pd.cut(V.n, EB, labels=EL, right=False), observed=True))
        print(f'  {scheme:22s} held out: five-season rank {r:.3f}, actual/projected by age: {calb}; by weighted games: {cale}; '
              f'veterans by weighted games: {calv}')
    # the top runs high: pull projections above KNEE in, fitted on the held-out rows above, tested a base season at a time
    OH['r5top'] = 0.0
    for t in sorted(OH.t.unique()):
        tr, te = (OH.t != t).values, (OH.t == t).values
        OH.loc[te, 'r5top'] = top_apply(OH.r5.values[te], *top_fit(OH.r5.values[tr], OH.act5.values[tr]))
    top = top_fit(OH.r5.values, OH.act5.values)
    print(f'  top pulled in above {KNEE}: x {top[0]:.3f} below, x {top[1]:.3f} above; held out, squared error '
          f'{np.mean((OH.act5 - OH.r5) ** 2):.1f} -> {np.mean((OH.act5 - OH.r5top) ** 2):.1f}')
    print('    actual/projected by rank a season, before:', by_tier(OH, 'r5'))
    print('    after:                                  ', by_tier(OH, 'r5top'))
    g = season_age(H)
    ev = evidence(H)
    print('  veterans by weighted games x (not used)', ev)
    for a in AL:
        print(f'  {a}: seasons 1-5 x', g[a])
    json.dump({'about': 'horizon_check.py: after recal, each season (1 = 2027) times this, by age band at the base season '
                        '(September 2026); fitted on base seasons 2016-2020 against the replays\' measured title odds',
               'bands': AB, 'labels': AL, 'factors': g,
               'top': {'about': 'then each player\'s five-season total r (undiscounted) becomes below x min(r, knee) + above x '
                                'max(0, r - knee), every season scaled alike: the top ran high held out (horizon_check.py)',
                       'knee': KNEE, 'below': round(top[0], 3), 'above': round(top[1], 3)}},
              open(f'/tmp/nfl/ktc/season_age_{T.LG}_horizon_check.json', 'w'), indent=1)   # since Nov 30, evening, dynasty_title.py writes the page's
