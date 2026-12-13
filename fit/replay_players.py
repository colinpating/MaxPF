"""Where the league replay's MaxPF miss comes from: each rostered player's expected points over the weeks left (level,
Sleeper's next-game blend, chance of playing each week and the mean of the game-scatter table) against what they
scored, for the same checkpoints and rosters as fit/replay.py.

usage: python3 -I fit/replay_players.py <username> [weeks, e.g. 0,6]
       python3 -I fit/replay_players.py --report       (the tables again, from the saved file)
writes fit/replay/players.csv.gz and prints the gaps by position, tier and kind of player.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from replay import (AsOf, OUT, Sleeper, cached, chain_for, then_db, usage, lg, sc, table_mean)   # noqa: E402
from maxpf import model                                                                # noqa: E402
from maxpf.sim import _availability                                                    # noqa: E402


def played(st, pos):
    """A game played, as the fit and the app count one: a stat line (scoring.stat_line), not just a snap. K and DEF:
    Sleeper's games-played flag. (Before Dec 13 2026 this was Sleeper's flag for everyone, which counts special-teams
    snaps: 18% more games than the fit's count for QBs, RBs, WRs and TEs.)"""
    return bool(st) and (sc.stat_line(st) if pos in ('QB', 'RB', 'WR', 'TE') else sc.games(st) > 0)


def expected_points(Li, n=4000, seed=7):
    """(n_players, n_reg_weeks) expected points and chance of playing, for the regular-season weeks left."""
    rng = np.random.default_rng(seed)
    act = _availability(Li.players, Li.sim, rng, n).mean(0)               # (weeks, players)
    reg = [k for k, w in enumerate(Li.sim.weeks) if w in Li.sim.reg_weeks]
    act = act[reg]
    mean_q = np.array([table_mean(p.pos, p.tier) for p in Li.players])     # what the simulator's draws average
    wm = np.array([[(p.week_mult or {}).get(w, 1.0) for p in Li.players] for w in Li.sim.reg_weeks])
    lvl = np.array([p.level for p in Li.players])
    return (act * wm * lvl[None, :] * mean_q[None, :]).T, act.T


def main():
    if sys.argv[1] == '--report':
        report(pd.read_csv(os.path.join(OUT, 'players.csv.gz'), dtype={'pid': str}))
        return
    user = sys.argv[1]
    checks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [0, 6]
    base = Sleeper(fetch=cached)
    now = int(base.state().get('season') or 2026)
    chain = chain_for(base, user)
    done = sorted([L for L in chain if L.get('status') == 'complete'], key=lambda L: (L['name'], L['season']))
    db_now = base.players()
    matcher = usage.Matcher(usage.nfl_players())
    gsis = {pid: g for pid, p in db_now.items() if p.get('position') in ('QB', 'RB', 'WR', 'TE') and (g := matcher(pid, p))}
    rows = []
    for L in done:
        lid, S = L['league_id'], int(L['season'])
        for W in checks:
            db = then_db(db_now, S, W + 1, gsis, now)
            c = AsOf(lid, W, db)
            Li = lg.load(c, lid)
            exp, play = expected_points(Li)
            weeks = Li.sim.reg_weeks
            stats = {w: c.week_stats(S, w) for w in weeks}
            raw = {r['pid']: r for r in Li.raw}
            for j, p in enumerate(Li.players):
                got = [sc.league_points(stats[w].get(p.pid) or {}, Li.scoring) for w in weeks]
                gp = [played(stats[w].get(p.pid), p.pos) for w in weeks]
                r = raw.get(p.pid, {})
                rows.append({'league': L['name'], 'season': S, 'week': W, 'pid': p.pid, 'name': p.name, 'pos': p.pos,
                             'tier': p.tier, 'level': p.level, 'p_lost': p.p_lost, 'p_first': p.p_first, 'rel_sd': p.rel_sd, 'age': r.get('age'),
                             'yexp': r.get('yexp'), 'status': r.get('status'), 'nfl_team': p.nfl_team,
                             'exp_pts': float(exp[j].sum()), 'exp_games': float(play[j].sum()),
                             'pts': float(np.sum(got)), 'games': int(np.sum(gp)),
                             'ppg': float(np.sum(got) / max(np.sum(gp), 1))})
            print(L['name'], S, W, flush=True)
    D = pd.DataFrame(rows)
    D.to_csv(os.path.join(OUT, 'players.csv.gz'), index=False)
    pd.set_option('display.width', 200)
    report(D)


def report(D):
    pd.set_option('display.width', 200)
    D = D.copy()
    D['exp_ppg'] = np.where(D.exp_games > 0, D.exp_pts / D.exp_games.clip(lower=1e-9), D.level)
    D['kind'] = np.select([D.yexp.fillna(9) == 0, D.yexp.fillna(9) <= 2], ['rookie', 'yr 2-3'], 'vet')
    for W, g in D.groupby('week'):
        n_team = g.groupby(['league', 'season']).ngroups * 12
        print(f'\nCheckpoint {W}: per team, over the regular-season weeks left. Scored minus expected, split into games '
              '(games gap x expected points a game) and points a game (ppg gap x games played)')
        def row(x):
            games_part = ((x.games - x.exp_games) * x.exp_ppg).sum() / n_team
            total = (x.pts - x.exp_pts).sum() / n_team
            return pd.Series({'players': len(x), 'scored - exp': total, 'from games': games_part,
                              'from pts a game': total - games_part,
                              'games - exp (each)': (x.games - x.exp_games).mean()})
        print(row(g).round(2).to_string())
        print(g.groupby(['pos', 'tier']).apply(row).round(2).to_string())
        print(g[g.pos.isin(['QB', 'RB', 'WR', 'TE'])].groupby(['tier', 'kind']).apply(row).round(2).to_string())


if __name__ == '__main__':
    main()
