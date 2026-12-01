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
import re
import time
import unicodedata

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
    for attempt in range(3):            # a dropped connection or a server error gets two more tries; a 404 doesn't
        try:
            r = requests.get(url, timeout=90)
            if r.status_code < 500 or attempt == 2:
                break
        except (requests.ConnectionError, requests.Timeout):
            if attempt == 2:
                raise
        time.sleep(5)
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


def nfl_players(fetch=None):
    """nflverse's player list: GSIS id, name, birth date, position, ESPN id, overall NFL draft pick."""
    raw = _cached(PLAYERS_URL, 'nflverse_players.csv', 24 * 3600, fetch)
    cols = ['gsis_id', 'display_name', 'last_name', 'birth_date', 'position', 'espn_id', 'draft_pick']
    return pd.read_csv(io.BytesIO(raw), usecols=cols, dtype=str, low_memory=False).fillna('')


def draft_picks(nf):
    """{gsis id: overall NFL draft pick, or None if undrafted}."""
    return {g: (float(k) if k else None) for g, k in zip(nf.gsis_id, nf.draft_pick) if g}


SUFFIX = {'jr', 'sr', 'ii', 'iii', 'iv', 'v'}


def _norm(name):
    s = unicodedata.normalize('NFKD', str(name or '')).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r"[.'`\u2019]", '', s)
    return ' '.join(w for w in re.sub(r'[^a-z ]', ' ', s).split() if w not in SUFFIX)


class Matcher:
    """Sleeper player -> nflverse GSIS id. Sleeper fills its gsis_id for only about a quarter of fantasy-relevant
    players, so: GSIS id, then ESPN id, then name and birth date, then last name, birth date and position, then name
    and position when only one player fits. All 514 players with a 3+ point Sleeper projection in a 2025-26 week match."""

    def __init__(self, nf):
        nf = nf[nf.gsis_id != '']
        self.gsis = set(nf.gsis_id)
        self.espn = {e: g for e, g in zip(nf.espn_id, nf.gsis_id) if e}
        nm = [_norm(x) for x in nf.display_name]
        self.name_birth = {(a, b): g for a, b, g in zip(nm, nf.birth_date, nf.gsis_id) if a and b}
        self.last_birth, self.name_pos = {}, {}
        for a, ln, b, q, g in zip(nm, nf.last_name, nf.birth_date, nf.position, nf.gsis_id):
            if b:
                self.last_birth.setdefault((_norm(ln), b, q), []).append(g)
            self.name_pos.setdefault((a, q), []).append(g)

    def __call__(self, pid, p):
        g = str(p.get('gsis_id') or '').strip()
        if g in self.gsis:
            return g
        if str(pid).startswith('00-'):                                  # test leagues use GSIS ids as player ids
            return str(pid)
        e = str(p.get('espn_id') or '').strip()
        if e in self.espn:
            return self.espn[e]
        name, birth, pos = _norm(p.get('full_name') or f"{p.get('first_name', '')} {p.get('last_name', '')}"), \
            str(p.get('birth_date') or ''), p.get('position')
        if (name, birth) in self.name_birth:
            return self.name_birth[(name, birth)]
        v = self.last_birth.get((name.split(' ')[-1] if name else '', birth, pos))
        if v and len(v) == 1:
            return v[0]
        v = self.name_pos.get((name, pos))
        return v[0] if v and len(v) == 1 else None
