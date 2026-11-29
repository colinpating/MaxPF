"""Summarize fit/title_value.py: title odds, started points and MaxPF added per point of the prospect model's value, by
position, with 95% ranges from resampling whole draft classes; which QB replacement level would make QBs match; and
what the 2027 superflex board looks like with QB values scaled to match.

usage: python3 -I fit/title_value_report.py <title_value.csv> [prospect_model_board.csv] [first_class] [last_class]
"""
import sys

import numpy as np
import pandas as pd

T = pd.read_csv(sys.argv[1])
BOARD = sys.argv[2] if len(sys.argv) > 2 else None
C0 = int(sys.argv[3]) if len(sys.argv) > 3 else 2015
C1 = int(sys.argv[4]) if len(sys.argv) > 4 else 2023
T = T[T.draft_class.between(C0, C1)].copy()
T['grp'] = np.where(T.pos == 'QB', 'QB', 'other')
classes = np.array(sorted(T.draft_class.unique()))
rng = np.random.default_rng(7)
B = 2000


def rates(t, qb_value=None):
    v = t.model_value if qb_value is None else np.where(t.pos == 'QB', qb_value.loc[t.index], t.model_value)
    t = t.assign(v=v)
    g = t.groupby('grp')[['v', 'd_title', 'd_started', 'd_maxpf']].sum()
    r = pd.DataFrame({'title_per_100': 100 * g.d_title / g.v, 'started_per_pt': g.d_started / g.v,
                      'maxpf_per_pt': g.d_maxpf / g.v, 'title_per_100_started': 100 * g.d_title / g.d_started})
    return r


def boot(fn):
    by = {c: T[T.draft_class == c] for c in classes}
    out = []
    for _ in range(B):
        pick = rng.choice(classes, len(classes))
        out.append(fn(pd.concat([by[c] for c in pick])))
    return np.array(out)


base = rates(T)
print(f'classes {C0}-{C1}, {len(T)} player-seasons ({T.pos.value_counts().to_dict()})')
g = T.groupby('pos')[['model_value', 'd_title', 'd_started', 'd_maxpf']].sum()
g['title_per_100'] = 100 * g.d_title / g.model_value
g['started_per_pt'] = g.d_started / g.model_value
g['maxpf_per_pt'] = g.d_maxpf / g.model_value
print(g.round(3).to_string())
print('\nQB against RBs, WRs and TEs together:')
print(base.round(4).to_string())
for col in ('title_per_100', 'started_per_pt', 'maxpf_per_pt', 'title_per_100_started'):
    b = boot(lambda t: (lambda r: r.loc['QB', col] / r.loc['other', col])(rates(t)))
    print(f'  QB / other, {col}: {base.loc["QB", col] / base.loc["other", col]:.2f} (95% {np.percentile(b, 2.5):.2f} to {np.percentile(b, 97.5):.2f})')

# convexity: title odds per value point by the size of the season
print('\ntitle odds per 100 value points by season value:')
T['band'] = pd.cut(T.model_value, [-1, 0.001, 50, 100, 1000], labels=['0', '0-50', '50-100', '100+'])
cv = T.groupby(['grp', 'band'], observed=True).agg(n=('d_title', 'size'), value=('model_value', 'sum'), title=('d_title', 'sum'))
cv['per_100'] = 100 * cv.title / cv.value.replace(0, np.nan)
print(cv.round(3).to_string())

# QB replacement level that would make QBs match the others
q = T.pos == 'QB'
print('\nQB value at other replacement levels (points a game; the model uses 10.19):')
for L in (10.19, 11, 12, 13, 14, 15, 16):
    alt = pd.Series(np.where(q, np.maximum(0, (T.ppg.fillna(0) - L) * T.played.fillna(0)), T.model_value), index=T.index)
    r = rates(T, alt)
    print(f'  {L:5.2f}: QB value {alt[q].sum():7.0f}; QB/other title {r.loc["QB", "title_per_100"] / r.loc["other", "title_per_100"]:.2f}, '
          f'started {r.loc["QB", "started_per_pt"] / r.loc["other", "started_per_pt"]:.2f}')

if BOARD:
    k = base.loc['QB', 'title_per_100'] / base.loc['other', 'title_per_100']
    kb = base.loc['QB', 'started_per_pt'] / base.loc['other', 'started_per_pt']
    b = pd.read_csv(BOARD)
    v = np.where(b.pos == 'QB', b.value_sf, np.where(b.pos == 'TE', b.value_tep, b.value))
    b = b.assign(now=v, title_scaled=np.where(b.pos == 'QB', v * k, v), started_scaled=np.where(b.pos == 'QB', v * kb, v))
    print(f'\n2027 superflex TEP board, QB values x {k:.2f} (title odds) and x {kb:.2f} (started points):')
    for c in ('now', 'title_scaled', 'started_scaled'):
        top = b.sort_values(c, ascending=False).head(12)
        print(f'  {c:15s}', ' | '.join(f'{p.split()[-1]} {x:.0f}' for p, x in zip(top.player, top[c])), f'  QBs: {(top.pos == "QB").sum()}')
