"""Player model at run time: levels, their uncertainty, weekly scatter and availability, from maxpf/params.json.

A player's level is league points per game when he plays. Parameters are scale-free, so the same file works for any
scoring; the position averages (M) come from the league's own scoring at run time.
"""
import json
import os
from functools import lru_cache

import numpy as np
from scipy.stats import beta, gamma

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
    """The fitted file; MAXPF_PARAMS names another (to compare fits in the backtests)."""
    with open(os.environ.get('MAXPF_PARAMS') or os.path.join(HERE, 'params.json')) as f:
        return json.load(f)


def age_factor(pos, age):
    if pos not in CORE or age is None or not np.isfinite(age):
        return 1.0
    p = params()['preseason'][pos]
    a = float(np.clip(age, 21.0, 38.0))
    basis = [a - p['age_center']] + [max(a - k, 0.0) for k in p['age_knots']]
    return float(np.exp(np.dot(basis, p['age_coef'])))


def history_weight(pos, hist):
    """Games behind a player's preseason level: each season back counts d times the one after it (17 games max)."""
    d = SOLO_PRE['d'] if pos in SOLO else params()['preseason'][pos]['d']
    return float(sum((d ** j) * min(g, 17) for j, (_, g) in enumerate(hist)))


def rookie_ratio(pos, pick):
    """A rookie's level as a share of the position's pool average, from his overall NFL draft pick."""
    bins = params()['rookie_by_pick'][pos]
    for b in bins:
        if b['from'] <= pick <= b['to']:
            return b['ratio']
    return bins[-1]['ratio']


def _level_sd(pos, tier):
    v = params()['level_rel_sd'][pos]
    return v[tier] if isinstance(v, list) else v


def preseason_level(pos, hist, age, M, years_exp, pick=None):
    """hist: [(points per game, games)] for 1, 2 and 3 seasons back (games 0 if none); pick: overall NFL draft pick,
    if known (rookies). Returns (level, relative sd of the true level)."""
    P = params()
    pr = SOLO_PRE if pos in SOLO else P['preseason'][pos]
    d, K0, m = pr['d'], pr['K0'], pr['m']
    W = history_weight(pos, hist)
    if W == 0 and pos in CORE and (years_exp or 0) == 0:
        r = P['rookie'][pos]
        if pick:
            return rookie_ratio(pos, pick) * M, min(r['rel_sd'], 0.8)
        return r['ratio'] * M * age_factor(pos, age) / age_factor(pos, 22.5), min(r.get('rel_sd_unknown_pick', r['rel_sd']), 0.8)
    num = sum((d ** j) * min(g, 17) * ppg for j, (ppg, g) in enumerate(hist))
    base = (num + K0 * m * M) / (W + K0)
    level = max(base * age_factor(pos, age), 0.0)
    rel_sd = SOLO_REL_SD if pos in SOLO else _level_sd(pos, tier_of(pos, level, M))
    # less data -> wider range; the fitted sd is for a typical player with about two full seasons behind him
    typical = 17 + d * 17
    rel = rel_sd * np.sqrt((typical + K0) / (W + K0))
    return level, float(min(rel, 0.8))


