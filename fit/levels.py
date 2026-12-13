"""Preseason level model: recent seasons weighted by games (older seasons discounted), pulled toward the position
average by K0 "average games", times an age factor. Fitted by position on 2014-2025 targets.

  base  = (sum_j d^(j-1) g_j p_j + K0 m M) / (sum_j d^(j-1) g_j + K0)
  level = base * exp(age_curve(age))

p_j, g_j: points per game and games (capped at 17) j seasons back; M: last season's rostered-level pool average at
the position; m: where an unknown player sits relative to that pool. Age curve: linear in age on a log scale, with
bends for QBs.

Target: the season's points per game, each player-season weighted by its games (capped at 17), every player with a
game (since Dec 13, 2026). A level is what a player scores in the games he plays, and the simulator multiplies it by
the games he plays: players who end up playing more score more (backups who take the job, starters who keep it), so
points per game played run about 3% above the average player-season's (rosterable players, held out; see
fit/fit_params.py), and a level fitted to the player-season average came up short in every game played. The rookie
levels by draft slot and the Sleeper blend (fit/fit_role.py) were already fitted per game played. Until Dec 13 each
player-season with 4+ games counted once (per_game=False).
"""
import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from history import MIN_G

# Bends in the age curve. Held-out seasons preferred a straight line (a steady % change per year) for RBs, WRs and
# TEs over curves with 1-4 bends; QBs gain from bends at 25 and 33 (fit/README.md).
KNOTS = {'QB': [25, 33], 'RB': [], 'WR': [], 'TE': []}
AGE_C = 27.0
RIDGE = 2.0


def design(s, pm, target_season):
    """Rows for players to project in target_season: inputs from the 3 seasons before; target if known."""
    S = target_season
    cur = s[s.season == S].set_index('player_id')
    prev = {j: s[s.season == S - j].set_index('player_id') for j in (1, 2, 3)}
    ids = set(prev[1][prev[1].pool].index) | set(prev[2][prev[2].pool].index.difference(prev[1][prev[1].g >= MIN_G].index))
    rows = []
    for pid in ids:
        r = {'player_id': pid, 'season': S}
        for j in (1, 2, 3):
            if pid in prev[j].index:
                x = prev[j].loc[pid]
                r[f'p{j}'], r[f'g{j}'] = float(x.ppg), float(min(x.g, 17))
                r['position'], r['name'] = x.position, x['name']
                if 'age' not in r or pd.isna(r.get('age')):
                    r['age'] = float(x.age) + j if pd.notna(x.age) else np.nan
            else:
                r[f'p{j}'], r[f'g{j}'] = 0.0, 0.0
        r['M'] = float(pm.get((S - 1, r['position']), np.nan))
        if pid in cur.index:
            r['y'], r['gy'] = float(cur.loc[pid].ppg), float(cur.loc[pid].g)
        else:
            r['y'], r['gy'] = np.nan, 0.0
        rows.append(r)
    return pd.DataFrame(rows)


def age_basis(age, pos):
    a = np.asarray(age, float)
    cols = [a - AGE_C] + [np.maximum(a - k, 0) for k in KNOTS[pos]]
    return np.column_stack(cols)


def predict(X, theta, pos, with_age=True):
    ld, lk, m = theta[:3]
    d, K0 = np.exp(ld), np.exp(lk)
    w = np.column_stack([X.g1, d * X.g2, d * d * X.g3])
    p = np.column_stack([X.p1, X.p2, X.p3])
    base = ((w * p).sum(1) + K0 * m * X.M) / (w.sum(1) + K0)
    if not with_age:
        return base.values if hasattr(base, 'values') else base
    c = np.asarray(theta[3:])
    return np.asarray(base) * np.exp(age_basis(X.age.fillna(AGE_C), pos) @ c)


def fit(X, pos, with_age=True, per_game=True):
    X = X[X.y.notna() & (X.gy >= (1 if per_game else MIN_G))]
    g = np.minimum(X.gy.values, 17.0)
    w = np.sqrt(g / g.mean()) if per_game else 1.0            # squared misses weighted by games, scaled to average 1
    n_age = 1 + len(KNOTS[pos])
    th0 = np.r_[np.log(0.5), np.log(6.0), 0.8, np.zeros(n_age if with_age else 0)]

    def res(th):
        r = (predict(X, th, pos, with_age) - X.y.values) * w
        if with_age:
            r = np.r_[r, RIDGE * np.asarray(th[4:])]          # smooth the age curve: penalize the bends, not the slope
        return r
    # keep the no-information target between 10% and 100% of the pool average and the pull between 0.5 and 40
    # games, so players with few recent games stay sensible (the fit sees few of them)
    lo = np.r_[np.log(0.05), np.log(0.5), 0.1, -np.inf * np.ones(len(th0) - 3)]
    hi = np.r_[np.log(1.5), np.log(40.0), 1.0, np.inf * np.ones(len(th0) - 3)]
    sol = least_squares(res, np.clip(th0, lo + 1e-9, hi - 1e-9), bounds=(lo, hi), method='trf')
    return sol.x


def describe(theta, pos):
    d, K0, m = np.exp(theta[0]), np.exp(theta[1]), theta[2]
    ages = np.arange(21, 38)
    f = np.exp(age_basis(ages, pos) @ np.asarray(theta[3:])) if len(theta) > 3 else np.ones(len(ages))
    return d, K0, m, dict(zip(ages.tolist(), np.round(f / f[ages == 26][0], 3).tolist()))
