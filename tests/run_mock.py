"""End-to-end run on a mock league from tests/make_mock_league.py (no network).

usage: python3 -I tests/run_mock.py <mock_dir> <league_id> <nfl_games_csv> [n_sims] [usage_dir]
"""
import json, os, sys, time
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
sys.path.insert(0, ROOT)
from maxpf.sleeper import Sleeper, BASE
from maxpf import league as lg
from maxpf.sim import simulate
from maxpf.report import summary

MOCK, LID, GAMES = sys.argv[1:4]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 3000
USAGE = sys.argv[5] if len(sys.argv) > 5 else None


def fetch(url):
    path = os.path.join(MOCK, url.replace(BASE, '').strip('/').replace('/', '_') + '.json')
    if not os.path.exists(path):
        return {} if 'stats' in url or url.endswith('players/nfl') else []
    with open(path) as f:
        return json.load(f)


t0 = time.time()
L = lg.load(Sleeper(fetch), LID, fetch_csv=lambda: open(GAMES).read(), progress=lambda m: None,
            fetch_bytes=(lambda url: open(os.path.join(USAGE, os.path.basename(url)), 'rb').read()) if USAGE else None)
t1 = time.time()
res = simulate(L.players, L.teams, L.slots, L.sim, n_sims=N, seed=1)
t2 = time.time()
print(f'{L.name}: {len(L.players)} players, slots {L.slots.label()}, banked through week {L.last_scored}, '
      f'simulating weeks {L.sim.weeks}; load {t1 - t0:.1f}s, sim {t2 - t1:.1f}s')
for n in L.notes:
    print('note:', n)
print(L.check.to_string(index=False))
print(summary(L, res).to_string(index=False))
