"""The two leagues at Week 17 of the year before a rookie draft.

Use a private cache outside the checkout. These are retrospective replays with
today's model coefficients. The veteran fits include seasons through 2025.
Team and experience are backdated from weekly nflverse rosters. Player IDs
and positional eligibility use today's directory. Only the outcomes object
uses the following season's results. Rookie draft accuracy is scored separately.
"""
from datetime import datetime, timezone
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from maxpf import league, schedule, sleeper, usage
from maxpf.desk_names import LEAGUES

CASES = [('1qb', 2024), ('1qb', 2025), ('1qb', 2026), ('sf', 2026)]
ROSTERS = 'https://github.com/nflverse/nflverse-data/releases/download/weekly_rosters/roster_weekly_{}.csv'


class Cache:
    def __init__(self, path):
        self.root = Path(path).expanduser().resolve()
        if self.root.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError('Keep the history cache outside MaxPF')
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)

    def file(self, url):
        key = (url.removeprefix(sleeper.BASE + '/').replace('/', '_') + '.json'
               if url.startswith(sleeper.BASE + '/') else url.split('/')[-1])
        path = self.root / key
        if not path.exists():
            for attempt in range(3):
                try:
                    response = requests.get(url, timeout=90)
                    response.raise_for_status()
                    if key.endswith('.json'):
                        response.json()
                    path.write_bytes(response.content)
                    break
                except (requests.RequestException, ValueError):
                    if attempt == 2:
                        raise
        return path.read_bytes()

    def get(self, path):
        return json.loads(self.file(sleeper.BASE + '/' + path))

    def games(self):
        return self.file(schedule.URL).decode()


def _rights(trades, year):
    """Follow inherited rights across league renewals. No rookie-year trades."""
    owner = {}
    for t in sorted(trades, key=lambda r: r['status_updated']):
        if t['type'] != 'trade' or t['status'] != 'complete':
            continue
        if datetime.fromtimestamp(t['status_updated'] / 1000, timezone.utc).year >= year:
            continue
        for p in t.get('draft_picks') or []:
            if int(p['season']) != year:
                continue
            key = (p['roster_id'], p['round'])
            if owner.get(key, key[0]) != p['previous_owner_id']:
                raise ValueError('Broken chain of traded rookie picks')
            owner[key] = p['owner_id']
    return [dict(season=year, roster_id=k, round=r, owner_id=v) for (k, r), v in owner.items()]


def _finish(rosters, bracket, *, include_playoff_results=True):
    """Official draft order from the source season, 5th picks before 6th."""
    playoff = {g[k] for g in bracket for k in ('t1', 't2') if g.get(k)}
    if len(playoff) != 6:
        raise ValueError('Incomplete playoff field')
    order = np.full(12, np.nan)
    other = [r for r in rosters if r['roster_id'] not in playoff]
    for i, t in enumerate(sorted(other, key=lambda r: (r['settings']['ppts'], r['settings']['ppts_decimal']))):
        order[t['roster_id'] - 1] = i + 1
    for g in bracket if include_playoff_results else ():
        place = g.get('p')
        if place in (5, 3, 1) and g.get('w') and g.get('l'):
            order[g['w'] - 1], order[g['l'] - 1] = (7, 8) if place == 5 else (13 - place, 12 - place)
    return np.array([i in playoff for i in range(1, 13)]), order


def _vintage(db, cache, season):
    """Sleeper's player directory updates in place. Backdate team and experience."""
    roster = pd.read_csv(io.BytesIO(cache.file(ROSTERS.format(season))), dtype={'sleeper_id': str},
                         usecols=['sleeper_id', 'gsis_id', 'years_exp', 'week', 'team'])
    roster = roster.loc[roster.week == 17]
    by_id = {r.sleeper_id: r for r in roster.itertuples() if pd.notna(r.sleeper_id)}
    by_gsis = {r.gsis_id: r for r in roster.itertuples() if pd.notna(r.gsis_id)}
    matcher = usage.Matcher(usage.nfl_players(fetch=cache.file))
    for pid, p in db.items():
        p.update(injury_status=None, age=None, years_exp=None)
        if p.get('position') == 'DEF':
            continue
        r = by_id.get(pid) or by_gsis.get(matcher(pid, p))
        p['team'] = None
        if r:
            p['team'] = schedule.TO_SLEEPER.get(r.team, r.team)
            if pd.notna(r.years_exp):
                p['years_exp'] = int(r.years_exp)
            if pd.notna(r.gsis_id):
                p['gsis_id'] = r.gsis_id


def _rosters(cache, cfg):
    rows = sorted(cache.get('league/' + cfg['league_id'] + '/rosters'), key=lambda t: t['roster_id'])
    if [r['roster_id'] for r in rows] != list(range(1, 13)):
        raise ValueError('Unexpected roster IDs')
    return rows


def _check(check, season, mups, rosters, slots, db):
    if check.Gap.abs().max() <= .011:
        return
    # One 2024 backfill discrepancy: Hill's 37.52-point Week 11 as QB
    # instead of TE exactly explains the 11.44 difference. Check the size
    # and location, but leave the model and the official score untouched.
    if season == 2024 and '4381' in db:
        qb = {**db, '4381': dict(db['4381'], position='QB')}
        ids = {i: i - 1 for i in range(1, 13)}

        def week(players):
            return league.rebuild_check(rosters, list(ids), {11: mups[11]}, players, slots, 14, ids)[1][11]

        gap = np.subtract(week(db), week(qb))
        if np.isclose(gap.sum(), 11.44) and np.allclose(gap, check.Gap, atol=.011):
            return
    raise ValueError('Weekly MaxPF differs from Sleeper')


