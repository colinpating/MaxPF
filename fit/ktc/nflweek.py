"""How far into the 2026 season the data goes, from nflverse's schedule (fit/download.py's sched.parquet).

week_now(): the latest regular-season week (1-17, the fantasy season) with at least half its games final, so a run
after Sunday's games and before Monday night's counts that week (as the page did on Nov 30: week 12, 15 of 16 games
in); and the games a team had played by then, the median over the 32 teams (11 through week 12: most had had their
bye). dynasty_title.py cuts 2026, and every past base season, at that week; the page says which week it is.
"""
import pandas as pd

RAW = '/tmp/nfl/raw'


def week_now(raw=RAW, season=2026):
    s = pd.read_parquet(f'{raw}/sched.parquet', columns=['season', 'game_type', 'week', 'home_team', 'away_team', 'home_score'])
    s = s[(s.season == season) & (s.game_type == 'REG') & (s.week <= 17)]
    g = s.groupby('week').home_score.apply(lambda v: v.notna().mean())
    done = g[g >= 0.5]
    if done.empty:
        raise SystemExit(f'no {season} regular-season week has finished yet')
    week = int(done.index.max())
    d = s[(s.week <= week) & s.home_score.notna()]
    poss = int(pd.concat([d.home_team, d.away_team]).value_counts().median())
    return week, poss


def poss_at(week, raw=RAW, season=2026):
    """Games a team has on 2026's schedule through `week`, the median over the 32 teams (11 through week 12, 16 through
    week 17: every bye has passed), for dynasty_title.py --week=N."""
    s = pd.read_parquet(f'{raw}/sched.parquet', columns=['season', 'game_type', 'week', 'home_team', 'away_team'])
    s = s[(s.season == season) & (s.game_type == 'REG') & (s.week <= week)]
    return int(pd.concat([s.home_team, s.away_team]).value_counts().median())


if __name__ == '__main__':
    print(week_now())
