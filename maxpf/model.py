"""Player model at run time: levels, their uncertainty, weekly scatter and availability, from maxpf/params.json.

A player's level is league points per game when he plays. Parameters are scale-free, so the same file works for any
scoring; the position averages (M) come from the league's own scoring at run time.
"""
import json
import os
from functools import lru_cache

import numpy as np
from scipy.stats import gamma

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = ('QB', 'RB', 'WR', 'TE')
SOLO = ('K', 'DEF')
SUPPORTED = CORE + SOLO

# K and DEF aren't in the fitted file: their weekly scores are hard to predict, so they lean on the position average
SOLO_PRE = {'d': 0.5, 'K0': 8.0, 'm': 1.0}
SOLO_K1 = 8.0
SOLO_REL_SD = 0.2
SOLO_CV = {'K': 0.5, 'DEF': 0.75}
SOLO_AVAIL = {'miss_after_play': 0.01, 'stay_out': [0.3] * 5}

# Sleeper injury_status -> (chance he plays the next game, games already missed before it)
OUT_LONG = ('IR', 'PUP', 'NA', 'DNR')
OUT_SHORT = ('Out', 'Sus', 'COV')


@lru_cache(maxsize=1)
def params():
    with open(os.path.join(HERE, 'params.json')) as f:
        return json.load(f)


def age_factor(pos, age):
    if pos not in CORE or age is None or not np.isfinite(age):
        return 1.0
    p = params()['preseason'][pos]
    a = float(np.clip(age, 21.0, 38.0))
    basis = [a - p['age_center']] + [max(a - k, 0.0) for k in p['age_knots']]
    return float(np.exp(np.dot(basis, p['age_coef'])))


def preseason_level(pos, hist, age, M, years_exp):
    """hist: [(points per game, games)] for 1, 2 and 3 seasons back (games 0 if none).
    Returns (level, relative sd of the true level)."""
    P = params()
    if pos in SOLO:
        pr, rel_sd = SOLO_PRE, SOLO_REL_SD
    else:
        pr, rel_sd = P['preseason'][pos], P['level_rel_sd'][pos]
    d, K0, m = pr['d'], pr['K0'], pr['m']
    W = sum((d ** j) * min(g, 17) for j, (_, g) in enumerate(hist))
    if W == 0 and pos in CORE and (years_exp or 0) == 0:
        r = P['rookie'][pos]
        return r['ratio'] * M * age_factor(pos, age) / age_factor(pos, 22.5), min(r['rel_sd'], 0.8)
    num = sum((d ** j) * min(g, 17) * ppg for j, (ppg, g) in enumerate(hist))
    base = (num + K0 * m * M) / (W + K0)
    # less data -> wider range; the fitted sd is for a typical player with about two full seasons behind him
    typical = 17 + d * 17
    rel = rel_sd * np.sqrt((typical + K0) / (W + K0))
    return max(base * age_factor(pos, age), 0.0), float(min(rel, 0.8))


def inseason_level(pos, pre, pre_sd, n, c):
    """Blend the preseason level with this season's points per game c over n games."""
    K1 = SOLO_K1 if pos in SOLO else params()['inseason'][pos]['K1']
    lvl = (n * c + K1 * pre) / (n + K1) if (n + K1) > 0 else pre
    return lvl, pre_sd * np.sqrt(K1 / (K1 + n))


@lru_cache(maxsize=None)
def noise_table(pos, tier):
    """201 quantiles of points / level for one game he plays."""
    if pos in SOLO:
        cv = SOLO_CV[pos]
        q = gamma.ppf(np.linspace(0.0025, 0.9975, 201), a=1 / cv ** 2, scale=cv ** 2)
        return q / q.mean()
    return np.asarray(params()['noise'][pos]['q'][tier])


def tier_of(pos, level, M):
    if pos in SOLO or not M:
        return 1
    return int(np.digitize(level / M, params()['tier_cuts']))


def availability(pos, tier=1):
    if pos in SOLO:
        return SOLO_AVAIL
    a = params()['availability'][pos]
    return a[tier] if isinstance(a, list) else a


def season_out(pos, tier, age):
    """Chance a player who isn't retired plays no games at all this season (preseason projections only)."""
    if pos in SOLO:
        return 0.0
    tab = params().get('season_out', {}).get(pos, {}).get(str(tier))
    if not tab:
        return 0.0
    band = '<=25' if (age is None or not np.isfinite(age) or age < 25.5) else ('26-29' if age < 29.5 else '30+')
    return float(tab.get(band, 0.0))


def first_game(status, pos='WR', tier=1):
    """(chance of playing the next game, games already missed) from Sleeper's injury_status."""
    sp = params()['status_play']
    if status in OUT_LONG:
        return 0.0, 3
    if status in OUT_SHORT:
        return 0.0, 0
    if status == 'Doubtful':
        return sp.get('Doubtful', 0.01), 0
    if status == 'Questionable':
        return sp.get('Questionable', 0.61), 0
    if pos in SOLO:
        return 0.99, 0
    h = sp.get('healthy', 0.95)
    return (h[tier] if isinstance(h, list) else h), 0


def next_season_out(pos, tier, age):
    """Chance a player plays no games next season, retirement included (projections made a season ahead)."""
    if pos in SOLO:
        return 0.05
    tab = params().get('next_season_out', {}).get(pos, {}).get(str(tier))
    if not tab:
        return 0.1
    if age is None or not np.isfinite(age):
        band = '26-29'
    else:
        band = '<=25' if age < 25.5 else '26-29' if age < 29.5 else '30-32' if age < 32.5 else '33+'
    v = tab.get(band)
    return float(v) if v is not None else 0.1
