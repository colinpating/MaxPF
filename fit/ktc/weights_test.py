"""MaxPF's season weights in the trade check (Dec 1, 2026). Colin: "I think we should use the maxpf weights everywhere for
consistency if it doesn't make things worse."

dynasty_title.py with --weights=maxpf weights a player's base season and the two before 1 : d : d^2 by games (MaxPF's
next-season decay by position, for the week the base seasons are cut at) instead of 3:2:1, in the Marcel-style level,
the level the boosted model sees and the QBs' recent seasons held flat; the pull toward the typical level stays four
games of the latest season. Both versions' held-out checks (base seasons 2014-2020, players in ten groups) go through the
page's whole calibration chain, refitted a base season at a time as fair_test.py does, and are scored as it scores:
trade accuracy, squared error and rank correlation on the discounted five-season title odds, with paired differences
over resampled players.

usage: python3 weights_test.py      (after dynasty_title.py sf|1qb with and without --weights=maxpf)
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recal

H5 = range(1, 6)
DISC = np.array([1.08 ** -(h - 1) for h in H5])
W = '/tmp/nfl/ktc'


def chain_apply(tr, te, sa):
    """fair_test.chain_apply: recal, the season-by-age correction and the top pull-in fitted on tr, applied to te."""
    cal, cell = recal.factors(tr.assign(pred3=tr.p1 + tr.p2 + tr.p3, act3=tr.a1 + tr.a2 + tr.a3))
    f = recal.row_factor(cal, cell, te)
    R = np.column_stack([te[f'p{h}'].values for h in H5]) * f[:, None] * recal.season_age_matrix(sa, te.age, te.pos)
    r = R.sum(axis=1)
    tp = sa['top']
    pulled = tp['below'] * np.minimum(r, tp['knee']) + tp['above'] * np.maximum(0, r - tp['knee'])
    k = np.where(r > 0, pulled / np.where(r > 0, r, 1), tp['below'])
    return R * k[:, None]


def evaluate(C):
    parts = []
    for t in sorted(C.t.unique()):
        tr, te = C[C.t != t], C[C.t == t]
        rr = chain_apply(tr, te, recal.fit_chain(tr))
        parts.append(te.assign(**{f'r{h}': rr[:, h - 1] for h in H5}))
    O = pd.concat(parts)
    O['r5d'] = O[[f'r{h}' for h in H5]].values @ DISC
    O['a5d'] = O[[f'a{h}' for h in H5]].values @ DISC
    return O


def season_stats(r, a):
    dr = np.sign(r[:, None] - r[None, :])
    da = a[:, None] - a[None, :]
    w = np.abs(da)
    ok = (dr * np.sign(da) > 0) + 0.5 * (dr == 0)
    return (w * ok).sum() / 2, w.sum() / 2


def measures(O, idx=None):
    O = O if idx is None else O.iloc[idx]
    num = den = 0.0
    sp = []
    for _, g in O.groupby('t'):
        r, a = g.r5d.values, g.a5d.values
        n_, d_ = season_stats(r, a)
        num += n_; den += d_
        sp.append(spearmanr(r, a)[0])
    return dict(acc=num / den, mse=float(np.mean((O.r5d - O.a5d) ** 2)), rank=float(np.mean(sp)))


def boot(O1, O0, n=600, seed=11):
    rng = np.random.default_rng(seed)
    pid = O1.player_id.values
    rows = {p: np.where(pid == p)[0] for p in np.unique(pid)}
    ids = list(rows)
    D = []
    for _ in range(n):
        idx = np.concatenate([rows[p] for p in rng.choice(ids, len(ids))])
        m1, m0 = measures(O1, idx), measures(O0, idx)
        D.append([m1['acc'] - m0['acc'], m1['mse'] / m0['mse'] - 1, m1['rank'] - m0['rank']])
    return np.array(D)


if __name__ == '__main__':
    for lg, suf in (('sf', ''), ('1qb', '_1qb')):
        A = pd.read_csv(f'{W}/dynasty_title_check{suf}.csv')
        B = pd.read_csv(f'{W}/dynasty_title_check{suf}_wmaxpf.csv')
        key = ['player_id', 't']
        assert len(A) == len(B) and A.set_index(key).index.equals(B.set_index(key).index), 'the two checks test different rows'
        O0, O1 = evaluate(A), evaluate(B)
        m0, m1 = measures(O0), measures(O1)
        D = boot(O1.reset_index(drop=True), O0.reset_index(drop=True))
        lo, hi = np.percentile(D, [5, 95], axis=0)
        print(f'{lg}: {len(A)} player-seasons held out')
        for name, m in (('3:2:1 (the page)', m0), ("MaxPF's weights", m1)):
            print(f'  {name:18s} trade acc {m["acc"]:.4f}  sq err {m["mse"]:.2f}  rank {m["rank"]:.3f}')
        print(f'  MaxPF minus 3:2:1: trade acc {D[:, 0].mean() * 100:+.2f}pp [{lo[0] * 100:+.2f}, {hi[0] * 100:+.2f}], better in '
              f'{(D[:, 0] > 0).mean():.0%}; sq err {D[:, 1].mean() * 100:+.1f}% [{lo[1] * 100:+.1f}, {hi[1] * 100:+.1f}]; rank '
              f'{D[:, 2].mean():+.3f} [{lo[2]:+.3f}, {hi[2]:+.3f}]')
        for p in ('QB', 'RB', 'WR', 'TE'):
            a, b = measures(O0[O0.pos == p]), measures(O1[O1.pos == p])
            print(f'    {p}: trade acc {a["acc"]:.4f} -> {b["acc"]:.4f}, sq err {a["mse"]:.2f} -> {b["mse"]:.2f}, rank {a["rank"]:.3f} -> {b["rank"]:.3f}')
