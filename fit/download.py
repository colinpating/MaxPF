"""Download the nflverse files the fitting scripts use (weekly player stats, players, schedules, injury reports, weekly
rosters, snap counts, OverTheCap's contracts as nflverse keeps them, and ffopportunity's usage-based expected points).

Files already there are kept; --fresh downloads again the ones that change during a season (the players, schedule and
contracts files and the last season's weekly files), as the trade check's weekly refresh does (fit/ktc/refresh.sh).

The schedule file names the wrong starting quarterback in some games (33 in 2024, 14 through Week 15 of 2026). real_starters corrects
our copy, because the young quarterback forecast and the review flags count starts from it.

usage: python3 -I fit/download.py <data_dir> [first_season] [last_season] [--fresh] [--qb-history] [--skip-ep]
"""
import os, sys, urllib.request

REL = 'https://github.com/nflverse/nflverse-data/releases/download'
EP = 'https://github.com/ffverse/ffopportunity/releases/download/latest-data'


def get(url, path, fresh=False):
    if not fresh and os.path.exists(path) and os.path.getsize(path) > 1000:
        return
    tmp = path + '.part'
    with urllib.request.urlopen(url, timeout=120) as r, open(tmp, 'wb') as f:
        f.write(r.read())
    os.replace(tmp, path)
    print('got', os.path.basename(path))


def real_starters(out):
    """Where the listed starter threw no pass, name the teammate who threw the most. A starter who threw one and left stays."""
    import pandas as pd
    path = f'{out}/sched.parquet'
    games, changed = pd.read_parquet(path), []
    for y in games.season.unique():
        stats = f'{out}/stats_player_week_{y}.parquet'
        if not os.path.exists(stats):
            continue
        d = pd.read_parquet(stats, columns=['player_id', 'player_display_name', 'team', 'week', 'season_type', 'attempts'])
        d = d[(d.season_type == 'REG') & (d.attempts > 0)].sort_values('attempts')
        threw = set(zip(d.team, d.week, d.player_id))
        most = d.groupby(['team', 'week'])[['player_id', 'player_display_name']].last()
        played = games[(games.season == y) & (games.game_type == 'REG') & games.home_score.notna()]
        for side in ('home', 'away'):
            for i, team, week, listed in played[[f'{side}_team', 'week', f'{side}_qb_id']].itertuples():
                if (team, week) in most.index and (team, week, listed) not in threw:
                    who, name = most.loc[(team, week)]
                    changed.append((int(y), int(week), team, games.at[i, f'{side}_qb_name'], name))
                    games.loc[i, [f'{side}_qb_id', f'{side}_qb_name']] = who, name
    if changed:
        games.to_parquet(path + '.part', index=False)
        os.replace(path + '.part', path)
        print('listed starters corrected:', len(changed), changed[-3:])
    return changed


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    fresh = '--fresh' in sys.argv
    out = args[0]
    first = int(args[1]) if len(args) > 1 else 2012
    last = int(args[2]) if len(args) > 2 else 2026
    os.makedirs(out, exist_ok=True)
    get(f'{REL}/players/players.parquet', f'{out}/players.parquet', fresh)
    get(f'{REL}/schedules/games.parquet', f'{out}/sched.parquet', fresh)
    get(f'{REL}/contracts/historical_contracts.parquet', f'{out}/contracts.parquet', fresh)
    if '--qb-history' in sys.argv:
        for y in range(1999, first):
            get(f'{REL}/stats_player/stats_player_week_{y}.parquet', f'{out}/stats_player_week_{y}.parquet')
    for y in range(first, last + 1):
        now = fresh and y == last
        get(f'{REL}/stats_player/stats_player_week_{y}.parquet', f'{out}/stats_player_week_{y}.parquet', now)
        if '--skip-ep' not in sys.argv:
            get(f'{EP}/ep_weekly_{y}.parquet', f'{out}/ep_weekly_{y}.parquet', now)
        # weekly NFL rosters with each player's status (active, reserve lists, practice squad): who started the season
        # healthy, for the chance of a whole season lost (Dec 12, 2026)
        get(f'{REL}/weekly_rosters/roster_weekly_{y}.parquet', f'{out}/roster_weekly_{y}.parquet', now)
        try:
            get(f'{REL}/injuries/injuries_{y}.parquet', f'{out}/injuries_{y}.parquet', now)
        except Exception as e:  # the current season's file can lag
            print('no injuries file for', y, e)
        try:   # Pro Football Reference's snap counts, by pfr_id (the trade check's snap shares; Dec 2, 2026)
            get(f'{REL}/snap_counts/snap_counts_{y}.parquet', f'{out}/snap_counts_{y}.parquet', now)
        except Exception as e:
            print('no snap counts file for', y, e)
    real_starters(out)


if __name__ == '__main__':
    main()
