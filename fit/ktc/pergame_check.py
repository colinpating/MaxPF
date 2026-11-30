"""Points a game and games played, apart (Nov 30, 2026).

Colin: "My intuition is that per game projection with an age curve should stabilize after like 2 seasons and be a much
better indicator than comparable... Are durable players projecting better because they were durable? Ie we're getting
messed up too much by injuries for everyone else?"

Holds out base seasons 2016-2020 the way horizon_check.py does (comparables from the other base seasons, never the
player himself; age curves fitted without the projected players' own later seasons). For each player and each of the
next five seasons:
  points a game, in seasons he plays 6+ games: his level moved along his position's age curve (what the curve
    projection uses), against his comparables' points a game that season (dynasty_title.predict's kernel and slopes,
    on the comparables who played 6+ games), against his level held flat;
  games: his comparables' games that season (0 for those out of the league), against what the curve projection
    assumes (its chance of a 6-game season times the position's average games when playing);
  title odds, five ways:
    A  comparables (dynasty_title.predict, what the page uses for most players)
    B  the curve projection as built (dynasty_title.curve_projection)
    C  comparables split in two: their points a game, their games
    D  the curve's points a game with the comparables' games
  (C and D share the games and the spread, so C against D is points a game alone; B against D is games alone.)
Groups: seasons with real playing time among his last three (this one with 4+ games through week 12, the two before
with 6+), and attendance over this season and last (0.9+ of games: durable).

Found (Super Dynasty; Die Nasty alike): points a game, next three seasons, error and rank, curve against comparables:
durable with 2-3 seasons 3.68 / 0.733 against 3.56 / 0.739; missed games 3.93 / 0.608 against 3.55 / 0.645 (the curve
0.45 too high). Games a season: durable 10.2 played, comparables 9.9, curve 8.8; missed games 7.2, 8.0, 7.9. Five-season
title odds, everyone: A 0.567, B 0.556, C 0.571, D 0.561 (Die Nasty 0.504, 0.491, 0.513, 0.501); C beats D in every
group. But C puts the top far too high: the six projected highest each season produced 0.62 of their projection,
against 0.81 for A (0.61 and 0.77). Three seasons over 2016-2022 (dynasty_title.py with and without the split), a tie.
So A stays; the curves aren't used.

usage: python3 pergame_check.py [sf|1qb]        (caches its rows in /tmp/nfl/ktc/pergame_<league>.pkl)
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

H5 = range(1, 6)


def with_outcomes(B):
    """Games and points a game in each of the next five seasons (points a game only with 6+ games)."""
    F = T.FULL[['player_id', 'season', 'g', 'pts']]
    B = B.copy()
    for h in H5:
        m = B[['player_id', 't']].assign(season=B.t + h).merge(F, on=['player_id', 'season'], how='left')
        g = m.g.fillna(0).values
        B[f'gm{h}'] = g
        B[f'pg{h}'] = np.where(g >= 6, m.pts.fillna(0).values / np.maximum(g, 1), np.nan)
    return B


def kpredict(comps, h, x, col):
    """dynasty_title.predict's kernel and slopes, on another outcome (comparables with it observed)."""
    c = comps[(comps.t <= 2025 - h) & comps[col].notna()]
    y, L, A, V = c[col].values, c.level.values, c.age.values, c.avail.values

    def kern(widen):
        return np.exp(-0.5 * (((L - x.level) / (T.BW['level'][x.pos] * widen)) ** 2 + ((A - x.age) / (T.BW['age'] * widen)) ** 2
                              + ((V - x.avail) / (T.BW['avail'] * widen)) ** 2))
    for widen in (1.0, 1.5, 2.25):
        w = kern(widen)
        if w.sum() ** 2 / (w ** 2).sum() >= 12:
            break
    w2 = kern(widen * 2)
    mL, mA, my = np.average(L, weights=w2), np.average(A, weights=w2), np.average(y, weights=w2)
    X = np.c_[L - mL, A - mA]
    WX = X * w2[:, None]
    bL, bA = np.linalg.solve(X.T @ WX + 1e-9 * np.eye(2), WX.T @ (y - my))
    return float(np.average(y, weights=w) + bL * (x.level - np.average(L, weights=w)) + bA * (x.age - np.average(A, weights=w)))


