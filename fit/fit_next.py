"""MaxPF's next-season projection: the production fit (Dec 1, 2026). Colin: "Yes to both. I also like the idea of adding
touchdowns based on usage for consistency."

What next_fair.py tested held out, fitted on every target season 2015-2025, once for each point of the base season the app
can run at: before week 1 (w0), after weeks 3, 6, 9, 12 and 15, and after the season (full, week 18 in the app). The app
takes the two nearest and interpolates by week. For each:

- the level, MaxPF's preseason form refitted on base seasons cut at that week, by position on MaxPF's design rows: plain
  (the boosted models' input, and how the app carries a player into league scoring) and with touchdowns at usage (each
  season's points a game less a fitted share of its touchdowns over what usage predicts);
- the boosted level model (LightGBM on next_fair.FEATS), on every player-season with 4+ games the season after;
- games: a logistic for no games and a line for the share of the team's games, by position (tier, age band, the player's
  own share of his teams' games over three seasons at 1 : 0.5 : 0.25, log of his weighted games, and his draft slot and
  NFL years: next_fair_avail.py's dur2), a boosted classifier for no games and a boosted model of the share; all on the
  rows a 12-team league rosters;
- the blend weights, chosen on the held-out predictions at that cut: the level (next_fair_stage2.py's mix_td), the chance
  of no games (next_fair_avail.py's p0_mix, by log loss) and games (its g_mix2).

Writes maxpf/next_params.json and maxpf/next_trees.json.gz (the trees as arrays: maxpf/nextmodel.py evaluates them with
numpy, no LightGBM at run time; this script checks that it reproduces LightGBM's predictions).

usage: python3 -I fit/fit_next.py <rows_dir>      (rows_<cut>.parquet and stage2_<cut>.parquet from next_fair*.py)
"""
import gzip
import json
import os
import sys
import datetime as dt

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, os.pardir))
import next_fair as N
import levels as Lv
from history import POS, MIN_G

CUTS = {'w0': 0, 'w3': 3, 'w6': 6, 'w9': 9, 'w12': 12, 'w15': 15, 'full': 18}
TIERS = [0.8, 1.2]
BANDS = [0, 25.5, 29.5, 32.5, 99]
OUT = os.path.join(HERE, os.pardir, 'maxpf')


def tree_arrays(booster):
    """Each tree as flat arrays: per split node its feature, threshold, default-left flag, missing type (0 none, 1 zero,
    2 NaN) and children (>= 0 a split node, < 0 ~leaf index); per leaf its value."""
    out = []
    for t in booster.dump_model()['tree_info']:
        T = {'f': [], 't': [], 'd': [], 'm': [], 'l': [], 'r': [], 'v': []}

        def walk(n):
            if 'leaf_value' in n:
                T['v'].append(float(n['leaf_value']))
                return -len(T['v'])                     # ~(leaf index)
            assert n['decision_type'] == '<=', n['decision_type']
            i = len(T['f'])
            T['f'].append(int(n['split_feature'])); T['t'].append(float(n['threshold']))
            T['d'].append(int(bool(n['default_left']))); T['m'].append({'None': 0, 'Zero': 1, 'NaN': 2}[n['missing_type']])
            T['l'].append(0); T['r'].append(0)
            T['l'][i] = walk(n['left_child']); T['r'][i] = walk(n['right_child'])
            return i
        walk(t['tree_structure'])
        out.append(T)
    return out


def dmat(Z, aw_fill):
    """The availability models' design (next_fair_avail.py's dmat with the draft columns), with a fixed fill for a
    missing share of team games."""
    M_ = pd.get_dummies(Z[['tier', 'band']].astype(str)).astype(float)
    M_['aw'] = Z.aw.fillna(aw_fill).values
    M_['lwg'] = np.log1p(Z.wg.values)
    y12 = (Z.yrs.fillna(5) <= 2).astype(float).values
    M_['lp'] = Z.logpick.values
    M_['y12'] = y12
    M_['lp_y12'] = Z.logpick.values * y12
    return M_


