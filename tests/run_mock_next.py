"""End-to-end check of next season on a mock league (tests/make_mock_league.py), no network: the new next-season inputs
(maxpf/nextmodel.py) against the preseason form alone, player by player and team by team.

usage: python3 -I tests/run_mock_next.py <mock_dir> <league_id> <data_dir> [n_sims]
  data_dir: copies of the downloads by file name (games.csv, players.csv, stats_player_week_<y>.csv, ep_weekly_<y>.csv,
            historical_contracts.parquet)
"""
import json, os, sys, time
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
sys.path.insert(0, ROOT)
from maxpf.sleeper import Sleeper, BASE
from maxpf import league as lg, nextseason as ns, model
from maxpf.sim import simulate

MOCK, LID, DATA = sys.argv[1:4]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 2000


def fetch(url):
    path = os.path.join(MOCK, url.replace(BASE, '').strip('/').replace('/', '_') + '.json')
    if not os.path.exists(path):
        return {} if 'stats' in url or url.endswith('players/nfl') else []
    with open(path) as f:
        return json.load(f)


L = lg.load(Sleeper(fetch), LID, fetch_csv=lambda: open(os.path.join(DATA, 'games.csv')).read(), progress=lambda m: None,
            fetch_bytes=lambda url: open(os.path.join(DATA, os.path.basename(url)), 'rb').read())
res = simulate(L.players, L.teams, L.slots, L.sim, n_sims=N, seed=1)
t0 = time.time()
new, info_new, note_new = ns.build(L, res.slot, None, seed=1)
t1 = time.time()
real = ns.next_inputs
ns.next_inputs = lambda L: ({}, [])
old, info_old, _ = ns.build(L, res.slot, None, seed=1)
ns.next_inputs = real
print(f'{L.name}, week {L.last_scored}: next-season inputs in {t1 - t0:.1f}s. Note: {note_new}')
I = info_new.merge(info_old[['Team', 'Player', 'Level next', 'Gone next season', 'Games next']], on=['Team', 'Player'], suffixes=('', ' before'))
I['change'] = I['Level next'] - I['Level next before']
core = I[I.Pos.isin(['QB', 'RB', 'WR', 'TE'])]
print('\nlevel next, new over before, by position (median, 10-90%):')
for p, g in core.groupby('Pos'):
    r = g['Level next'] / g['Level next before']
    print(f'  {p}: {r.median():.3f} ({r.quantile(.1):.2f}-{r.quantile(.9):.2f}); games next {g["Games next"].mean():.1f} '
          f'(before {g["Games next before"].mean():.1f}); gone {g["Gone next season"].mean():.3f} (before {g["Gone next season before"].mean():.3f})')
cols = ['Player', 'Pos', 'Age next', 'Level now', 'Level next before', 'Level next', 'Gone next season before', 'Gone next season',
        'Games next before', 'Games next']
print('\nbiggest moves up:'); print(core.sort_values('change', ascending=False)[cols].head(12).to_string(index=False))
print('\nbiggest moves down:'); print(core.sort_values('change')[cols].head(12).to_string(index=False))
print('\ntop 25 by level next:'); print(core.sort_values('Level next', ascending=False)[cols].head(25).to_string(index=False))
rn = ns.simulate_next(L, new, N, seed=1)
ro = ns.simulate_next(L, old, N, seed=1)
S = pd.DataFrame({'team': [t.name for t in L.teams], 'maxpf before': ro.maxpf.mean(0).round(0), 'maxpf new': rn.maxpf.mean(0).round(0),
                  'exp pick before': ro.slot.mean(0).round(2), 'exp pick new': rn.slot.mean(0).round(2)})
print('\nteams next season:'); print(S.sort_values('maxpf new').to_string(index=False))
print('rank correlation of projected MaxPF, new vs before:', round(S['maxpf before'].rank().corr(S['maxpf new'].rank()), 3))