def curve_parts(m, x):
    """The curve projection's points a game and expected games, seasons 1-5."""
    at, sd, beta, games = m
    lv = T.LV[x.pos]
    level, age, alive, lev, gms = x.level, x.age, 1.0, [], []
    for _ in H5:
        alive *= 1 / (1 + np.exp(-(beta @ np.array([1, age - 27, (age - 27) ** 2, level - lv]))))
        level = level + at(age)
        age += 1
        lev.append(level)
        gms.append(alive * games)
    return lev, gms


def title(levels, games, sd, pos):
    lv = T.LV[pos]
    z = (np.array(levels) - lv) / sd
    return list(np.maximum(0.0, games) * T.K * ((np.array(levels) - lv) * norm.cdf(z) + sd * norm.pdf(z)))


def rows():
    BB = with_outcomes(T.B)
    comps_all = {p: BB[(BB.pos == p) & (BB.t <= 2024) & (BB.t >= 2013)] for p in T.LV}
    m = pd.read_csv(os.path.join(HERE, f'replay_title_odds_{T.LG}.csv')).set_index(['pid', 'season']).d_title * 100
    out = []
    for t in range(2016, 2021):
        for p in T.LV:
            c = comps_all[p][comps_all[p].t != t]
            tg = comps_all[p][(comps_all[p].t == t) & (comps_all[p].level_raw > T.LV[p] - 4) & (comps_all[p].g + comps_all[p].g_prev >= 4)]
            cm = T.fit_curve(p, t, drop=set(tg.player_id))
            sd = cm[1]
            for _, x in tg.iterrows():
                cx = c[c.player_id != x.player_id]
                A = [T.predict(cx, h, x) for h in H5]
                B = T.curve_projection(cm, x, 5)
                gc = np.clip([kpredict(cx, h, x, f'gm{h}') for h in H5], 0, 17)
                pc = [kpredict(cx, h, x, f'pg{h}') for h in H5]
                pv, gv = curve_parts(cm, x)
                C, D = title(pc, gc, sd, p), title(pv, gc, sd, p)
                out.append(dict(player_id=x.player_id, name=x['name'], pos=p, t=t, age=x.age, pick=x.pick, exp=x.exp, n=x.n,
                                avail=x.avail, level=x.level, level_raw=x.level_raw,
                                seasons=int(x.g >= 4) + int(x.g1 >= 6) + int(x.g2 >= 6),
                                fl=T.flat(x) if p == 'QB' else 0.0,
                                **{f'A{h}': A[h - 1] for h in H5}, **{f'B{h}': B[h - 1] for h in H5},
                                **{f'C{h}': C[h - 1] for h in H5}, **{f'D{h}': D[h - 1] for h in H5},
                                **{f'pc{h}': pc[h - 1] for h in H5}, **{f'pv{h}': pv[h - 1] for h in H5},
                                **{f'gc{h}': gc[h - 1] for h in H5}, **{f'gv{h}': gv[h - 1] for h in H5},
                                **{f'ap{h}': x[f'pg{h}'] for h in H5}, **{f'ag{h}': x[f'gm{h}'] for h in H5},
                                **{f'a{h}': m.get((x.player_id, t + h), 0.0) for h in H5}))
    return pd.DataFrame(out)


def evaluate(R, P):
    """Five-season title odds held out after recal and the season-by-age correction (refitted without the base
    season), QBs mixed with their recent seasons held flat as on the page. P: five arrays of projections."""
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
        te['r5'] = sum(te[f'p{h}'].values * f * np.array([g[a][h - 1] for a in ab]) for h in H5)
        te['act5'] = sum(te[f'a{h}'] for h in H5)
        parts.append(te)
    return pd.concat(parts)