def inseason_level(pos, pre, pre_sd, games, W=0.0, rookie=False, started=True, tier=1, use_x=True):
    """Blend the preseason level with this season's games: [(week, points, expected points or None)].

    Recent games count more (half-life in games); this season's points per game lean partly on usage-based expected
    points; the preseason level counts as K games, fewer when it rests on little history (rookies have their own K);
    a player who hasn't played yet once the season is under way is marked down, since such players score less than
    their preseason level when they do play. Returns (level, sd of the true level as a share of it)."""
    n = len(games)
    if pos in SOLO:
        c = float(np.mean([g[1] for g in games])) if n else 0.0
        return (n * c + SOLO_K1 * pre) / (n + SOLO_K1), pre_sd * np.sqrt(SOLO_K1 / (SOLO_K1 + n))
    P = params()
    q = P['inseason'][pos] if use_x else P['inseason_no_x'][pos]
    if n:
        wk = np.array([g[0] for g in games], float)
        pts = np.array([g[1] for g in games], float)
        xp = np.array([g[1] if g[2] is None else g[2] for g in games], float)
        wt = 0.5 ** ((wk.max() - wk) / q['half_life'])
        a = q.get('alpha', 1.0)
        obs = a * (wt @ pts) / wt.sum() + (1 - a) * (wt @ xp) / wt.sum()
    else:
        obs = 0.0
    d = P['preseason'][pos]['d']
    K = q['Kr'] if rookie else q['K1'] * (W + q['W0']) / (17 * (1 + d) + q['W0'])
    level = (n * obs + K * pre) / (n + K)
    if n == 0 and started:
        level *= P['not_yet_played'][min(int(tier), 2)]
    return level, pre_sd * np.sqrt(q['Ku'] / (q['Ku'] + n))


def drawn_mean(q):
    """A table's mean as the simulator draws from it: straight lines between the quantiles (the trapezoid rule)."""
    q = np.asarray(q, float)
    return float((q[0] / 2 + q[1:-1].sum() + q[-1] / 2) / (len(q) - 1))


@lru_cache(maxsize=None)
def noise_table(pos, tier):
    """201 quantiles of points / level for one game he plays, by tier (mean 1 as drawn). The simulator uses
    scatter_table for QBs, RBs, WRs and TEs when it knows the position's average; this by-tier table otherwise."""
    if pos in SOLO:
        cv = SOLO_CV[pos]
        q = gamma.ppf(np.linspace(0.0025, 0.9975, 201), a=1 / cv ** 2, scale=cv ** 2)
        return q / drawn_mean(q)
    return np.asarray(params()['noise'][pos]['q'][tier])


@lru_cache(maxsize=None)
def _scatter_at(pos, r100):
    sc = params()['scatter'][pos]
    rs, r = sc['r'], r100 / 100
    j = int(np.searchsorted(rs, r))
    if j == 0:
        return np.asarray(sc['q'][0], float)
    if j >= len(rs):
        return np.asarray(sc['q'][-1], float)
    a = (r - rs[j - 1]) / (rs[j] - rs[j - 1])
    return (1 - a) * np.asarray(sc['q'][j - 1], float) + a * np.asarray(sc['q'][j], float)


def scatter_table(pos, ratio):
    """201 quantiles of points / level for one game he plays, at his level / the position's average (rounded to 0.01):
    between the fitted bins' tables, the end bins' beyond them; mean 1 as drawn. A deep-bench player at 0.15 of the
    average scatters about twice as much as one at 0.7 (fit/fit_params.py)."""
    if pos not in CORE:
        return noise_table(pos, 1)
    return _scatter_at(pos, int(round(max(float(ratio), 0.0) * 100)))


def clear_caches():
    """After MAXPF_PARAMS changes (the backtests compare fits)."""
    params.cache_clear()
    noise_table.cache_clear()
    _scatter_at.cache_clear()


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
    """Chance a player who starts the season healthy (on a team, no injury tag) plays no games at all this season, though
    not retired (preseason projections only). Fitted on players healthy at week 1 since Dec 12, 2026; before, on every
    player, so it counted the injured twice (their tag already keeps them out)."""
    if pos in SOLO:
        return 0.0
    tab = params().get('season_out', {}).get(pos, {}).get(str(tier))
    if not tab:
        return 0.0
    band = '<=25' if (age is None or not np.isfinite(age) or age < 25.5) else ('26-29' if age < 29.5 else '30+')
    return float(tab.get(band, 0.0))


def season_out_reserve(pos, tier):
    """Preseason, a player on a reserve list (IR, PUP, NFI, suspended): the chance of no games all season beyond
    what the weekly chain already gives a player out long."""
    if pos in SOLO:
        return 0.0
    v = params().get('season_out_reserve')
    return float(v[min(int(tier), 2)]) if v else 0.0


