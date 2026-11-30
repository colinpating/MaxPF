"""How much of a player's projection should come from the age curves, by how much is known about him? (Nov 30, 2026)

Colin: "use age curve or blend in age curve when we have more data on who a player is and your model better when we
have less". Holds out base seasons 2016-2020 the way horizon_check.py does (comparables from the other seasons, curves
fitted without the base season's transitions and, with --strict, without the projected players' own later ones; recal and the season-by-age correction fitted on the other base seasons),
and ranks each base season's players by five-season title odds against what the replays measured.

Prints, for each weight on the curves (0 = comparables only), the rank for everyone and for players with at least
a number of weighted games behind their level (3:2:1 over three seasons as of week 12; 81 is near-perfect attendance).

Found (--strict): for 81+, Super Dynasty 0.627 / 0.628 / 0.648 / 0.645 / 0.645 at weights 0 to 1, Die Nasty 0.427 /
0.456 / 0.477 / 0.494 / 0.529, everyone within 0.003 of 0.567 and 0.504; at 60+ and 70+ everyone lost (0.562, 0.565 at
half in Super Dynasty). Half-weight gain above zero in 80% (Die Nasty 94%) of resamples; with Travis Kelce and Tom Brady
left out, 0.011 (0.023). dynasty_title.py used half weight from 81 on Nov 30 and dropped it the same day: the curves
lift the very best too far, and their points a game are no better than the comparables' (pergame_check.py).

usage: python3 curve_blend_check.py [sf|1qb] [--strict]
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dynasty_title as T                      # reads the league from the command line
import horizon_check as HC

WEIGHTS = (0.0, 0.25, 0.5, 0.75, 1.0)
STRICT = '--strict' in sys.argv
FROMS = (60, 70, 81)


def rows():
    comps_all = {p: T.B[(T.B.pos == p) & (T.B.t <= 2024) & (T.B.t >= 2013)] for p in T.LV}
    m = pd.read_csv(os.path.join(HERE, f'replay_title_odds_{T.LG}.csv')).set_index(['pid', 'season']).d_title * 100
    out = []
    for t in range(2016, 2021):
        for p in T.LV:
            c = comps_all[p][comps_all[p].t != t]
            tg = comps_all[p][(comps_all[p].t == t) & (comps_all[p].level_raw > T.LV[p] - 4) & (comps_all[p].g + comps_all[p].g_prev >= 4)]
            cm = T.fit_curve(p, t, drop=set(tg.player_id) if STRICT else ())
            for _, x in tg.iterrows():
                cx = c[c.player_id != x.player_id]
                pc = [T.predict(cx, h, x) for h in range(1, 6)]
                pv = T.curve_projection(cm, x, 5)
                fl = T.flat(x) if p == 'QB' else None
                out.append(dict(player_id=x.player_id, pos=p, t=t, age=x.age, pick=x.pick, exp=x.exp, n=x.n,
                                **{f'c{h}': pc[h - 1] for h in range(1, 6)}, **{f'v{h}': pv[h - 1] for h in range(1, 6)},
                                fl=fl, **{f'a{h}': m.get((x.player_id, t + h), 0.0) for h in range(1, 6)}))
    return pd.DataFrame(out)


def score(R, w, frm):
    """Held-out five-season rank (mean over base seasons) for everyone and for the n >= frm group."""
    H = R.copy()
    on = (H.n >= frm).values
    for h in range(1, 6):
        p = np.where(on, (1 - w) * H[f'c{h}'] + w * H[f'v{h}'], H[f'c{h}'])
        q = H.pos.eq('QB').values
        H[f'p{h}'] = np.where(q, T.QB_MIX * p + (1 - T.QB_MIX) * H.fl.fillna(0).values, p)
    parts = []
    for t in sorted(H.t.unique()):
        tr, te = H[H.t != t], H[H.t == t].copy()
        f = HC.recal_factor(tr, te)
        g = HC.season_age(tr)
        ab = pd.cut(te.age, HC.AB, labels=HC.AL)
        te['r5'] = sum(te[f'p{h}'].values * f * np.array([g[a][h - 1] for a in ab]) for h in range(1, 6))
        te['a5'] = sum(te[f'a{h}'] for h in range(1, 6))
        parts.append(te)
    O = pd.concat(parts)
    alls = np.mean([spearmanr(q.r5, q.a5)[0] for _, q in O.groupby('t')])
    grp = np.mean([spearmanr(q.r5, q.a5)[0] for _, q in O[O.n >= frm].groupby('t')])
    return alls, grp, O


def boot(O0, O1, frm, draws=4000, seed=7):
    """Paired bootstrap of the group's rank gain (O1 over O0): players resampled within each base season."""
    rng = np.random.default_rng(seed)
    g0, g1 = O0[O0.n >= frm], O1.loc[O0[O0.n >= frm].index]
    by = [(q.index.values) for _, q in g0.groupby('t')]
    d = []
    for _ in range(draws):
        a = b = 0.0
        for ix in by:
            j = rng.choice(ix, len(ix))
            a += spearmanr(g0.r5[j], g0.a5[j])[0]
            b += spearmanr(g1.r5[j], g1.a5[j])[0]
        d.append((b - a) / len(by))
    d = np.array(d)
    return float(np.mean(d > 0)), np.percentile(d, [5, 95])


if __name__ == '__main__':
    R = rows()
    print(f'{T.LG}{" strict" if STRICT else ""}: {len(R)} players, base seasons 2016-2020; five-season rank held out (everyone | the group)')
    for frm in FROMS:
        print(f'  curves for players with {frm}+ weighted games ({int((R.n >= frm).sum())} player-seasons):')
        for w in WEIGHTS:
            a, g, _ = score(R, w, frm)
            print(f'    weight {w:.2f}: everyone {a:.3f} | the group {g:.3f}')
    R.index = range(len(R))
    O0 = score(R, 0.0, 81)[2].reset_index(drop=True)
    for w in (0.5, 1.0):
        O1 = score(R, w, 81)[2].reset_index(drop=True)
        share, (lo, hi) = boot(O0, O1, 81)
        print(f'  81+, weight {w} over the comparables: gain above zero in {share:.0%} of resamples, 90% range {lo:+.3f} to {hi:+.3f}')
