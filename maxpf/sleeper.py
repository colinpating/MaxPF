"""Sleeper API client with a small disk cache. Every call goes through `fetch(url) -> JSON`, so tests can swap in
saved responses."""
import json
import os
import time

import requests

BASE = 'https://api.sleeper.app/v1'
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache', 'sleeper')


def http_fetch(url, ttl_hours=0.0):
    """GET url as JSON, cached on disk for ttl_hours (0 = no cache)."""
    path = os.path.join(CACHE_DIR, url.replace(BASE, '').strip('/').replace('/', '_') + '.json')
    if ttl_hours and os.path.exists(path) and (time.time() - os.path.getmtime(path)) < ttl_hours * 3600:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    last = None
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=45, headers={'User-Agent': 'MaxPF/2.0'})
            r.raise_for_status()
            data = r.json()
            if ttl_hours:
                os.makedirs(CACHE_DIR, exist_ok=True)
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump(data, f)
            return data
        except (requests.RequestException, ValueError) as e:
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f'Sleeper request failed: {url} ({last})')


class Sleeper:
    def __init__(self, fetch=None):
        self._fetch = fetch or http_fetch

    def get(self, path, ttl=0.0):
        return self._fetch(f'{BASE}/{path}', ttl) if self._fetch is http_fetch else self._fetch(f'{BASE}/{path}')

    def state(self):
        return self.get('state/nfl', 0.25) or {}

    def user(self, username):
        return self.get(f'user/{username}', 24) or {}

    def user_leagues(self, user_id, season):
        return [lg for lg in (self.get(f'user/{user_id}/leagues/nfl/{season}', 1) or []) if lg.get('sport', 'nfl') == 'nfl']

    def league(self, lid):
        return self.get(f'league/{lid}') or {}

    def rosters(self, lid):
        return self.get(f'league/{lid}/rosters') or []

    def users(self, lid):
        return self.get(f'league/{lid}/users') or []

    def matchups(self, lid, week, final=False):
        return self.get(f'league/{lid}/matchups/{week}', 24 * 7 if final else 0) or []

    def winners_bracket(self, lid):
        return self.get(f'league/{lid}/winners_bracket') or []

    def traded_picks(self, lid):
        rows = self.get(f'league/{lid}/traded_picks')
        if not isinstance(rows, list):
            raise ValueError('No valid pick ownership response')
        return rows

    def transactions(self, lid, rnd):
        """The league's transactions in one round (week) of its season: trades, waivers, free agents."""
        return self.get(f'league/{lid}/transactions/{rnd}') or []

    def players(self):
        return self.get('players/nfl', 12) or {}

    def season_stats(self, season, final=True):
        return self.get(f'stats/nfl/regular/{season}', 24 * 30 if final else 6) or {}

    def week_stats(self, season, week, final=True):
        return self.get(f'stats/nfl/regular/{season}/{week}', 24 * 30 if final else 1) or {}

    def week_projections(self, season, week):
        """Sleeper's projected stat lines for one week ({player id: stats}); they change through the week."""
        return self.get(f'projections/nfl/regular/{season}/{week}', 3) or {}
