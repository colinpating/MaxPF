"""One schedule cut per refresh. NFL completion and the five-year window move separately."""

from dataclasses import dataclass
from functools import lru_cache
import json
import os
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from maxpf.schedule import forecast_week

RAW = os.environ.get('RAW', '/tmp/nfl/raw')


def counted_week(season):
    return 16 if season <= 2020 else 17


@dataclass(frozen=True)
class Cut:
    season: int
    week: int
    games: int
    complete: bool

    @property
    def through(self):
        return self.season if self.complete else self.season - 1

    @property
    def years(self):
        return list(range(self.season + 1, self.season + 6))


def from_schedule(schedule):
    season, latest = forecast_week(schedule)
    reg = schedule[(schedule.season == season) & (schedule.game_type == 'REG')]
    end = counted_week(season)
    week = min(latest, end)
    done = reg.home_score.notna() & reg.away_score.notna()
    # The last NFL week is a completion signal only. Never train on its fantasy lines.
    # 32 teams, one bye each. The canceled BUF-CIN game is absent from 2022.
    expected = 16 * end - (season == 2022)
    complete = (
        reg.game_id.nunique() == len(reg) == expected
        and set(reg.week) == set(range(1, end + 2))
        and bool(done.all())
        and len(reg[reg.week == end + 1]) == 16
    )
    played = reg[(reg.week <= week) & done]
    return Cut(season, week, games_played(played), complete)


def games_played(s):
    return int(pd.concat([s.home_team, s.away_team]).value_counts().median())


@lru_cache
def current(raw=RAW):
    return from_schedule(pd.read_parquet(f'{raw}/sched.parquet'))


def week_now(raw=RAW, season=None):
    if season is None:
        cut = current(raw)
    else:
        s = pd.read_parquet(f'{raw}/sched.parquet')
        cut = from_schedule(s[s.season == season])
    return cut.week, cut.games


def poss_at(week, raw=RAW, season=None):
    s = pd.read_parquet(f'{raw}/sched.parquet')
    season = season or current(raw).season
    return games_played(s[(s.season == season) & (s.game_type == 'REG') & (s.week <= week)])


def check_stats(cut, raw=RAW):
    """Never turn a lagging box score into a season of absences."""
    s = pd.read_parquet(f'{raw}/sched.parquet')
    s = s[(s.season == cut.season) & (s.game_type == 'REG') & (s.week <= cut.week)]
    if not cut.complete:
        s = s[s.home_score.notna() & s.away_score.notna()]
    lines = pd.read_parquet(
        f'{raw}/stats_player_week_{cut.season}.parquet',
        columns=['game_id', 'team', 'season_type', 'season', 'week'],
    )
    lines = lines[(lines.season == cut.season) & (lines.season_type == 'REG') & (lines.week <= cut.week)]
    aliases = {'OAK': 'LV', 'SD': 'LAC', 'STL': 'LA'}
    observed = set(zip(lines.game_id, lines.team.replace(aliases)))
    missing = [
        (g, team)
        for side in ('home_team', 'away_team')
        for g, team in zip(s.game_id, s[side])
        if (g, aliases.get(team, team)) not in observed
    ]
    if missing:
        raise ValueError(f'Incomplete player stats for {cut.season}, missing {missing[:4]}')


def check_snapshot(snapshot, cut):
    leagues = snapshot['leagues']
    if len(leagues) != 2 or any(l.get('error') or l.get('next', {}).get('error') for l in leagues):
        raise ValueError('Expected two successful MaxPF league simulations')
    for league in leagues:
        if league['season'] != cut.season:
            raise ValueError(f"MaxPF season {league['season']} differs from NFL season {cut.season}")
        if league['updated'] != snapshot['generated']:
            raise ValueError('MaxPF roster dates differ from the snapshot')
        if cut.complete and league['last_scored'] < cut.week:
            raise ValueError('MaxPF snapshot predates the fantasy finale')
        if {p['season'] for p in league['pick_owners']} != set(cut.years[:2]):
            raise ValueError('MaxPF draft seasons do not match the projection window')
        if not league['next'].get('rows') or not league['next'].get('probs'):
            raise ValueError('Missing next-season simulation')


if __name__ == '__main__':
    cut = current()
    if len(sys.argv) > 1:
        check_stats(cut)
        check_snapshot(json.loads(Path(sys.argv[1]).read_text()), cut)
    print(cut)
