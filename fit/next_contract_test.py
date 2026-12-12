"""Do the contract inputs help MaxPF's next-season boosted models? (Dec 12, 2026; Colin: "Ok go ahead on next steps", the
audit's fourth fix.) The trade check dropped the same four inputs on Dec 2 (fit/ktc/contract_test.py): their gain there came
from "none on file", a gap in OverTheCap's history (nflverse) for 2013-2016 that mostly marks fringe players, and none of
today's players is without a contract. MaxPF's boosted models (fit_next.py: the level, the share of the team's games and
the chance of no games) still take them, fitted on 2015-2025 from the same file.

Specified before running. The rows, folds and settings are next_fair.py's: target seasons 2015-2025 held out one at a time
and players split into ten groups, the in-fold level (MaxPF's preseason form refitted on the fold) as a feature, the same
LightGBM settings (next_fair.SET), cuts at the end of the base season (full) and at week 12 (w12). Versions:
  A  next_fair.FEATS, the inputs the app uses now
  B  without the four contract inputs (cap share, years left, rookie deal, guaranteed share)
  C  the contract's type only (rookie deal or not; c_apy, c_left and c_gtd dropped), as the trade check also tried
Measures, held out, on the rows a 12-team league rosters: squared error of points a game next season (players with 4+
games), of games next season (the share model times the team's games) and log loss of no games, each overall, on the rows
with a contract on file at the base season and on those without; 95% ranges from resampling whole target seasons.
Rule: keep the contract inputs only if A beats B on the rows with a contract on file with a range clear of zero, in the
level or games; otherwise B, the simpler model and the trade check's, replaces A (C only if it beats B the same way).

Result (Dec 12, 2026; next_contract_test.txt), on the rows with a contract on file (3,480 of 3,564), B against A:
  level     full +0.0% (-1.0 to +0.9), w12 +0.1% (-0.7 to +0.9): no difference
  games     full +1.2% (+0.2 to +2.2), w12 +1.3% (+0.3 to +2.4): worse without the contracts, clear of zero at both cuts
  no games  full -0.9% (-1.6 to -0.2), w12 +0.5% (-1.4 to +2.1): mixed
The type alone (C) loses about the same in games (+1.1%, +1.0%). So the contract inputs stay: unlike the trade check's
five-season title odds, MaxPF's next-season games are forecast a little better with them, for players with a contract on
file, not only through the gap in the data. The two tools differ on purpose.

usage: python3 -I fit/next_contract_test.py <rows_dir> [cuts]        (rows_<cut>.parquet from next_fair.py build)
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, os.pardir))
import next_fair as N
from history import POS, MIN_G

CONTRACT = ['c_apy', 'c_left', 'c_rookie', 'c_gtd']
VERSIONS = {'A': N.FEATS, 'B': [f for f in N.FEATS if f not in CONTRACT],
            'C': [f for f in N.FEATS if f not in ('c_apy', 'c_left', 'c_gtd')]}


def run(rows_dir, cut):
    import lightgbm as lgb
    R = N.prep(pd.read_parquet(os.path.join(rows_dir, f'rows_{cut}.parquet')))
    R['zero'] = (R.gy == 0).astype(float)
    for v in VERSIONS:
        for m in ('lvl', 'share', 'p0'):
            R[f'{m}_{v}'] = np.nan
    folds = [(S, g) for S in range(N.FIRST_T, N.LAST_T + 1) for g in range(N.NF)]
    for k, (S, g) in enumerate(folds):
        tr = (R.season != S) & (R.grp != g)
        te = (R.season == S) & (R.grp == g)
        if not te.any():
            continue
        lvl = pd.Series(np.nan, index=R.index)
        for pos in POS:
            th = N.lev_fit(R[tr & (R.position == pos) & R.design], pos)
            sel = (tr | te) & (R.position == pos)
            lvl[sel] = N.lev_pred(R[sel], th, pos)
        X = R.assign(lvl=lvl)
        ok = tr & X.y.notna() & (X.gy >= MIN_G)
        okg = tr & X.roster
        for v, F in VERSIONS.items():
            ml = lgb.LGBMRegressor(verbose=-1, n_jobs=4, random_state=7, **N.SET).fit(X.loc[ok, F], X.loc[ok, 'y'] / X.loc[ok, 'M'])
            R.loc[te, f'lvl_{v}'] = np.maximum(0, ml.predict(X.loc[te, F])) * X.loc[te, 'M']
            mg = lgb.LGBMRegressor(verbose=-1, n_jobs=4, random_state=7, **N.SET).fit(X.loc[okg, F], X.loc[okg, 'gy'] / X.loc[okg, 'tg_y'])
            R.loc[te, f'share_{v}'] = np.clip(mg.predict(X.loc[te, F]), 0, 1)
            mz = lgb.LGBMClassifier(verbose=-1, n_jobs=4, random_state=7, **{**N.SET, 'objective': 'binary'}).fit(X.loc[okg, F], X.loc[okg, 'zero'])
            R.loc[te, f'p0_{v}'] = mz.predict_proba(X.loc[te, F])[:, 1]
        if k % 22 == 0:
            print(f'  {cut}: fold {k + 1}/{len(folds)}', flush=True)
    R['on_file'] = R.c_apy.notna()
    R.to_parquet(os.path.join(rows_dir, f'contract_test_{cut}.parquet'))
    return R


def report(R, cut, boot=2000, seed=1):
    rng = np.random.default_rng(seed)
    seasons = np.sort(R.season.unique())
    Z = R[R.roster]
    errs = {}
    for v in VERSIONS:
        lv = Z.y.notna() & (Z.gy >= MIN_G)
        e_l = np.where(lv, (Z[f'lvl_{v}'] - Z.y) ** 2, np.nan)
        e_g = (Z[f'share_{v}'] * Z.tg_y - Z.gy) ** 2
        p = Z[f'p0_{v}'].clip(1e-6, 1 - 1e-6)
        e_z = -(Z.zero * np.log(p) + (1 - Z.zero) * np.log(1 - p))
        errs[v] = pd.DataFrame({'season': Z.season.values, 'on_file': Z.on_file.values, 'level': e_l, 'games': e_g.values, 'no games': e_z.values})
    lines = [f'{cut}: held out, rows a 12-team league rosters ({len(Z)}; {int(Z.on_file.sum())} with a contract on file)']
    for grp, sel in (('all', None), ('contract on file', True), ('none on file', False)):
        for m in ('level', 'games', 'no games'):
            base = errs['A']
            keep = base[m].notna() & ((base.on_file == sel) if sel is not None else True)
            sums = {v: errs[v][keep].groupby('season')[m].agg(['sum', 'count']).reindex(seasons, fill_value=0) for v in VERSIONS}
            def rel(v, idx):
                return sums[v]['sum'].values[idx].sum() / sums['A']['sum'].values[idx].sum() - 1
            idx_all = np.arange(len(seasons))
            draws = [rng.integers(0, len(seasons), len(seasons)) for _ in range(boot)]
            out = []
            for v in ('B', 'C'):
                r = rel(v, idx_all)
                bs = np.array([rel(v, d) for d in draws])
                lo, hi = np.percentile(bs, [2.5, 97.5])
                out.append(f'{v} {100 * r:+.1f}% ({100 * lo:+.1f} to {100 * hi:+.1f})')
            n = int(sums['A']['count'].sum())
            lines.append(f'  {grp:17s} {m:8s} n={n:5d}  against A (negative: better without): ' + '; '.join(out))
    return '\n'.join(lines)


if __name__ == '__main__':
    rows_dir = sys.argv[1]
    cuts = (sys.argv[2] if len(sys.argv) > 2 else 'full,w12').split(',')
    for cut in cuts:
        p = os.path.join(rows_dir, f'contract_test_{cut}.parquet')
        R = pd.read_parquet(p) if os.path.exists(p) and '--rerun' not in sys.argv else run(rows_dir, cut)
        print(report(R, cut), flush=True)
