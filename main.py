"""MaxPF draft-order projector, command line.

  python main.py --league-id 1234567890
  python main.py --username myname --sims 10000

Teams that miss the playoffs pick first by regular-season MaxPF, lowest first; playoff teams pick after them by
playoff finish. Banked weeks come from Sleeper; the rest of the season is simulated.
"""
import argparse
import sys

import pandas as pd

from maxpf import league as lg
from maxpf.report import summary, slot_table
from maxpf.sim import simulate
from maxpf.sleeper import Sleeper


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument('--league-id')
    src.add_argument('--username')
    ap.add_argument('--sims', type=int, default=5000)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--csv', help='write the pick-odds table here')
    a = ap.parse_args()
    c = Sleeper()
    lid = a.league_id
    if a.username:
        season = int(c.state().get('season') or 2026)
        u = c.user(a.username)
        leagues = c.user_leagues(u.get('user_id'), season) if u else []
        if not leagues:
            sys.exit(f'No {season} leagues for {a.username}.')
        for i, x in enumerate(leagues):
            print(f'[{i + 1}] {x.get("name")} ({x["league_id"]})')
        lid = leagues[0]['league_id'] if len(leagues) == 1 else leagues[int(input('League number: ')) - 1]['league_id']
    L = lg.load(c, lid, progress=lambda m: print('...', m))
    res = simulate(L.players, L.teams, L.slots, L.sim, n_sims=a.sims, seed=a.seed)
    pd.set_option('display.width', 200)
    print(f'\n{L.name}: {L.season + 1} rookie draft. Banked through week {L.last_scored}; {a.sims:,} simulated seasons.')
    for n in L.notes:
        print('note:', n)
    S = summary(L, res)
    print(S.to_string(index=False))
    print('\nChance of each pick:')
    print(slot_table(L, res).round(2).to_string(index=False))
    print('\nRebuilt MaxPF vs Sleeper (completed weeks):')
    print(L.check.to_string(index=False))
    if a.csv:
        S.to_csv(a.csv, index=False)


if __name__ == '__main__':
    main()
