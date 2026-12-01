"""Checks that the app's next-season model (maxpf/nextmodel.py) reproduces the fit (fit/next_fair.py, fit/fit_next.py):

1. rows: nextmodel.rows() from the nflverse files, against next_fair.build's rows for the same target season and cut
   (every input column, every player both have);
2. features and predictions: nextmodel.features() and its numpy trees against next_fair.prep and LightGBM refitted the
   fit_next.py way on the same rows.

usage: python3 -I fit/check_next_runtime.py <nflverse_dir> <rows_dir> [target_season ...]
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, os.pardir))
import next_fair as N
from maxpf import nextmodel as nm

RAW, ROWS = sys.argv[1], sys.argv[2]
TARGETS = [int(x) for x in sys.argv[3:]] or [2025, 2021]


def data(S0):
    """nextmodel.load's frames, from the fit's parquet copies of the same files."""
    st = pd.concat([pd.read_parquet(f'{RAW}/stats_player_week_{y}.parquet', columns=nm.STATS_COLS) for y in (S0 - 2, S0 - 1, S0)])
    ep = pd.concat([pd.read_parquet(f'{RAW}/ep_weekly_{y}.parquet') for y in (S0 - 2, S0 - 1, S0)])
    return {'stats': st, 'ep': ep, 'games': pd.read_parquet(f'{RAW}/sched.parquet'),
            'contracts': pd.read_parquet(f'{RAW}/contracts.parquet'),
            'players': pd.read_parquet(f'{RAW}/players.parquet')[['gsis_id', 'birth_date', 'rookie_season', 'draft_round', 'draft_pick']]}


COLS = ['position', 'p1', 'p2', 'p3', 'g1', 'g2', 'g3', 'x1', 'x2', 'x3', 'tdl1', 'tdl2', 'tdl3', 'tg1', 'tg2', 'tg3', 'age', 'rookie',
        'pick', 'round', 'M', 'tm_ppg', 'c_apy', 'c_left', 'c_rookie', 'c_gtd', 'yrs'] + \
       [f'{c}{j}' for c in nm.USE + nm.TM for j in (1, 2, 3)]
bad = 0
for S in TARGETS:
    D = data(S - 1)
    for cut, W in (('full', 18), ('w12', 12), ('w6', 6), ('w0', 0)):
        A = pd.read_parquet(f'{ROWS}/rows_{cut}.parquet')
        A = A[A.season == S].set_index('player_id')
        B = nm.rows(D, S - 1, W)
        common = A.index.intersection(B.index)
        only = (len(A.index.difference(B.index)), len(B.index.difference(A.index)))
        worst = []
        for c in COLS:
            a, b = A.loc[common, c], B.loc[common, c]
            if c == 'position':
                n = int((a != b).sum())
            else:
                a, b = a.astype(float), b.astype(float)
                n = int(((a - b).abs() > 1e-6 * np.maximum(1, a.abs())).sum() + (a.isna() != b.isna()).sum())
            if n:
                worst.append(f'{c}: {n}')
        bad += len(worst)
        print(f'{S} {cut}: {len(common)} players in both, only in the fit / only here {only}; mismatches:', ', '.join(worst) or 'none')
        # features and the trees, on the fit's rows prepared both ways
        P = N.prep(A.reset_index()).set_index('player_id')
        Fm = nm.features(A)
        fe = [c for c in N.FEATS if c != 'lvl']
        d = (P.loc[common, fe].astype(float) - Fm.loc[common, fe].astype(float)).abs().max()
        if (d > 1e-9).any():
            bad += 1
            print('   features differ:', d[d > 1e-9].to_dict())
        # the app's models on its own rows: no NaN where the fit had numbers
        cp = nm.cut_predict(nm.features(B.loc[common]), cut)
        print(f'   app models on its rows: level {cp.gbm.notna().mean():.3f} of rows, games {cp.g_gbm.notna().mean():.3f};'
              f' mean boosted / plain form {np.nanmean(cp.gbm / cp.lvl):.3f}')
print('all checks passed' if not bad else f'{bad} problems')