def first_game(status, pos='WR', tier=1, week1=False):
    """(chance of playing the next game, games already missed) from Sleeper's injury_status. week1: the season's first
    game, when a player with no tag nearly always plays (stars) or is more often without a touch (deep bench)."""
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
    h = sp.get('healthy_week1') if week1 and sp.get('healthy_week1') else sp.get('healthy', 0.95)
    if isinstance(h, dict):                   # by position since Dec 13, 2026 (QBs below starter level play less often)
        h = h.get(pos, h.get('WR'))
    return (h[min(int(tier), 2)] if isinstance(h, list) else h), 0


def back_game(pos, tier, run, ever=True):
    """In season, a player on an NFL team with no injury tag who missed his team's last `run` games: the chance he plays
    the next one. The weekly chain's chance of staying out after a miss is fitted on every player who missed a game, most
    of them hurt and on the injury report; one with no tag has been cleared and comes back far more often (tier 1, back
    from one game missed: receivers and tight ends play the next about 90% of the time, backs 68%, QBs 49%, where the
    chain said 28-47%: fit/fit_params.py, Dec 13, 2026). ever: he has played a game this season (one who hasn't, a
    back-up kept inactive, comes back less). Without the fitted table: the chain's 1 - chance of staying out."""
    tab = params().get('return_play')
    if pos in SOLO or not tab or pos not in tab:
        return 1 - availability(pos, tier)['stay_out'][min(run, 5) - 1]
    return float(tab[pos]['played' if ever else 'none'][min(int(tier), 2)][min(int(run), 3) - 1])


def back_role(pos, proj_half=None, pass_att=None):
    """In season, a player with no injury tag back from missing his team's last games, whose team plays next week: the
    chance he plays the next game from the role Sleeper's projection for it gives him, or None (back_game stands). A
    back, receiver or tight end by the projection's half-PPR points (bands at 0.5, 1.5, 3 and 4.5: over 4.5, 97.5% play
    it, against 56-78% from back_game); a QB Sleeper projects for 20+ throws plays it (99%, against 34%). No projection
    (band 0) keeps back_game: Sleeper's final projection then means he sits (12% play), but the app often runs before it
    is final. Fitted on 2020-2025, held out by season: fit/fit_return.py, Dec 14, 2026."""
    v = params().get('return_role')
    if not v or pos in SOLO:
        return None
    if pos == 'QB':
        return float(v['qb_starter']) if pass_att is not None and pass_att >= v['qb_start_att'] else None
    if pos not in v['pos'] or proj_half is None:
        return None
    p = v['p_back'][int(np.digitize(proj_half, v['cuts'], right=True))]
    return None if p is None else float(p)


def reserve_out_now(pos, tier):
    """In season, a player on a reserve list (IR, PUP, ...): the chance he plays no more games this season beyond what
    the weekly chain already gives a player out long (most stay out the season: fit/fit_params.py, Dec 13, 2026; the
    chain alone had them playing about twice the games they did). 0 without the fitted table."""
    if pos in SOLO:
        return 0.0
    v = params().get('reserve_out_now')
    return float(v[min(int(tier), 2)]) if v else 0.0


def own_miss(pos, tier, seq, prior=None, strength=False):
    """In season: the chance of missing a game after playing one, from the player's own record this season (seq: played
    or not, the team's games so far, in order) shrunk toward the tier's (or prior's, e.g. a deep-bench role's) by
    own_miss_prior games' worth. Each miss after a game played counts own_miss_weight for his tier (since Dec 13, 2026:
    a deep-bench player's misses are lost roles that last and count whole; a starter's are injuries that heal and don't
    count, as a starter who had missed a game went on to miss at the tier's rate held out: fit/fit_params.py). None for
    K, DEF, or without the fitted prior (then the tier's rate stands). strength: (rate, games' worth behind it: own_miss_prior plus his own games played followed
    by another and his weighted misses), the spread of his own rate that the simulator draws (miss_draws)."""
    A = params().get('own_miss_prior')
    if not A or pos not in CORE or len(seq) < 2:
        return (None, None) if strength else None
    pp = sum(1 for a, b in zip(seq, seq[1:]) if a and b)
    pm = sum(1 for a, b in zip(seq, seq[1:]) if a and not b)
    h0 = availability(pos, tier)['miss_after_play'] if prior is None else prior
    c = (params().get('own_miss_weight') or [1.0] * 3)[min(int(tier), 2)]
    pm = c * pm                    # since Dec 13, 2026 a starter's misses don't count: the injury heals (own_miss_weight)
    h = (A * h0 + pm) / (A + pp + pm)
    return (h, float(A + pp + pm)) if strength else h


