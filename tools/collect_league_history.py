"""Download the history of a Sleeper user's leagues: every season the league has existed (following previous_league_id),
each week's rosters and starters with their points, and every transaction (waiver and free-agent adds and drops, trades).

Written Dec 8, 2026 (Colin, on the replays' waiver pickups: "Cant you sim who actually is available based on roster size
or go back historical rosters and pick ups?") to measure how good the players his leagues' managers actually pick up and
start are, against who was available, so the replays (fit/calibrate_levels.py, CL_WAIVERS) can use that. Sleeper isn't
reachable from a Claude session, so the "Collect league history" GitHub workflow runs this and keeps the files on the
repo's data-league branch.

usage: python3 -I tools/collect_league_history.py <username> <out_dir> [season]
writes leagues.csv, weeks.csv.gz (league_id, season, week, roster_id, player_id, starter, points) and transactions.csv.gz
(league_id, season, week, transaction_id, type, status, created, roster_id, player_id, action, waiver_bid)
"""
import csv
import gzip
import os
import sys
import time

import requests

BASE = 'https://api.sleeper.app/v1'


def get(path):
    for attempt in range(5):
        try:
            r = requests.get(f'{BASE}/{path}', timeout=60, headers={'User-Agent': 'MaxPF/2.0'})
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError):
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f'failed: {path}')


def main():
    user, out = sys.argv[1], sys.argv[2]
    season = int(sys.argv[3]) if len(sys.argv) > 3 else int(get('state/nfl')['league_season'])
    os.makedirs(out, exist_ok=True)
    uid = get(f'user/{user}')['user_id']
    todo = [lg['league_id'] for lg in get(f'user/{uid}/leagues/nfl/{season}') or []]
    seen, leagues = set(), []
    while todo:
        lid = todo.pop()
        if not lid or lid in seen or lid == '0':
            continue
        seen.add(lid)
        L = get(f'league/{lid}')
        if not L:
            continue
        leagues.append(L)
        if L.get('previous_league_id'):
            todo.append(L['previous_league_id'])
    with open(os.path.join(out, 'leagues.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['league_id', 'season', 'name', 'status', 'total_rosters', 'roster_positions', 'waiver_type', 'waiver_budget',
                    'playoff_week_start', 'rec', 'bonus_rec_te', 'previous_league_id'])
        for L in leagues:
            st, sc = L.get('settings') or {}, L.get('scoring_settings') or {}
            w.writerow([L['league_id'], L.get('season'), L.get('name'), L.get('status'), L.get('total_rosters'),
                        ' '.join(L.get('roster_positions') or []), st.get('waiver_type'), st.get('waiver_budget'),
                        st.get('playoff_week_start'), sc.get('rec'), sc.get('bonus_rec_te'), L.get('previous_league_id')])
    nw = nt = 0
    with gzip.open(os.path.join(out, 'weeks.csv.gz'), 'wt', newline='') as fw, gzip.open(os.path.join(out, 'transactions.csv.gz'), 'wt', newline='') as ft:
        ww, wt = csv.writer(fw), csv.writer(ft)
        ww.writerow(['league_id', 'season', 'week', 'roster_id', 'player_id', 'starter', 'points'])
        wt.writerow(['league_id', 'season', 'week', 'transaction_id', 'type', 'status', 'created', 'roster_id', 'player_id', 'action', 'waiver_bid'])
        for L in leagues:
            lid, yr = L['league_id'], L.get('season')
            for wk in range(1, 19):
                for m in get(f'league/{lid}/matchups/{wk}') or []:
                    pp, starters = m.get('players_points') or {}, set(m.get('starters') or [])
                    for pid in m.get('players') or []:
                        ww.writerow([lid, yr, wk, m.get('roster_id'), pid, int(pid in starters), pp.get(pid)])
                        nw += 1
                for t in get(f'league/{lid}/transactions/{wk}') or []:
                    bid = (t.get('settings') or {}).get('waiver_bid')
                    for action, d in (('add', t.get('adds') or {}), ('drop', t.get('drops') or {})):
                        for pid, rid in d.items():
                            wt.writerow([lid, yr, wk, t.get('transaction_id'), t.get('type'), t.get('status'), t.get('created'),
                                         rid, pid, action, bid])
                            nt += 1
    print(f'{len(leagues)} league-seasons ({", ".join(sorted({str(L.get("name")) + " " + str(L.get("season")) for L in leagues}))}); '
          f'{nw} player-weeks, {nt} transaction rows')


if __name__ == '__main__':
    main()
