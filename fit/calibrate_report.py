"""Tables from fit/calibrate_levels.py: each position's measured replacement level by objective, with ranges, next to
the levels the NFL prospect model uses; and checks on the shortcut (does points above L, slope 1, fit what players add?).

usage: python3 -I fit/calibrate_report.py <out_prefix> [<model levels as QB,RB,WR,TE>]
"""
import json
import sys

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

PRE = sys.argv[1]
MODEL = [float(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else None
R = json.load(open(PRE + '.json'))
T = pd.read_csv(PRE + '_players.csv')
POS = ['QB', 'RB', 'WR', 'TE']

print(f"{R['league'].get('about', R['league']['name'])}; {R['runs']['player_seasons']} player-seasons, "
      f"{R['runs']['drafts']} drafts x {R['runs']['schedules']} schedules a season; rosters per team "
      + ', '.join(f'{p} {v:.1f}' for p, v in R['rosters_per_team'].items()))
rows = []
if MODEL:
    rows.append(['prospect model now'] + [f'{v:.2f}' for v in MODEL])
for k, lab in [('started', 'started lineups'), ('maxpf', 'MaxPF (best lineup)'), ('title', 'titles (with curve)'),
               ('title_linear', 'titles (straight line)')]:
    rows.append([lab] + [f"{R[k][p]['est']:.2f} ({R[k][p]['lo']:.1f}-{R[k][p]['hi']:.1f})" for p in POS])
print(pd.DataFrame(rows, columns=['level, points a game'] + POS).to_string(index=False))
print(f"title curve: title odds = {R['title']['k_per_100']['est']:.4f} x (value / 100) ^ {R['title']['g']['est']:.2f} "
      f"(g {R['title']['g']['lo']:.2f}-{R['title']['g']['hi']:.2f})")


def value(x, L, reg=False):
    pts, g = (x.pts_reg, x.g_reg) if reg else (x.pts, x.g)
    return np.maximum(0.0, pts.values - L * g.values)


print('\ncheck: points added against points above the started level (slope 1 assumed); free slope fit; share of added '
      'points the shortcut gets right (R2):')
for p in POS:
    x = T[T.pos == p]
    L1 = R['started'][p]['est']
    v1 = value(x, L1)
    r = least_squares(lambda th: x.d_started.values - th[0] * value(x, th[1]), [1.0, L1], bounds=([0.1, 0], [3, 40]))
    a, L2 = r.x
    r2 = 1 - ((x.d_started - v1) ** 2).sum() / ((x.d_started - x.d_started.mean()) ** 2).sum()
    big = x[v1 > 50]
    print(f'  {p}: slope-1 level {L1:.2f}, R2 {r2:.2f}; free slope {a:.2f} at level {L2:.2f}; '
          f'{len(big)} seasons worth 50+: added {big.d_started.sum() / max(1e-9, value(big, L1).sum()):.2f} per point')
if MODEL:
    print('\nadded started points per point of value at the model\'s levels (1.00 = right):')
    for p, L in zip(POS, MODEL):
        x = T[T.pos == p]
        print(f'  {p} at {L:.2f}: {x.d_started.sum() / value(x, L).sum():.2f}; MaxPF {x.d_maxpf.sum() / value(x, L, True).sum():.2f}; '
              f'title odds per 100 {100 * x.d_title.sum() / value(x, L).sum():.3f}')

# how much better the curve fits title odds than a straight line (same data, sum of squared misses)
sse = {}
for k in ('title', 'title_linear'):
    th = R[k]
    pred = np.concatenate([th['k_per_100']['est'] * (value(T[T.pos == p], th[p]['est']) / 100) ** th['g']['est'] for p in POS])
    obs = np.concatenate([T[T.pos == p].d_title.values for p in POS])
    sse[k] = ((obs - pred) ** 2).sum()
base = np.concatenate([T[T.pos == p].d_title.values for p in POS])
tot = ((base - base.mean()) ** 2).sum()
print(f"\ntitle odds explained: straight line {1 - sse['title_linear'] / tot:.3f}, with the curve {1 - sse['title'] / tot:.3f}")