def miss_spread():
    """Players differ in how often they get hurt: a player's own chance of missing a game after playing one sits around
    his tier's (or role's) rate like a Beta with this many games' worth behind it, the own_miss_prior that shrinks his
    record toward the rate (Dec 13, 2026). The simulator draws his rate once per simulated season, so a player healthy
    now keeps playing more often than one fixed average rate says (held out in fit/fit_params.py: healthy players were
    projected 0.2-0.3 games short over the rest of a season). None: without the fitted prior (a fixed rate)."""
    return params().get('own_miss_prior')


def season_swing(weeks_played):
    """The sd of the season-wide swing in scoring left for the weeks still to simulate, after weeks_played (0: before the
    season, or next season): sd0 x K / (K + weeks_played), fitted held out in fit/fit_params.py (Dec 13, 2026). Some
    seasons score more than others across the whole NFL; the in-season level learns part of it from the games played.
    0 without the fitted values."""
    sw = params().get('season_swing')
    if not sw:
        return 0.0
    return float(sw['sd0'] * sw['K'] / (sw['K'] + max(weeks_played, 0)))


def miss_nodes(h, strength, k=24):
    """The miss rates a player with mean rate h and `strength` games' worth behind it might have, as k equally likely
    values (quantiles of the Beta), for expected games that match the simulator's draws. [h] if strength is None or 0."""
    if not strength or h <= 0 or h >= 1:
        return np.array([h])
    return beta.ppf((np.arange(k) + 0.5) / k, h * strength, (1 - h) * strength)


def final_week():
    """The NFL's final regular-season week, when starters rest and the hurt are shut down: the miss rate after a game
    played as a multiple of the usual one, by tier, and the chance of staying out after 1-5+ misses. None if not fitted."""
    return params().get('availability_final')


def season_share(pos, tier, h, games=17):
    """Expected share of a season's games he plays under the weekly chain (availability: his miss rate h after a game
    played, the tier's chance of staying out after a miss), starting healthy as a projection a season ahead does. Exact,
    over the run of games missed (0, 1, ... 5+)."""
    st = np.asarray(availability(pos, tier)['stay_out'], float)
    pf = first_game(None, pos, tier)[0]
    dist = np.zeros(6)
    dist[0] = 1.0
    played = 0.0
    for w in range(games):
        p_play = np.r_[pf, np.zeros(5)] if w == 0 else np.r_[1 - h, 1 - st]
        now = float((dist * p_play).sum())
        played += now
        miss = dist * (1 - p_play)
        dist = np.zeros(6)
        dist[0] = now
        dist[1] += miss[0]
        for r in range(1, 6):
            dist[min(r + 1, 5)] += miss[r]
    return played / games


@lru_cache(maxsize=None)
def _share_table(pos, tier):
    h = np.geomspace(0.0005, 0.9, 400)
    return h, np.array([season_share(pos, tier, x) for x in h])


def miss_rate_for(pos, tier, share):
    """The miss rate after a game played whose season share of games (season_share) is `share`: how a projected share
    of games (nextmodel) becomes the weekly chain. Clipped to what the chain can reach."""
    h, s = _share_table(pos, tier)
    return float(np.interp(share, s[::-1], h[::-1]))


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
