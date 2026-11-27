"""Usage-based expected points, from nflverse's ffopportunity model: for every target, carry and throw a player
actually got, the yards, catches, touchdowns and first downs a typical player would have produced from it.

A game's expected points are its actual league points with the modeled parts swapped for their expected values, so
touchdown luck and the odd long play come out and everything the model doesn't cover stays as scored. In season, the
level leans partly on these (fit/README.md): a run of touchdowns on few touches says less about next week than the
touches do.

Also: each NFL player's draft slot (nflverse players file), which sets a rookie's starting level.
"""
import io
import os
import time

import numpy as np
import pandas as pd
import requests

EP_URL = 'https://github.com/ffverse/ffopportunity/releases/download/latest-data/ep_weekly_{season}.csv'
PLAYERS_URL = 'https://github.com/nflverse/nflverse-data/releases/download/players/players.csv'
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache')

# ffopportunity stat -> the Sleeper scoring settings that pay for it (sign -1: pays for the opposite, e.g. an
# incompletion is a throw that wasn't completed). {pos} is the player's position, for per-position catch bonuses.
COMPONENTS = [
    ('pass_yards_gained', [('pass_yd', 1)]),
    ('pass_touchdown', [('pass_td', 1)]),
    ('pass_interception', [('pass_int', 1)]),
    ('pass_two_point_conv', [('pass_2pt', 1)]),
    ('pass_first_down', [('pass_fd', 1)]),
    ('pass_completions', [('pass_cmp', 1), ('pass_inc', -1)]),
    ('rush_yards_gained', [('rush_yd', 1)]),
    ('rush_touchdown', [('rush_td', 1)]),
    ('rush_two_point_conv', [('rush_2pt', 1)]),
    ('rush_first_down', [('rush_fd', 1)]),
    ('rec_yards_gained', [('rec_yd', 1)]),
    ('rec_touchdown', [('rec_td', 1)]),
    ('rec_two_point_conv', [('rec_2pt', 1)]),
    ('rec_first_down', [('rec_fd', 1)]),
    ('receptions', [('rec', 1), ('bonus_rec_{pos}', 1)]),
]
# the scoring the fit uses (nflverse half-PPR)
HALF_PPR = {'pass_yd': 0.04, 'pass_td': 4, 'pass_int': -2, 'pass_2pt': 2, 'rush_yd': 0.1, 'rush_td': 6, 'rush_2pt': 2,
            'rec': 0.5, 'rec_yd': 0.1, 'rec_td': 6, 'rec_2pt': 2}


def luck(ep, scoring):
    """Points each row of ffopportunity weekly data scored above its expected points, in this scoring."""
    pos = ep['position'].fillna('').astype(str).str.lower().to_numpy() if 'position' in ep else np.full(len(ep), '')
    total = np.zeros(len(ep))
    for col, keys in COMPONENTS:
        if col not in ep or f'{col}_exp' not in ep:
            continue
        diff = pd.to_numeric(ep[col], errors='coerce').fillna(0).to_numpy(float) \
            - pd.to_numeric(ep[f'{col}_exp'], errors='coerce').fillna(0).to_numpy(float)
        rate = np.zeros(len(ep))
        for key, sign in keys:
            if '{pos}' in key:
                for p in ('qb', 'rb', 'wr', 'te'):
                    rate[pos == p] += sign * float(scoring.get(key.format(pos=p)) or 0)
            else:
                rate += sign * float(scoring.get(key) or 0)
        total += rate * diff
    return total


def _cached(url, name, max_age, fetch):
    if fetch is not None:
        return fetch(url)
    path = os.path.join(CACHE_DIR, name)
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age:
        with open(path, 'rb') as f:
            return f.read()
    r = requests.get(url, timeout=90)
    r.raise_for_status()
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(path, 'wb') as f:
        f.write(r.content)
    return r.content


def weekly_luck(season, scoring, fetch=None):
    """{(gsis id, week): points above expected that week, in this league's scoring}. fetch(url) -> bytes, for tests."""
    raw = _cached(EP_URL.format(season=season), f'ep_weekly_{season}.csv', 6 * 3600, fetch)
    ep = pd.read_csv(io.BytesIO(raw), low_memory=False)
    ep = ep[ep.player_id.notna()].copy()
    lk = pd.DataFrame({'player_id': ep.player_id.astype(str).to_numpy(), 'week': pd.to_numeric(ep.week, errors='coerce').to_numpy(),
                       'luck': luck(ep, scoring)})
    g = lk.groupby(['player_id', 'week']).luck.sum()
    return {(str(p), int(w)): float(v) for (p, w), v in g.items() if np.isfinite(w)}


def draft_picks(fetch=None):
    """{gsis id: overall NFL draft pick, or None if undrafted}."""
    raw = _cached(PLAYERS_URL, 'nflverse_players.csv', 24 * 3600, fetch)
    p = pd.read_csv(io.BytesIO(raw), usecols=['gsis_id', 'draft_pick'], low_memory=False).dropna(subset=['gsis_id'])
    return {str(a): (float(b) if pd.notna(b) else None) for a, b in zip(p.gsis_id, p.draft_pick)}


def gsis_of(pid, p):
    """A Sleeper player's GSIS id (Sleeper pads some with a space); test leagues use GSIS ids as player ids."""
    g = str(p.get('gsis_id') or '').strip()
    if g:
        return g
    return pid if str(pid).startswith('00-') else None
