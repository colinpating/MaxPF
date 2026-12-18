"""NFL bye weeks from the nflverse schedule (a public file on GitHub), cached for a day."""
import io
import os
import time

import pandas as pd
import requests

URL = 'https://github.com/nflverse/nflverse-data/releases/download/schedules/games.csv'
CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache', 'nfl_games.csv')
TO_SLEEPER = {'LA': 'LAR', 'STL': 'LAR', 'SD': 'LAC', 'OAK': 'LV'}


def games(fetch_csv=None):
    if fetch_csv is not None:
        return pd.read_csv(io.StringIO(fetch_csv()))
    if os.path.exists(CACHE) and time.time() - os.path.getmtime(CACHE) < 86400:
        return pd.read_csv(CACHE)
    r = requests.get(URL, timeout=60)
    r.raise_for_status()
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, 'wb') as f:
        f.write(r.content)
    return pd.read_csv(io.BytesIO(r.content))


def byes(season, last_week=18, fetch_csv=None):
    """{Sleeper team abbreviation: set of regular-season weeks it doesn't play}. Empty if the schedule isn't out."""
    g = games(fetch_csv)
    g = g[(g.season == season) & (g.game_type == 'REG')]
    if g.empty:
        return {}
    out = {}
    weeks = set(range(1, last_week + 1))
    for side in ('home_team', 'away_team'):
        for t, w in g.groupby(side).week:
            out.setdefault(TO_SLEEPER.get(t, t), set()).update(int(x) for x in w)
    return {t: weeks - played for t, played in out.items()}


def final_week(season, fetch_csv=None):
    """The last week of the NFL regular season (18 since 2021), or None if the schedule isn't out."""
    g = games(fetch_csv)
    g = g[(g.season == season) & (g.game_type == 'REG')]
    return int(g.week.max()) if len(g) else None


def kickoffs(season, week, fetch_csv=None):
    """{Sleeper team abbreviation: kickoff (UTC datetime)} for one regular-season week; teams on bye are left out."""
    g = games(fetch_csv)
    g = g[(g.season == season) & (g.game_type == 'REG') & (g.week == week)]
    out = {}
    for r in g.itertuples():
        if pd.isna(r.gameday) or pd.isna(r.gametime):
            continue
        t = pd.Timestamp(f'{r.gameday} {r.gametime}', tz='America/New_York').tz_convert('UTC').to_pydatetime()
        for side in (r.home_team, r.away_team):
            out[TO_SLEEPER.get(side, side)] = t
    return out


def counted_week(season):
    """Last fantasy week used by Redux. The NFL finale is always excluded."""
    return 16 if season <= 2020 else 17


def forecast_week(g):
    """Season and latest usable regular week, shared by MaxPF discovery and Redux.

    Future schedules, Jan 1, the league-year change and a Thursday opener do
    not advance either forecast. Retain the weekly half-final Sunday cutoff.
    """
    reg = g[g.game_type == 'REG']
    final = reg.home_score.notna() & reg.away_score.notna()
    groups = final.groupby([reg.season, reg.week])
    coverage = groups.mean()
    # A results-only feed might have just Thursday's row, apparently 100% final.
    ready = coverage[(coverage >= 0.5) & ((coverage.index.get_level_values('week') != 1)
                                         | (groups.sum() >= 8))]
    starts = [int(y) for y, week in ready.index if week == 1]
    if not starts:
        raise ValueError('No regular season with half of Week 1 final')
    season = max(starts)
    return season, int(ready.loc[season].index.max())
