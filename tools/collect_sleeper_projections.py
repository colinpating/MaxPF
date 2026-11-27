"""Download Sleeper's weekly player projections for past seasons into one CSV, so they can be tested against what
really happened (fit/README.md). Sleeper still serves past weeks' projections; run this where Sleeper is reachable
(the "Collect Sleeper projections" GitHub workflow does, and keeps the file on the repo's data branch).

usage: python3 -I tools/collect_sleeper_projections.py <out.csv.gz> <first_season> <last_season> [last_week]

Also writes sleeper_players.csv.gz next to it (Sleeper id, GSIS and ESPN ids, name, birth date, position, team), for
matching Sleeper players to nflverse.
"""
import os
import csv
import gzip
import sys
import time

import requests

BASE = 'https://api.sleeper.app/v1'
POS = ('QB', 'RB', 'WR', 'TE', 'K', 'DEF')
KEEP = ['gp', 'pts_half_ppr', 'pts_ppr', 'pts_std', 'pass_att', 'pass_cmp', 'pass_yd', 'pass_td', 'pass_int', 'pass_2pt',
        'pass_fd', 'rush_att', 'rush_yd', 'rush_td', 'rush_2pt', 'rush_fd', 'rec_tgt', 'rec', 'rec_yd', 'rec_td', 'rec_2pt',
        'rec_fd', 'fum_lost', 'bonus_rec_te', 'bonus_rec_rb', 'bonus_rec_wr']


def get(url):
    for attempt in range(4):
        try:
            r = requests.get(url, timeout=60, headers={'User-Agent': 'MaxPF/2.0'})
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError):
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f'failed: {url}')


def main():
    out, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    last_week = int(sys.argv[4]) if len(sys.argv) > 4 else 18
    players = get(f'{BASE}/players/nfl')
    with gzip.open(os.path.join(os.path.dirname(os.path.abspath(out)), 'sleeper_players.csv.gz'), 'wt', newline='') as f:
        w = csv.writer(f)
        w.writerow(['player_id', 'gsis_id', 'espn_id', 'full_name', 'birth_date', 'position', 'team', 'years_exp'])
        for pid, p in players.items():
            if p.get('position') in POS:
                w.writerow([pid, str(p.get('gsis_id') or '').strip(), p.get('espn_id') or '', p.get('full_name') or '',
                            p.get('birth_date') or '', p.get('position'), p.get('team') or '', p.get('years_exp') if p.get('years_exp') is not None else ''])
    n = 0
    with gzip.open(out, 'wt', newline='') as f:
        w = csv.writer(f)
        w.writerow(['season', 'week', 'player_id', 'gsis_id', 'position', 'team', 'opponent'] + KEEP)
        for y in range(first, last + 1):
            for wk in range(1, last_week + 1):
                data = get(f'{BASE}/projections/nfl/regular/{y}/{wk}') or {}
                rows = 0
                for pid, st in data.items():
                    if not isinstance(st, dict):
                        continue
                    stats = st.get('stats', st)                       # older and newer response shapes
                    p = players.get(pid) or {}
                    pos = p.get('position') or ('DEF' if pid.isalpha() else '')
                    if pos not in POS:
                        continue
                    w.writerow([y, wk, pid, str(p.get('gsis_id') or '').strip(), pos, st.get('team') or p.get('team') or '',
                                st.get('opponent') or ''] + [stats.get(k, '') for k in KEEP])
                    rows += 1
                n += rows
                print(y, wk, rows, flush=True)
                time.sleep(0.3)
    print('rows', n)


if __name__ == '__main__':
    main()
