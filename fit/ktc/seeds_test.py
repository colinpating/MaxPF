"""The boosted model averaged over ten seeds (Dec 1, 2026; Colin: "Ok test both"): dynasty_title.py --seeds=10's held-out
check against the page's (one fit, seed 7), through the page's whole chain refitted a base season at a time, scored as
weights_test.py scores (trade accuracy, squared error, rank; paired over resampled players).

usage: python3 seeds_test.py [sf|1qb ...]
"""
import sys
import numpy as np
import pandas as pd
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weights_test as WT

for lg in (sys.argv[1:] or ['sf', '1qb']):
    suf = '' if lg == 'sf' else '_1qb'
    A = pd.read_csv(f'{WT.W}/dynasty_title_check{suf}.csv')
    B = pd.read_csv(f'{WT.W}/dynasty_title_check{suf}_s10.csv')
    key = ['player_id', 't']
    assert A.set_index(key).index.equals(B.set_index(key).index)
    O0, O1 = WT.evaluate(A), WT.evaluate(B)
    m0, m1 = WT.measures(O0), WT.measures(O1)
    D = WT.boot(O1.reset_index(drop=True), O0.reset_index(drop=True))
    lo, hi = np.percentile(D, [5, 95], axis=0)
    print(f'{lg}: {len(A)} player-seasons held out')
    for name, m in (('one fit (the page)', m0), ('ten seeds averaged', m1)):
        print(f'  {name:20s} trade acc {m["acc"]:.4f}  sq err {m["mse"]:.2f}  rank {m["rank"]:.3f}')
    print(f'  ten minus one: trade acc {D[:, 0].mean() * 100:+.2f}pp [{lo[0] * 100:+.2f}, {hi[0] * 100:+.2f}], better in {(D[:, 0] > 0).mean():.0%}; '
          f'sq err {D[:, 1].mean() * 100:+.1f}% [{lo[1] * 100:+.1f}, {hi[1] * 100:+.1f}]; rank {D[:, 2].mean():+.3f} [{lo[2]:+.3f}, {hi[2]:+.3f}]')
    for p in ('QB', 'RB', 'WR', 'TE'):
        a, b = WT.measures(O0[O0.pos == p]), WT.measures(O1[O1.pos == p])
        print(f'    {p}: trade acc {a["acc"]:.4f} -> {b["acc"]:.4f}, sq err {a["mse"]:.2f} -> {b["mse"]:.2f}')
    # the cheaper way to run it weekly: the chain fitted on the one-fit check, applied to ten-seed projections
    parts = []
    for t in sorted(A.t.unique()):
        tr, te = A[A.t != t], B[B.t == t]
        rr = WT.chain_apply(tr, te, WT.recal.fit_chain(tr))
        parts.append(te.assign(**{f'r{h}': rr[:, h - 1] for h in WT.H5}))
    O2 = pd.concat(parts)
    O2['r5d'] = O2[[f'r{h}' for h in WT.H5]].values @ WT.DISC
    O2['a5d'] = O2[[f'a{h}' for h in WT.H5]].values @ WT.DISC
    O2 = O2.set_index(key).loc[O0.set_index(key).index].reset_index()
    m2 = WT.measures(O2)
    D2 = WT.boot(O2.reset_index(drop=True), O0.reset_index(drop=True))
    lo2, hi2 = np.percentile(D2, [5, 95], axis=0)
    print(f'  ten seeds, chain from the one-fit check: trade acc {m2["acc"]:.4f}  sq err {m2["mse"]:.2f}  rank {m2["rank"]:.3f}; vs one fit '
          f'{D2[:, 0].mean() * 100:+.2f}pp [{lo2[0] * 100:+.2f}, {hi2[0] * 100:+.2f}], sq err {D2[:, 1].mean() * 100:+.1f}% [{lo2[1] * 100:+.1f}, {hi2[1] * 100:+.1f}]')
    yng = lambda O: O[O.exp <= 1]
    print(f'    rookies and second-years: sq err {WT.measures(yng(O0))["mse"]:.2f} -> {WT.measures(yng(O1))["mse"]:.2f}')