def fit_cut(rows_dir, cut):
    import lightgbm as lgb
    from sklearn.linear_model import LogisticRegression, LinearRegression
    R = N.prep(pd.read_parquet(os.path.join(rows_dir, f'rows_{cut}.parquet')))
    out = {'level': {}, 'avail': {}}
    lvl = pd.Series(np.nan, index=R.index)
    for pos in POS:
        m = R.position == pos
        th = N.lev_fit(R[m & R.design], pos)
        th_td = N.lev_fit(R[m & R.design], pos, td=True)
        lvl[m] = N.lev_pred(R[m], th, pos)
        n_age = 1 + len(Lv.KNOTS[pos])
        def as_dict(t, td):
            return {'d': float(np.exp(t[0])), 'K0': float(np.exp(t[1])), 'm': float(t[2]), 'age_coef': [float(x) for x in t[3:3 + n_age]],
                    'td': float(t[3 + n_age]) if td else 0.0}
        out['level'][pos] = {'plain': as_dict(th, False), 'td': as_dict(th_td, True)}
    X = R.assign(lvl=lvl)
    # the boosted level model (next_fair.run's `gbm`): every player-season with a game the season after, weighted by its
    # games (per game played, since Dec 13, 2026; before, 4+ games, each once)
    ok, gw = N.level_rows(X)
    gl = lgb.LGBMRegressor(verbose=-1, n_jobs=2, random_state=7, **N.SET).fit(X.loc[ok, N.FEATS], X.loc[ok, 'y'] / X.loc[ok, 'M'],
                                                                               sample_weight=gw[ok].values)
    # games, on the roster rows (next_fair.run's g_dur and g_gbm)
    X['tier'] = np.digitize(X.lvl, TIERS)
    X['band'] = pd.cut(X.age.fillna(27), BANDS, labels=False)
    X['zero'] = (X.gy == 0).astype(float)
    X['share'] = np.where(X.gy > 0, X.gy / X.tg_y, np.nan)
    for pos in POS:
        a = X.roster & (X.position == pos)
        fill = float(X.loc[a, 'aw'].median())
        Da = dmat(X[a], fill)
        lr = LogisticRegression(C=1.0, max_iter=4000).fit(Da, X.loc[a, 'zero'])
        s = a & (X.gy > 0)
        ln = LinearRegression().fit(dmat(X[s], fill).reindex(columns=Da.columns, fill_value=0.0), X.loc[s, 'share'])
        out['avail'][pos] = {'cols': list(Da.columns), 'aw_fill': fill,
                             'zero': {'coef': [float(c) for c in lr.coef_[0]], 'intercept': float(lr.intercept_[0])},
                             'share': {'coef': [float(c) for c in ln.coef_], 'intercept': float(ln.intercept_)}}
    okg = X.roster
    gg = lgb.LGBMRegressor(verbose=-1, n_jobs=2, random_state=7, **N.SET).fit(X.loc[okg, N.FEATS], X.loc[okg, 'gy'] / X.loc[okg, 'tg_y'])
    gz = lgb.LGBMClassifier(verbose=-1, n_jobs=2, random_state=7, **{**N.SET, 'objective': 'binary'}).fit(X.loc[okg, N.FEATS], X.loc[okg, 'zero'])
    # blend weights, from the held-out predictions at this cut (all seasons)
    P = pd.read_parquet(os.path.join(rows_dir, f'stage2_{cut}.parquet'))
    grid = np.linspace(0, 1, 21)
    ok, gw = N.level_rows(P)
    A, aw = P[P.roster & ok], gw[P.roster & ok]
    out['w_level'] = float(grid[np.argmin([(aw * (A.y - ((1 - w) * A.td + w * A.gbm)) ** 2).sum() for w in grid])])
    V = pd.read_parquet(os.path.join(rows_dir, f'avail_{cut}.parquet'))
    C = V[V.roster]
    eps = 1e-6
    ll = lambda y, p: -(y * np.log(np.clip(p, eps, 1 - eps)) + (1 - y) * np.log(np.clip(1 - p, eps, 1 - eps))).sum()
    out['w_zero'] = float(grid[np.argmin([ll(C.zero, (1 - w) * C.p0_dur2 + w * C.p0_gbm) for w in grid])])
    out['w_games'] = float(grid[np.argmin([((C.gy - ((1 - w) * C.g_dur2 + w * C.g_gbm)) ** 2).sum() for w in grid])])
    return out, X, gl, gg, gz


def main():
    rows_dir = sys.argv[1]
    sys.path.insert(0, os.path.join(HERE, os.pardir))
    from maxpf import nextmodel
    params = {'fitted': dt.date.today().isoformat(), 'cuts': CUTS, 'tiers': TIERS, 'bands': BANDS, 'features': N.FEATS,
              'min_g': MIN_G, 'pool_n': {'QB': 32, 'RB': 60, 'WR': 72, 'TE': 32}, 'age_center': Lv.AGE_C,
              'age_knots': Lv.KNOTS, 'lgb': N.SET, 'by_cut': {}}
    trees = {}
    for cut in CUTS:
        o, X, gl, gg, gz = fit_cut(rows_dir, cut)
        params['by_cut'][cut] = o
        trees[cut] = {'level': tree_arrays(gl.booster_), 'games': tree_arrays(gg.booster_), 'zero': tree_arrays(gz.booster_)}
        # the numpy evaluator against LightGBM, on every row (the classifier's trees add up to log odds)
        F = X[N.FEATS].to_numpy(float)
        for name, mine, theirs in (('level', None, gl.predict(X[N.FEATS])), ('games', None, gg.predict(X[N.FEATS])),
                                   ('zero', 'logit', gz.predict_proba(X[N.FEATS])[:, 1])):
            v = nextmodel.forest(nextmodel._arrays(trees[cut][name]), F)
            v = 1 / (1 + np.exp(-v)) if mine == 'logit' else v
            dif = np.abs(v - theirs).max()
            assert dif < 1e-9, (cut, name, dif)
        print(cut, 'weights: level', o['w_level'], 'no games', o['w_zero'], 'games', o['w_games'], '| TD share',
              {p: round(o['level'][p]['td']['td'], 3) for p in POS}, '| trees match LightGBM', flush=True)
    with open(os.path.join(OUT, 'next_params.json'), 'w') as f:
        json.dump(params, f, indent=1)
    with gzip.open(os.path.join(OUT, 'next_trees.json.gz'), 'wt') as f:
        json.dump(trees, f, separators=(',', ':'))
    print('wrote maxpf/next_params.json and maxpf/next_trees.json.gz',
          os.path.getsize(os.path.join(OUT, 'next_trees.json.gz')) // 1024, 'KB')


if __name__ == '__main__':
    main()