def rank(O, mask=None):
    O = O if mask is None else O[mask]
    return np.mean([spearmanr(q.r5, q.act5)[0] for _, q in O.groupby('t') if len(q) > 4])


if __name__ == '__main__':
    pk = f'/tmp/nfl/ktc/pergame_{T.LG}.pkl'
    R = pd.read_pickle(pk) if os.path.exists(pk) else rows()
    R.to_pickle(pk)
    R = R.reset_index(drop=True)
    R['grp'] = np.where(R.seasons >= 2, '2-3 seasons', '1 season') + np.where(R.avail >= 0.9, ', durable', ', missed games')
    G = sorted(R.grp.unique())
    print(f'{T.LG}: {len(R)} players, base seasons 2016-2020')
    print('  groups:', dict(R.grp.value_counts()))

    # points a game, seasons 1-3 he played 6+ games
    print('\n  points a game, next three seasons he played 6+ (error = projected - actual):')
    L = []
    for h in (1, 2, 3):
        z = R[R[f'ap{h}'].notna()]
        L.append(pd.DataFrame(dict(grp=z.grp, t=z.t, h=h, act=z[f'ap{h}'], curve=z[f'pv{h}'], comps=z[f'pc{h}'], flat=z.level)))
    L = pd.concat(L)
    for gname, q in [('everyone', L)] + [(g, L[L.grp == g]) for g in G]:
        cells = []
        for k in ('curve', 'comps', 'flat'):
            e = q[k] - q.act
            r = np.mean([spearmanr(z[k], z.act)[0] for _, z in q.groupby(['t', 'h']) if len(z) > 4])
            cells.append(f'{k} rms {np.sqrt(np.mean(e ** 2)):.2f} bias {e.mean():+.2f} rank {r:.3f}')
        print(f'    {gname:26s} n {len(q):5d} | ' + ' | '.join(cells))

    # games, seasons 1-3 (0 if out of the league)
    print('\n  games a season, next three seasons (0 if out of the league):')
    M = pd.concat([pd.DataFrame(dict(grp=R.grp, act=R[f'ag{h}'], comps=R[f'gc{h}'], curve=R[f'gv{h}'])) for h in (1, 2, 3)])
    for gname, q in [('everyone', M)] + [(g, M[M.grp == g]) for g in G]:
        print(f'    {gname:26s} actual {q.act.mean():5.1f} | comps {q.comps.mean():5.1f} (rms {np.sqrt(np.mean((q.comps - q.act) ** 2)):.1f})'
              f' | curve {q.curve.mean():5.1f} (rms {np.sqrt(np.mean((q.curve - q.act) ** 2)):.1f})')

    # five-season title odds, held out
    print('\n  five-season title odds, held out (rank within the group | everyone, with that group switched):')
    base = {k: evaluate(R, [R[f'{k}{h}'].values for h in H5]) for k in 'ABCD'}
    for k in 'ABCD':
        print(f'    {k}: everyone {rank(base[k]):.3f} | ' + ' | '.join(f'{g} {rank(base[k], base[k].grp == g):.3f}' for g in G))
    for gsel, lab in [(R.seasons >= 2, '2-3 seasons'), ((R.seasons >= 2) & (R.avail >= 0.9), '2-3 seasons, durable'),
                      ((R.seasons >= 2) & (R.avail < 0.9), '2-3 seasons, missed games')]:
        for k in 'BD':
            for w in (0.5, 1.0):
                P = [np.where(gsel, (1 - w) * R[f'A{h}'] + w * R[f'{k}{h}'], R[f'A{h}']) for h in H5]
                O = evaluate(R, P)
                print(f'    {lab:26s} {k} at {w}: everyone {rank(O):.3f}, the group {rank(O, gsel.values):.3f} '
                      f'(A alone: {rank(base["A"], gsel.values):.3f})')
