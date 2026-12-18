"""Download the nflverse files the fitting scripts use (weekly player stats, players, schedules, injury reports, weekly
rosters, snap counts, OverTheCap's contracts as nflverse keeps them, and ffopportunity's usage-based expected points).

Files already there are kept; --fresh downloads again the ones that change during a season (the players, schedule and
contracts files and the last season's weekly files). --scheduled takes the season from the schedule and
refreshes the preceding season too with --fresh, so the first run of the new season gets final stats.

usage: python3 -I fit/download.py <data_dir> [first_season] [last_season | --scheduled] [--fresh]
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


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    fresh = '--fresh' in sys.argv
    out = args[0]
    first = int(args[1]) if len(args) > 1 else 2012
    last = int(args[2]) if len(args) > 2 else 2026
    os.makedirs(out, exist_ok=True)
    get(f'{REL}/players/players.parquet', f'{out}/players.parquet', fresh)
    get(f'{REL}/schedules/games.parquet', f'{out}/sched.parquet', fresh)
    if '--scheduled' in sys.argv:
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from fit.ktc.nflweek import current
        last = current(out).season
    get(f'{REL}/contracts/historical_contracts.parquet', f'{out}/contracts.parquet', fresh)
    for y in range(first, last + 1):
        now = fresh and (y == last or ('--scheduled' in sys.argv and y == last - 1))
        get(f'{REL}/stats_player/stats_player_week_{y}.parquet', f'{out}/stats_player_week_{y}.parquet', now)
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


if __name__ == '__main__':
    main()
