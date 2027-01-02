"""One prior-winter player forecast per season, shared across anonymous peer leagues.

The selected home league supplies the rules only. As in roster_history, historical NFL
teams and experience come from Week 17, eligibility from the player directory,
and the veteran model has seen training labels through 2025.
"""
from maxpf import league, nextseason, sleeper
from maxpf.desk_names import LEAGUES

from fit.roster_history import _vintage


def template(cache, year, fmt='sf'):
    """Return an empty league, nextseason.build inputs and a player lookup.

    Assign owners and taxi flags from the peer's winter snapshot and remove
    its rostered players from L.fa_raw. The production free agent pool can
    include empty Sleeper entries. For a recent-activity sensitivity, require
    a Week 17 team, a game this season or a game in the previous season.
    """
    season = year - 1
    ref, = [k for k, key in LEAGUES.items() if key == fmt]
    rules = cache.get('league/' + ref)
    cfg = dict(name='Super Dynasty' if fmt == 'sf' else 'Die Nasty',
               season=str(season), roster_positions=rules['roster_positions'],
               scoring_settings=rules['scoring_settings'], settings=dict(rules['settings'], last_scored_leg=17))
    db = cache.get('players/nfl')
    _vintage(db, cache, season)
    # Have the engine build its normal player histories for the entire
    # directory. No managers, transactions, draft results or scores required.
    positions = nextseason.CORE + (('K', 'DEF') if fmt == '1qb' else ())
    roster = [pid for pid, p in db.items() if league.fantasy_position(p) in positions]

    def fetch(url):
        path = url.removeprefix(sleeper.BASE + '/')
        if path == 'players/nfl':
            return db
        if path == 'league/peer':
            return cfg
        if path == 'league/peer/rosters':
            return [dict(roster_id=i + 1, players=roster[i::12]) for i in range(12)]
        if path.startswith('league/peer/'):
            return []
        if path == 'state/nfl' or path.startswith('projections/'):
            return {}
        if path.startswith('stats/nfl/regular/'):
            _, _, _, y, *week = path.split('/')
            if int(y) < season or (int(y) == season and week and int(week[0]) <= 17):
                return cache.get(path)
        raise ValueError('Unexpected input for the historical forecast')

    L = league.load(sleeper.Sleeper(fetch=fetch), 'peer', fetch_csv=cache.games, fetch_bytes=cache.file)
    if L.last_scored != 17 or L.reg_end != 14 or L.live_week or L.format['superflex'] != (fmt == 'sf'):
        raise ValueError('Unexpected winter or lineup settings')
    inputs = nextseason.next_inputs(L)
    if not inputs[0] or inputs[1]:
        raise ValueError(f'Check historical data availability: {inputs[1]}')
    rows = {x['pid']: dict(x, owner=-1) for x in L.raw}
    # Match league.load's free agent pool before applying league-specific ownership.
    past = cache.get(f'stats/nfl/regular/{season - 1}')
    L.fa_raw = [x for pid, x in rows.items() if x['pos'] in nextseason.CORE and (x['n'] or pid in past)]
    L.raw, L.players, L.table = [], [], L.table.iloc[:0].copy()
    L.fetch = L.fetch_csv = None
    return L, inputs, rows
