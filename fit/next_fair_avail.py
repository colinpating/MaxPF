"""Availability next season, a closer look (Dec 1, 2026). The own-availability logistic (next_fair.py's p0_dur) gives young
high picks with few games the no-games odds of fringe players: round 1 picks in NFL years 1-2 with a predicted chance above
40% averaged 55-62% predicted, 0-6% happened; young picks overall 6-16% predicted, 4-5% happened. Held out as next_fair.py
(target seasons x ten player groups; the level from next_fair's held-out predictions), against it:

  dur2  the logistic and the share line with draft slot and NFL years added (log pick, NFL years 1-2, their product)
  gbm   a boosted classifier for no games (LightGBM on next_fair.FEATS, the roster rows)
  mix   dur2 and gbm, the weight chosen on the other seasons

Scored on the roster rows: log loss and Brier score for no games, overall and by group (young high picks, young later picks,
veterans), and games next season (dur2's games and their mixes with the boosted games model) against g_mix.

usage: python3 -I fit/next_fair_avail.py <rows_dir> <cut> [<cut> ...]    (after next_fair.py run and next_fair_stage2.py)
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, os.pardir))
import next_fair as N
from history import POS

TIERS, BANDS = [0.8, 1.2], [0, 25.5, 29.5, 32.5, 99]


def dmat(Z, fill, draft=False):
    M_ = pd.get_dummies(Z[['tier', 'band']].astype(str)).astype(float)
    M_['aw'] = Z.aw.fillna(fill).values
    M_['lwg'] = np.log1p(Z.wg.values)
    if draft:
        y12 = (Z.yrs.fillna(5) <= 2).astype(float).values
        M_['lp'] = Z.logpick.values
        M_['y12'] = y12
        M_['lp_y12'] = Z.logpick.values * y12
    return M_


def run(rows_dir, cut):
    import lightgbm as lgb
    from sklearn.linear_model import LogisticRegression, LinearRegression
    R = N.prep(pd.read_parquet(os.path.join(rows_dir, f'rows_{cut}.parquet')))
    S2 = pd.read_parquet(os.path.join(rows_dir, f'stage2_{cut}.parquet'))[['player_id', 'season', 'inc', 'g_gbm', 'g_mix', 'g_dur']]
    R = R.merge(S2, on=['player_id', 'season'], how='left')
    R['lvl'] = R.inc / R.M
    R['tier'] = np.digitize(R.lvl, TIERS)
    R['band'] = pd.cut(R.age.fillna(27), BANDS, labels=False)
    R['zero'] = (R.gy == 0).astype(float)
    R['share'] = np.where(R.gy > 0, R.gy / R.tg_y, np.nan)
    for c in ('p0_dur', 'p0_dur2', 'p0_gbm', 'g_dur_re', 'g_dur2'):
        R[c] = np.nan
    for S in range(N.FIRST_T, N.LAST_T + 1):
        for g in range(N.NF):
            tr = (R.season != S) & (R.grp != g) & R.roster
            te = (R.season == S) & (R.grp == g)
            if not te.any():
                continue
            for pos in POS:
                a, b = tr & (R.position == pos), te & (R.position == pos)
                if not b.any():
                    continue
                fill = R.loc[a, 'aw'].median()
                for draft, pc, gc in ((False, 'p0_dur', 'g_dur_re'), (True, 'p0_dur2', 'g_dur2')):
                    Da = dmat(R[a], fill, draft)
                    Db = dmat(R[b], fill, draft).reindex(columns=Da.columns, fill_value=0.0)
                    pz = LogisticRegression(C=1.0, max_iter=4000).fit(Da, R.loc[a, 'zero']).predict_proba(Db)[:, 1]
                    s = a & (R.gy > 0)
                    ln = LinearRegression().fit(dmat(R[s], fill, draft).reindex(columns=Da.columns, fill_value=0.0), R.loc[s, 'share'])
                    R.loc[b, pc] = pz
                    R.loc[b, gc] = (1 - pz) * np.clip(ln.predict(Db), 0.05, 1.0) * R.loc[b, 'tg_y'].values
            clf = lgb.LGBMClassifier(verbose=-1, n_jobs=2, random_state=7, **{**N.SET, 'objective': 'binary'})
            clf.fit(R.loc[tr, N.FEATS], R.loc[tr, 'zero'])
            R.loc[te, 'p0_gbm'] = clf.predict_proba(R.loc[te, N.FEATS])[:, 1]
    # stage 2: weights chosen on the other seasons
    grid = np.linspace(0, 1, 21)
    eps = 1e-6
    ll = lambda y, p: -(y * np.log(np.clip(p, eps, 1 - eps)) + (1 - y) * np.log(np.clip(1 - p, eps, 1 - eps)))
    for c in ('p0_mix', 'g_mix2', 'g_mixp'):
        R[c] = np.nan
    for S in range(N.FIRST_T, N.LAST_T + 1):
        o, s = R.roster & (R.season != S), R.season == S
        w = grid[np.argmin([ll(R.loc[o, 'zero'], (1 - x) * R.loc[o, 'p0_dur2'] + x * R.loc[o, 'p0_gbm']).sum() for x in grid])]
        R.loc[s, 'p0_mix'] = (1 - w) * R.loc[s, 'p0_dur2'] + w * R.loc[s, 'p0_gbm']
        w2 = grid[np.argmin([((R.loc[o, 'gy'] - ((1 - x) * R.loc[o, 'g_dur2'] + x * R.loc[o, 'g_gbm'])) ** 2).sum() for x in grid])]
        R.loc[s, 'g_mix2'] = (1 - w2) * R.loc[s, 'g_dur2'] + w2 * R.loc[s, 'g_gbm']
    R.to_parquet(os.path.join(rows_dir, f'avail_{cut}.parquet'))
    # scores
    C = R[R.roster].copy()
    C['grp2'] = np.where((C.yrs <= 2) & (C['round'] <= 2), 'young r1-2', np.where(C.yrs <= 2, 'young r3+', 'vet'))
    print(f'\n{cut}: no games next season, roster rows ({len(C)}; {C.zero.mean():.3f} had none)')
    for c in ('p0_dur', 'p0_dur2', 'p0_gbm', 'p0_mix'):
        by = C.groupby('grp2').apply(lambda d: f'{d[c].mean():.3f} vs {d.zero.mean():.3f}', include_groups=False).to_dict()
        hi = C[(C['round'] <= 1) & (C.yrs <= 2) & (C.p0_dur > 0.4)]
        print(f'  {c:8s} log loss {ll(C.zero, C[c]).mean():.4f}  Brier {((C.zero - C[c]) ** 2).mean():.4f}  by group {by}  '
              f'| round 1, years 1-2, p0_dur > 0.4 ({len(hi)}): {hi[c].mean():.3f} vs {hi.zero.mean():.3f}')
    print('  games (MSE):', '  '.join(f'{c} {((C.gy - C[c]) ** 2).mean():.2f}' for c in ('g_dur', 'g_dur_re', 'g_dur2', 'g_mix', 'g_mix2')))
    for c in ('g_mix', 'g_mix2'):
        print(f'  {c} by group:', C.groupby('grp2').apply(lambda d: f'{d[c].mean():.2f} vs {d.gy.mean():.2f}', include_groups=False).to_dict())


if __name__ == '__main__':
    for cut in sys.argv[2:]:
        run(sys.argv[1], cut)