def _base(cache, history, year):
    source = history[year - 1]
    lid = source['league_id']
    path = 'league/' + lid
    trades = [tx for y, cfg in history.items() if y < year for w in range(19)
              for tx in cache.get(f"league/{cfg['league_id']}/transactions/{w}") or []]
    rights = _rights(trades, year)
    rosters = _rosters(cache, source)
    weekly = {m['roster_id']: m['players'] for m in cache.get(path + '/matchups/17')}
    if len(weekly) != 12 or len(set().union(*weekly.values())) != sum(map(len, weekly.values())):
        raise ValueError('Invalid end of season player lists')
    for row in rosters:
        # The frozen matchup includes IR and taxi. The offseason roster can differ.
        players = weekly[row['roster_id']]
        taxi = [pid for pid in row.get('taxi') or [] if pid in players]
        row.update(players=players, reserve=[], taxi=taxi, metadata={})
    _, slots = _finish(rosters, cache.get(path + '/winners_bracket'))
    if sorted(slots) != list(range(1, 13)):
        raise ValueError('Source season unfinished')
    db = cache.get('players/nfl')
    _vintage(db, cache, year - 1)

    def fetch(url):
        k = url.removeprefix(sleeper.BASE + '/')
        if k == 'players/nfl':
            return db
        if k == path + '/rosters':
            return rosters
        if k == path + '/traded_picks':
            return rights
        if k == path + '/users' or k == path + '/matchups/18':
            return []
        if k == 'state/nfl' or k.startswith('projections/'):
            return {}
        return cache.get(k)

    L = league.load(sleeper.Sleeper(fetch=fetch), lid, fetch_csv=cache.games, fetch_bytes=cache.file)
    if L.last_scored != 17 or L.live_week or L.reg_end != 14 or L.draft_rounds != 5:
        raise ValueError('Unexpected season cutoff or draft structure')
    _check(L.check, year - 1, {11: cache.get(path + '/matchups/11')}, rosters, L.slots, db)
    L.sim.fifth_winner_first = True
    if L.roster_limits is None:
        raise ValueError('League loader omitted next-season roster limits')
    return L, slots.astype(int)


def _outcomes(cache, history, year):
    target = history[year]
    path = 'league/' + target['league_id']
    rosters = _rosters(cache, target)
    prev = _rosters(cache, history[year - 1])
    if [p['owner_id'] for p in rosters] != [p['owner_id'] for p in prev]:
        raise ValueError('Rosters changed hands')
    # Week 14 only for 2026. The playoff field and non-playoff picks
    # are known. Exclude all playoff finishes from this evaluation.
    field, order = _finish(rosters, cache.get(path + '/winners_bracket'), include_playoff_results=year < 2026)
    db = cache.get('players/nfl')
    slots = league.parse_slots(target['roster_positions'])
    mups = {w: cache.get(f'{path}/matchups/{w}') for w in range(1, 15)}
    rid = {i: i - 1 for i in range(1, 13)}
    check, _ = league.rebuild_check(rosters, list(rid), mups, db, slots, 14, rid)
    _check(check, year, mups, rosters, slots, db)
    delta = (league.forecast_scoring(target).get('bonus_rec_te', 0)
             - target['scoring_settings'].get('bonus_rec_te', 0))
    official = np.zeros(12)
    adjustment = np.zeros(12)
    for w, games in mups.items():
        receptions = cache.get(f'stats/nfl/regular/{year}/{w}') if delta else {}
        if sorted(g['roster_id'] for g in games) != list(rid):
            raise ValueError('Missing regular-season games')
        for game in games:
            i = game['roster_id'] - 1
            official[i] += game['points']
            for pid in game['players_points']:
                if delta and league.player_info(pid, db)[0] == 'TE':
                    adj = delta * receptions.get(pid, {}).get('rec', 0)
                    game['players_points'][pid] += adj
                    if pid in game['starters']:
                        adjustment[i] += adj
    if not np.allclose(official, [r['settings']['fpts'] + r['settings']['fpts_decimal'] / 100 for r in rosters]):
        raise ValueError('Starter points differ from Sleeper')
    # Re-optimize only when scoring changes. Playoff entry and picks stay official.
    maxpf = check['Sleeper Max PF'].to_numpy()
    if delta:
        _, weeks = league.rebuild_check(rosters, list(rid), mups, db, slots, 14, rid)
        maxpf = np.sum(list(weeks.values()), axis=0)
    return dict(maxpf=maxpf, pf=official + adjustment, playoffs=field, slot=order)


def load(fmt, year, cache='/tmp/desk-history'):
    """Return league inputs, source finish slots and target outcomes in roster order."""
    if (fmt, year) not in CASES:
        raise ValueError('No matched previous and target season')
    cache = Cache(cache)
    lid, = [key for key, value in LEAGUES.items() if value == fmt]
    history = {}
    while lid:
        cfg = cache.get('league/' + lid)
        history[int(cfg['season'])] = cfg
        lid = cfg.get('previous_league_id')
    source, target = history[year - 1], history[year]
    if (source['roster_positions'] != target['roster_positions']
            or league.forecast_scoring(source) != league.forecast_scoring(target)):
        raise ValueError('Forecast settings changed between seasons')
    L, slots = _base(cache, history, year)
    return L, slots, _outcomes(cache, history, year)
