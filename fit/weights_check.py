"""How MaxPF and the trade check weight past seasons, and whether either should change (Dec 1, 2026). Colin: "Wait so is
the maxpf model diff than trade value weighting of past season production and is that justified?"

MaxPF's level weights each season by its games and by d per season back (fitted by position; after the season QB 0.53,
RB 0.38, WR 0.53, TE 0.33: the season before counts about half and the one before that a quarter or less). The trade
check's (fit/ktc/dynasty_title.py) weights seasons 3:2:1 by games (fixed): the season before counts two thirds and the one
before that a third. MaxPF pulls toward a fitted fraction m of the pool average by K0 fitted games, with a fitted age
curve; the trade check pulls toward the position's typical level by 12 weighted games, then fits points a game on its
level and age by least squares, for each season ahead.

Held out as next_fair.py (target seasons x ten player groups), each form at its best (everything but the weights fitted
on the training folds):
  geo   MaxPF's: weights 1, d, d^2 (d fitted)
  321   weights fixed at 3:2:1 (1, 2/3, 1/3)
  free  the season before and the one before that each weighted freely
  tc    the trade check's whole recipe: 3:2:1, 12 weighted games toward the typical level, touchdowns at usage for QB, WR
        and TE, points a game a line in level and age (fitted by position, on every player with an outcome)
A: one season ahead (MaxPF's target: points a game, 4+ games), base seasons whole and cut at week 12.
B: 1-5 seasons ahead (the trade check's: points a game in seasons of 6+ games), base seasons cut at week 12 (as it does).
Scored on the roster rows (next_fair.prep).

usage: python3 -I fit/weights_check.py <rows_dir> <nflverse_dir>
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, os.pardir))
import next_fair as N
import levels as L
from history import POS

OUT, RAW = sys.argv[1], sys.argv[2]
KINDS = ('geo', '321', 'free')
EXTRA = {'geo': 1, '321': 0, 'free': 2}


def form(th, P, G, A, kind, n_age):
    K0, m, c = np.exp(th[0]), th[1], th[2:2 + n_age]
    if kind == 'geo':
        d = np.exp(th[2 + n_age]); w = np.array([1.0, d, d * d])
    elif kind == '321':
        w = np.array([1.0, 2 / 3, 1 / 3])
    else:
        w = np.r_[1.0, np.exp(th[2 + n_age:4 + n_age])]
    W = G * w
    return ((W * P).sum(1) + K0 * m) / (W.sum(1) + K0) * np.exp(A @ c)


def fit(P, G, A, y, kind, n_age):
    e = EXTRA[kind]
    th0 = np.r_[np.log(6.0), 0.8, np.zeros(n_age), [np.log(0.5)] * e]
    lo = np.r_[np.log(0.5), 0.1, -np.inf * np.ones(n_age), [np.log(0.02)] * e]
    hi = np.r_[np.log(40.0), 1.0, np.inf * np.ones(n_age), [np.log(1.5)] * e]
    res = lambda th: np.r_[form(th, P, G, A, kind, n_age) - y, L.RIDGE * th[3:2 + n_age]]
    return least_squares(res, np.clip(th0, lo + 1e-9, hi - 1e-9), bounds=(lo, hi), method='trf').x


def tc(Ptr, Gtr, agetr, ytr, P, G, age, pos):
    """The trade check's level and points-a-game line, fitted on the training rows, predicted for the others."""
    def level(P_, G_, typical=None):
        n = 3 * G_[:, 0] + 2 * G_[:, 1] + G_[:, 2]
        raw = (3 * G_[:, 0] * P_[:, 0] + 2 * G_[:, 1] * P_[:, 1] + G_[:, 2] * P_[:, 2]) / np.where(n > 0, n, np.nan)
        return n, raw
    n, raw = level(Ptr, Gtr)
    ok = (Gtr[:, 0] + Gtr[:, 1] >= 4) & np.isfinite(raw)
    typical = (raw[ok] * n[ok]).sum() / n[ok].sum()
    lv = lambda n_, raw_: (np.nan_to_num(n_ * raw_) + 12 * typical) / (n_ + 12)
    X = np.c_[np.ones(len(ytr)), lv(n, raw), agetr - 27]
    b = np.linalg.lstsq(X, ytr, rcond=None)[0]
    n2, raw2 = level(P, G)
    return np.c_[np.ones(len(P)), lv(n2, raw2), age - 27] @ b


def arrays(D, pos, td_tc=False, h_age=0.0):
    P = D[['p1', 'p2', 'p3']].to_numpy(float)
    if td_tc and pos != 'RB':       # the trade check counts QB, WR and TE touchdowns at usage
        P = P - D[['tdl1', 'tdl2', 'tdl3']].to_numpy(float)
    G = D[['g1', 'g2', 'g3']].to_numpy(float)
    age = D.age.fillna(L.AGE_C).to_numpy(float) + h_age
    return P, G, age


