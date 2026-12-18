"""MaxPF draft-order projector, command line.

  python main.py --league-id 1234567890
  python main.py --username myname --sims 10000

Teams that miss the playoffs pick first by regular-season MaxPF, lowest first; playoff teams pick after them by
playoff finish. Banked weeks come from Sleeper; the rest of the season is simulated.
"""
import argparse
import sys

import pandas as pd

import os

from maxpf import league as lg, schedule
from maxpf import nextseason as ns
from maxpf.report import playoff_scenarios, scenario_lines, summary, slot_table, weekly_table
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
    ap.add_argument('--next', action='store_true', help='also project next season and the draft after it')
    ap.add_argument('--fifth-loser-first', action='store_true',
                    help="the 5th-place game's loser picks before its winner (default: the winner picks first)")
    a = ap.parse_args()
    c = Sleeper()
    lid = a.league_id
    if a.username:
        season, _ = schedule.forecast_week(schedule.games())
        u = c.user(a.username)
        leagues = c.user_leagues(u.get('user_id'), season) if u else []
        if not leagues:
            sys.exit(f'No {season} leagues for {a.username}.')
        for i, x in enumerate(leagues):
            print(f'[{i + 1}] {x.get("name")} ({x["league_id"]})')
        lid = leagues[0]['league_id'] if len(leagues) == 1 else leagues[int(input('League number: ')) - 1]['league_id']
    L = lg.load(c, lid, progress=lambda m: print('...', m))
    L.sim.fifth_winner_first = not a.fifth_loser_first
    res = simulate(L.players, L.teams, L.slots, L.sim, n_sims=a.sims, seed=a.seed)
    pd.set_option('display.width', 200)
    print(f'\n{L.name}: {L.season + 1} rookie draft. Banked through week {L.last_scored}; {a.sims:,} simulated seasons.')
    for n in L.notes:
        print('note:', n)
    S = summary(L, res)
    print(S.to_string(index=False))
    print('\nChance of each pick:')
    print(slot_table(L, res).round(2).to_string(index=False))
    wt = weekly_table(L, res)
    print('\nMaxPF by week (weeks played rebuilt from Sleeper\'s player points; "(proj)" = average simulated week):')
    print(wt.to_string(index=False))
    if L.sim.reg_weeks:
        sc = playoff_scenarios(L, res)
        print('\nPlayoff scenarios (each way a team\'s own games can go: its playoff chance, how often; under each, the other '
              'games that move it most; ties go to points for):')
        for t in sorted(sc['teams'], key=lambda i: -sc['teams'][i]['p']):
            print(f"{L.teams[t].name}: playoffs {sc['teams'][t]['p']:.0%}")
            print('\n'.join('  ' + x for x in scenario_lines(L, sc, t)))
    print('\nRebuilt MaxPF vs Sleeper (completed weeks):')
    print(L.check.to_string(index=False))
    if a.csv:
        S.to_csv(a.csv, index=False)
    if a.next:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', f'rookies_{L.season + 1}.csv')
        board = pd.read_csv(path) if os.path.exists(path) else None
        players, info, note = ns.build(L, res.slot, board, seed=a.seed)
        rn = ns.simulate_next(L, players, a.sims, seed=a.seed)
        nr = ns.simulate_next(L, players, a.sims, seed=a.seed, without_rookies=True) if board is not None else None
        print(f'\nNext season ({L.season + 1}) and the {L.season + 2} draft. {note or "No rookie board: rookies left out."}')
        print(ns.summary_next(L, rn, res, nr).to_string(index=False))


if __name__ == '__main__':
    main()
