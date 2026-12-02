"""Quarterbacks' recent seasons held flat, aged (Dec 1, 2026). Colin, on Dak Prescott at 33 ranking QB2: "I feel like
17ppg for dak not as good as this value suggests" ... "Ok test both".

A quarterback's projection is 70% the Marcel-style and boosted blend and 30% his recent level held flat for all five
seasons (QB_MIX): the flat part doesn't age him. From a held-out check (dynasty_title.py; its p1-p5 hold the mix, naive3
three seasons of the flat part), each version is rebuilt and scored through the page's whole chain, refitted a base
season at a time (weights_test.py's evaluate):

  now     as the page has it
  aged    the flat level aged season by season with MaxPF's quarterback age curve (maxpf/next_params.json, the whole-
          season fit), no free settings
  aged_w  aged, with the flat share re-chosen (0.1-0.5), on the other base seasons
  fade    the flat share fading with age, from 30% at A0 to nothing at A1, both chosen on the other base seasons
  none    no flat part (100% the blend)
  decay   the flat part shrinking by a factor each season ahead (1 to 0.7), for quarterbacks from age A0 on (any age,
          30, 32 or 34), both chosen on the other base seasons
  trim    every season of a quarterback from age A0 on (30, 32 or 34) times m (1 to 0.8), both chosen on the other base
          seasons: older quarterbacks came in under their projections (Super Dynasty: 32+ projected 6.37, measured 5.64)

usage: python3 qbflat_test.py [check_suffix]      e.g. '' (the page's) or '_s10' (ten seeds)
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import weights_test as WT

H5 = range(1, 6)
QB_MIX = 0.7
SUFX = sys.argv[1] if len(sys.argv) > 1 else ''
P = json.load(open(os.path.join(HERE, os.pardir, os.pardir, 'maxpf', 'next_params.json')))
QA = P['by_cut']['full']['level']['QB']['plain']['age_coef']
QK = P['age_knots']['QB']


def age_f(a):
    a = np.atleast_1d(np.asarray(a, float))
    b = np.column_stack([a - P['age_center']] + [np.maximum(a - k, 0) for k in QK])
    return np.exp(b @ np.asarray(QA))


def parts(C, lg):
    """Per QB row: the blend (before the flat part) by season, and the flat part's ingredients."""
    K = 0.0712 if lg == 'sf' else 0.0862
    LV = 14.79725 if lg == 'sf' else 18.01575
    q = (C.pos == 'QB').values
    fl = C.naive3.values / 3
    blend = np.column_stack([(C[f'p{h}'].values - (1 - QB_MIX) * fl) / QB_MIX for h in H5])
    gn = np.where(C.level.values > LV, fl / (K * np.maximum(C.level.values - LV, 1e-9)), 0.0)
    return q, fl, blend, gn, K, LV


def version(C, lg, kind, w=0.3, a0=30, a1=36, r=1.0, m=1.0):
    q, fl, blend, gn, K, LV = parts(C, lg)
    D = C.copy()
    age = C.age.values
    for h in H5:
        if kind in ('aged', 'aged_w'):
            f_h = K * np.maximum(0, C.level.values * age_f(age + h) / age_f(age) - LV) * gn
        elif kind == 'decay':
            f_h = fl * np.where(age >= a0, r ** (h - 1), 1.0)
        else:
            f_h = fl
        share = (np.full(len(C), w) if kind in ('now', 'aged', 'aged_w', 'decay', 'trim') else
                 w * np.clip((a1 - age) / max(a1 - a0, 1e-9), 0, 1) if kind == 'fade' else np.zeros(len(C)))
        D[f'p{h}'] = np.where(q, ((1 - share) * blend[:, h - 1] + share * f_h) * np.where((kind == 'trim') & (age >= a0), m, 1.0),
                              C[f'p{h}'].values)
    return D


def nested(C, lg, kind, grid):
    """Settings chosen on the other base seasons (squared error after the chain), scored on the one held out."""
    parts_ = []
    for t in sorted(C.t.unique()):
        inner = C[C.t != t]
        best = min(grid, key=lambda g: WT.measures(WT.evaluate(version(inner, lg, kind, **g)))['mse'])
        O = WT.evaluate(version(C, lg, kind, **best))
        parts_.append(O[O.t == t].assign(choice=str(best)))
    return pd.concat(parts_)


if __name__ == '__main__':
    print('MaxPF QB age curve, multiplier on the level a season older:',
          {a: round(float((age_f(a + 1) / age_f(a))[0]), 3) for a in (27, 30, 32, 33, 34, 35, 36, 37, 38)})
    for lg, suf in (('sf', ''), ('1qb', '_1qb')):
        C = pd.read_csv(f'{WT.W}/dynasty_title_check{suf}{SUFX}.csv')
        O = {'now': WT.evaluate(version(C, lg, 'now')), 'aged': WT.evaluate(version(C, lg, 'aged')),
             'none': WT.evaluate(version(C, lg, 'none'))}
        O['aged_w'] = nested(C, lg, 'aged_w', [dict(w=w) for w in (0.1, 0.2, 0.3, 0.4, 0.5)])
        O['fade'] = nested(C, lg, 'fade', [dict(a0=a0, a1=a0 + s) for a0 in (28, 30, 32, 34) for s in (2, 4, 6)] + [dict(a0=60, a1=61)])
        O['trim'] = nested(C, lg, 'trim', [dict(m=m, a0=a0) for m in (0.95, 0.9, 0.85, 0.8) for a0 in (30, 32, 34)] + [dict(m=1.0, a0=0)])
        O['decay'] = nested(C, lg, 'decay', [dict(r=r, a0=a0) for r in (0.95, 0.9, 0.85, 0.8, 0.7) for a0 in (0, 30, 32, 34)] + [dict(r=1.0, a0=0)])
        base = O['now'].reset_index(drop=True)
        print(f'\n{lg}{SUFX}: {len(C)} player-seasons, {int((C.pos == "QB").sum())} quarterbacks')
        for k, D in O.items():
            D = D.set_index(['player_id', 't']).loc[base.set_index(['player_id', 't']).index].reset_index()
            m, mq = WT.measures(D), WT.measures(D[D.pos == 'QB'])
            old = D[(D.pos == 'QB') & (D.age >= 32)]
            line = (f'  {k:6s} trade acc {m["acc"]:.4f}  sq err {m["mse"]:.2f}  rank {m["rank"]:.3f} | QBs: acc {mq["acc"]:.4f} sq err {mq["mse"]:.2f}'
                    f' | QBs 32+: projected {old.r5d.mean():.2f} vs measured {old.a5d.mean():.2f} (n {len(old)})')
            if k != 'now':
                B = WT.boot(D, base)
                lo, hi = np.percentile(B, [5, 95], axis=0)
                line += f'\n         vs now: acc {B[:, 0].mean() * 100:+.2f}pp [{lo[0] * 100:+.2f}, {hi[0] * 100:+.2f}], sq err {B[:, 1].mean() * 100:+.1f}% [{lo[1] * 100:+.1f}, {hi[1] * 100:+.1f}]'
            if 'choice' in D:
                line += f'  chosen: {D.drop_duplicates("t").set_index("t").choice.to_dict()}'
            print(line, flush=True)