def heldout(R, ycol, h_age, label, gmin):
    """Every form held out on R (target ycol as a share of M); returns the rows scored with each form's prediction."""
    R = R.copy()
    for k in KINDS + ('tc',):
        R[k] = np.nan
    has = R[ycol].notna()
    for S in sorted(R.season.unique()):
        for g in range(N.NF):
            tr, te = (R.season != S) & (R.grp != g) & has, (R.season == S) & (R.grp == g)
            if not te.any():
                continue
            for pos in POS:
                n_age = 1 + len(L.KNOTS[pos])
                a, b = tr & (R.position == pos), te & (R.position == pos)
                if not b.any():
                    continue
                da = a & R.design                                   # MaxPF's design rows (lev_fit)
                Pa, Ga, ag = arrays(R[da], pos, h_age=h_age)
                Pb, Gb, bg = arrays(R[b], pos, h_age=h_age)
                for k in KINDS:
                    th = fit(Pa, Ga, L.age_basis(ag, pos), R.loc[da, ycol].to_numpy(float), k, n_age)
                    R.loc[b, k] = form(th, Pb, Gb, L.age_basis(bg, pos), k, n_age)
                Pa, Ga, ag = arrays(R[a], pos, td_tc=True, h_age=h_age)
                Pb, Gb, bg = arrays(R[b], pos, td_tc=True, h_age=h_age)
                R.loc[b, 'tc'] = tc(Pa, Ga, ag, R.loc[a, ycol].to_numpy(float), Pb, Gb, bg, pos)
    C = R[R.roster & has]
    e0 = ((C[ycol] - C.geo) ** 2)
    out = [f'{label}: {len(C)} roster rows']
    for k in KINDS + ('tc',):
        e = (C[ycol] - C[k]) ** 2
        r2 = 1 - e.sum() / ((C[ycol] - C[ycol].mean()) ** 2).sum()
        by = (pd.DataFrame({'s': C.season, 'd': e - e0}).groupby('s').d.sum() < 0).sum()
        out.append(f'  {k:4s} R2 {r2:.3f}  vs geo {100 * (e.sum() - e0.sum()) / e0.sum():+.1f}%' + (f' (better in {by}/{C.season.nunique()} seasons)' if k != 'geo' else ''))
    print('\n'.join(out), flush=True)
    return R


def weights_all(R, ycol, h_age):
    """The weights each form chooses on every row (for reading, not scoring)."""
    out = {}
    for pos in POS:
        n_age = 1 + len(L.KNOTS[pos])
        D = R[R[ycol].notna() & R.design & (R.position == pos)]
        P, G, age = arrays(D, pos, h_age=h_age)
        A = L.age_basis(age, pos)
        tg = fit(P, G, A, D[ycol].to_numpy(float), 'geo', n_age)
        tf = fit(P, G, A, D[ycol].to_numpy(float), 'free', n_age)
        d = np.exp(tg[2 + n_age])
        out[pos] = f'geo 1 : {d:.2f} : {d * d:.2f} (K0 {np.exp(tg[0]):.1f})  free 1 : {np.exp(tf[2 + n_age]):.2f} : {np.exp(tf[3 + n_age]):.2f} (K0 {np.exp(tf[0]):.1f})'
    return out


if __name__ == '__main__':
    from history import weekly, seasons
    # A: one season ahead, MaxPF's rows and target
    for cut in ('full', 'w12'):
        R = N.prep(pd.read_parquet(os.path.join(OUT, f'rows_{cut}.parquet')))
        R['ya'] = np.where(R.gy >= N.MIN_G, R.y / R.M, np.nan)
        for pos, s in weights_all(R, 'ya', 0.0).items():
            print(f'A {cut} {pos}: {s}')
        heldout(R, 'ya', 0.0, f'A, one season ahead, base season {cut}', N.MIN_G)
    # B: 1-5 seasons ahead from base seasons cut at week 12, points a game in seasons of 6+ games
    S_ = seasons(weekly(RAW))[['player_id', 'season', 'g', 'ppg']]
    R = N.prep(pd.read_parquet(os.path.join(OUT, 'rows_w12.parquet')))
    for h in range(1, 6):
        t = S_.assign(season=S_.season - (h - 1)).rename(columns={'g': 'gh', 'ppg': 'ph'})   # row season S: base S-1, target S-1+h
        X = R.merge(t, on=['player_id', 'season'], how='left')
        X[f'y{h}'] = np.where(X.gh >= 6, X.ph / X.M, np.nan)
        X = X[X.season + h - 1 <= N.LAST_T]
        for pos, s in weights_all(X, f'y{h}', h - 1.0).items():
            print(f'B h{h} {pos}: {s}')
        heldout(X, f'y{h}', h - 1.0, f'B, {h} season(s) ahead (week 12 base)', 6)
