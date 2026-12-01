"""The fair tests (next_fair.py, next_fair_stage2.py) at every point of the base season the app runs at: what the new
next-season projection gains over the current one (today's params, fitted on whole base seasons, applied to the season so
far) and over the current form refitted for that point.

usage: python3 -I fit/next_fair_cuts.py <rows_dir>       (after next_fair.py run and next_fair_stage2.py for each cut)
"""
import sys
import numpy as np
import pandas as pd

OUT = sys.argv[1]
CUTS = ['w0', 'w3', 'w6', 'w9', 'w12', 'w15', 'full']


def r2(y, p):
    return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()


def comp(D, col, base, target, n=400, seed=1):
    """Squared error of col against base, in %, with a 90% range over resampled players and the seasons it's better in."""
    e0, e1 = (D[target] - D[base]) ** 2, (D[target] - D[col]) ** 2
    g = pd.DataFrame({'p': D.player_id, 'd': e1 - e0}).groupby('p').d.sum()
    ids = D.player_id.unique(); rng = np.random.default_rng(seed)
    v = [g.reindex(rng.choice(ids, len(ids))).sum() / e0.sum() * 100 for _ in range(n)]
    s = pd.DataFrame({'s': D.season, 'd': e1 - e0}).groupby('s').d.sum()
    return f'{100 * (e1.sum() - e0.sum()) / e0.sum():+.1f}% ({np.percentile(v, 5):+.1f} to {np.percentile(v, 95):+.1f}), {int((s < 0).sum())}/{len(s)}'


print('cut | points a game: new vs the app now | vs the form refitted for the cut | R2 app now, refitted, new | '
      'games: new vs now | season points: new vs now (R2)')
for c in CUTS:
    P = pd.read_parquet(f'{OUT}/stage2_{c}.parquet')
    if c == 'full':
        P['inc_full'] = P.inc                    # at the end of the season today's params are the refitted form
    A = P[P.roster & (P.gy >= 4)]
    C = P[P.roster].assign(now=lambda d: d.inc_full * d.g_inc, new=lambda d: d.mix_td * d.g_mix)
    print(f'{c:5s} | {comp(A, "mix_td", "inc_full", "y")} | {comp(A, "mix_td", "inc", "y")} | '
          f'{r2(A.y, A.inc_full):.3f} {r2(A.y, A.inc):.3f} {r2(A.y, A.mix_td):.3f} | {comp(C, "g_mix", "g_inc", "gy")} | '
          f'{comp(C, "new", "now", "pts_y")} ({r2(C.pts_y, C.now):.3f} to {r2(C.pts_y, C.new):.3f})')
