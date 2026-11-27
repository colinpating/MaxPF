"""Download the nflverse files the fitting scripts use (weekly player stats, players, schedules, injury reports, and
ffopportunity's usage-based expected points).

usage: python3 -I fit/download.py <data_dir> [first_season] [last_season]
"""
import os, sys, urllib.request

REL = 'https://github.com/nflverse/nflverse-data/releases/download'
EP = 'https://github.com/ffverse/ffopportunity/releases/download/latest-data'


def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return
    with urllib.request.urlopen(url, timeout=120) as r, open(path, 'wb') as f:
        f.write(r.read())
    print('got', os.path.basename(path))


def main():
    out = sys.argv[1]
    first = int(sys.argv[2]) if len(sys.argv) > 2 else 2012
    last = int(sys.argv[3]) if len(sys.argv) > 3 else 2026
    os.makedirs(out, exist_ok=True)
    get(f'{REL}/players/players.parquet', f'{out}/players.parquet')
    get(f'{REL}/schedules/games.parquet', f'{out}/sched.parquet')
    for y in range(first, last + 1):
        get(f'{REL}/stats_player/stats_player_week_{y}.parquet', f'{out}/stats_player_week_{y}.parquet')
        get(f'{EP}/ep_weekly_{y}.parquet', f'{out}/ep_weekly_{y}.parquet')
        try:
            get(f'{REL}/injuries/injuries_{y}.parquet', f'{out}/injuries_{y}.parquet')
        except Exception as e:  # the current season's file can lag
            print('no injuries file for', y, e)


if __name__ == '__main__':
    main()
