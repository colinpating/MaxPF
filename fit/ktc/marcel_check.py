"""Marcel-style and regression projections against the comparables (Nov 30, 2026; Colin: "So is Marcel style projection
better than the comp style we use?").

Marcel (Tom Tango's baseline for baseball) is a weighted average of the last three seasons, regressed toward the mean,
with an age adjustment and playing time from the player's own recent seasons. In baseball it is famously hard to beat.
Here, everything fitted by position on the other base seasons only (2013-2024 less the one held out, outcomes
complete by 2025), the same pool the comparables use:
  A  comparables (dynasty_title.predict, the page)
  M  Marcel-style: points a game = his level (3:2:1 by games, pulled toward the position's typical level by 12
     weighted games, touchdowns at usage for QB/WR/TE, as the comparables see it) plus an age adjustment fitted per
     season ahead (linear in age); games = a regression on availability, age, age squared and level (0 out of the
     league); title odds = games x the line's title odds a game above the level, points a game spread normally (the
     fit's residual spread)
  Mr Marcel with its points a game regressed further (the coefficient on his level fitted, not held at 1)
  R  regression on title odds directly: a line in level, level above the replacement level, age, age squared and
     availability per season ahead, floored at 0 (Steamer-like weights from data, one model for everyone)
  and half-and-half blends of the comparables with M and with R.
All with the page's QB mix (70% model, 30% recent seasons held flat), then recal and the season-by-age correction
refitted without the base season held out (as horizon_check.py). Base seasons 2016-2020, the players horizon_check tests.

Found (touchdowns at usage on, before the top pull-in): five seasons A 0.573, M 0.582, Mr 0.587, R 0.574, A+M 0.579,
A+R 0.578 in Super Dynasty; A 0.515, M 0.522, Mr 0.525, R 0.499, A+M 0.522, A+R 0.512 in Die Nasty. Mr better than A
in 100% and 97% of resamples, three seasons too (0.557 against 0.549; 0.495 against 0.490); gains at QB (0.618 to
0.640; 0.492 to 0.562) and TE, RBs a little worse. Marcel puts the top too high (top 6 a season produced 0.66 of
projection, A 0.82), but with the top pull-in refitted for it (nested, a base season at a time) Mr's squared error is
62.7 against 68.0 for A (Die Nasty 53.6 against 57.0) and the top 6 come in at 0.97 (0.95). On the page since Nov 30 for
QBs, WRs and TEs (dynasty_title.marcel); RBs stay on the comparables, which ranked them better in every test.

usage: python3 marcel_check.py [sf|1qb]
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm, spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dynasty_title as T                      # reads the league from the command line
import horizon_check as HC
import pergame_check as PG

H5 = range(1, 6)


def ols(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def feats_title(D, lv):
    a = D.age.values - 27
    return np.c_[np.ones(len(D)), D.level.values, np.maximum(0, D.level.values - lv), a, a ** 2, D.avail.values]


def feats_games(D, lv):
    a = D.age.values - 27
    return np.c_[np.ones(len(D)), D.avail.values, a, a ** 2, D.level.values - lv]


def title(ppg, games, sd, lv):
    z = (ppg - lv) / sd
    return np.maximum(0.0, games) * T.K * ((ppg - lv) * norm.cdf(z) + sd * norm.pdf(z))


def rows():
    BB = PG.with_outcomes(T.B)
    comps_all = {p: BB[(BB.pos == p) & (BB.t <= 2024) & (BB.t >= 2013)] for p in T.LV}
    m = pd.read_csv(os.path.join(HERE, f'replay_title_odds_{T.LG}.csv')).set_index(['pid', 'season']).d_title * 100
    out = []
    for t in range(2016, 2021):
        for p, lv in T.LV.items():
            c = comps_all[p][comps_all[p].t != t]
            tg = comps_all[p][(comps_all[p].t == t) & (comps_all[p].level_sel > lv - 4) & (comps_all[p].g + comps_all[p].g_prev >= 4)]
            P = {k: np.zeros((len(tg), 5)) for k in ('A', 'M', 'Mr', 'R')}
            for h in H5:
                ph = c[c.t <= 2025 - h]
                # R: title odds directly
                P['R'][:, h - 1] = np.maximum(0, feats_title(tg, lv) @ ols(feats_title(ph, lv), ph[f'y{h}'].values))
                # games, shared by M and Mr
                gm = np.clip(feats_games(tg, lv) @ ols(feats_games(ph, lv), ph[f'gm{h}'].values), 0, 17)
                q = ph[ph[f'pg{h}'].notna()]
                a = q.age.values - 27
                # M: level plus an age adjustment
                e = ols(np.c_[np.ones(len(q)), a], q[f'pg{h}'].values - q.level.values)
                res = q[f'pg{h}'].values - q.level.values - np.c_[np.ones(len(q)), a] @ e
                P['M'][:, h - 1] = title(tg.level.values + e[0] + e[1] * (tg.age.values - 27), gm, res.std(), lv)
                # Mr: the level's coefficient fitted too
                f = ols(np.c_[np.ones(len(q)), q.level.values, a], q[f'pg{h}'].values)
                res = q[f'pg{h}'].values - np.c_[np.ones(len(q)), q.level.values, a] @ f
                P['Mr'][:, h - 1] = title(f[0] + f[1] * tg.level.values + f[2] * (tg.age.values - 27), gm, res.std(), lv)
            for i, (_, x) in enumerate(tg.iterrows()):
                cx = c[c.player_id != x.player_id]
                P['A'][i] = [T.predict(cx, h, x) for h in H5]
            fl = np.array([T.flat(x) if p == 'QB' else 0.0 for _, x in tg.iterrows()])
            for i, (_, x) in enumerate(tg.iterrows()):
                out.append(dict(player_id=x.player_id, name=x['name'], pos=p, t=t, age=x.age, pick=x.pick, exp=x.exp, fl=fl[i],
                                **{f'{k}{h}': P[k][i, h - 1] for k in P for h in H5},
                                **{f'a{h}': m.get((x.player_id, t + h), 0.0) for h in H5}))
    return pd.DataFrame(out)


def evaluate(R, P):
    """recal and the season-by-age correction refitted without the base season held out, QBs mixed as on the page."""
    H = R.copy()
    q = H.pos.eq('QB').values
    for h in H5:
        H[f'p{h}'] = np.where(q, T.QB_MIX * P[h - 1] + (1 - T.QB_MIX) * H.fl.values, P[h - 1])
    parts = []
    for t in sorted(H.t.unique()):
        tr, te = H[H.t != t], H[H.t == t].copy()
        f = HC.recal_factor(tr, te)
        g = HC.season_age(tr)
        ab = pd.cut(te.age, HC.AB, labels=HC.AL)
        for h in H5:
            te[f'r{h}'] = te[f'p{h}'].values * f * np.array([g[a][h - 1] for a in ab])
        te['r5'] = sum(te[f'r{h}'] for h in H5)
        te['r3'] = te.r1 + te.r2 + te.r3
        te['act5'] = sum(te[f'a{h}'] for h in H5)
        te['act3'] = te.a1 + te.a2 + te.a3
        parts.append(te)
    return pd.concat(parts).reset_index(drop=True)


def rank(O, col, act, mask=None):
    O = O if mask is None else O[mask]
    return np.mean([spearmanr(z[col], z[act])[0] for _, z in O.groupby('t')])


if __name__ == '__main__':
    pk = f'/tmp/nfl/ktc/marcel_{T.LG}.pkl'
    R = pd.read_pickle(pk) if os.path.exists(pk) else rows()
    R.to_pickle(pk)
    V = {k: [R[f'{k}{h}'].values for h in H5] for k in ('A', 'M', 'Mr', 'R')}
    V['A+M'] = [(R[f'A{h}'].values + R[f'M{h}'].values) / 2 for h in H5]
    V['A+R'] = [(R[f'A{h}'].values + R[f'R{h}'].values) / 2 for h in H5]
    print(f'{T.LG}: {len(R)} players, base seasons 2016-2020, held out, after recal and the season-by-age correction')
    base = None
    for k, P in V.items():
        O = evaluate(R, P)
        top = O.groupby('t', group_keys=False).apply(lambda z: z.nlargest(6, 'r5'))
        bypos = ' '.join(f'{p} {rank(O, "r5", "act5", O.pos == p):.3f}' for p in ('QB', 'RB', 'WR', 'TE'))
        line = (f'  {k:4s} five seasons {rank(O, "r5", "act5"):.3f} | three {rank(O, "r3", "act3"):.3f} | '
                f'top 6 a season produced {top.act5.sum() / top.r5.sum():.2f} of projection | {bypos}')
        if base is None:
            base = O
        else:
            rng = np.random.default_rng(9)
            idx = [np.where(O.t.values == t)[0] for t in sorted(O.t.unique())]
            d = []
            for _ in range(1000):
                s = 0.0
                for ix in idx:
                    j = rng.choice(ix, len(ix))
                    s += spearmanr(O.r5.values[j], O.act5.values[j])[0] - spearmanr(base.r5.values[j], base.act5.values[j])[0]
                d.append(s / len(idx))
            line += f' | vs A: better in {np.mean(np.array(d) > 0):.0%} of resamples'
        print(line)
