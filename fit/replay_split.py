"""Where a team's MaxPF miss comes from in the league replay: the players' projections, or how the engine adds players
up into a team. Same league-seasons, checkpoints and rosters as fit/replay.py; the same simulator, run six ways:

  A   as projected (the replay's forecast)
  A0  as projected, with each game-scatter table rescaled so the simulator draws a mean of exactly 1 (see below)
  G0  real games: each player plays exactly the weeks he really played; level as projected; tables as A0
  P   real points a game: each player's level is what he really averaged in the regular-season weeks left (no level
      uncertainty, no Sleeper blend); games as projected
  GP  real games and real points a game: only the week-to-week scatter is drawn
  R   real weekly points: every player scores what he really scored each week (no draw at all)

R adds the roster up exactly as Sleeper does (it equals the replay's kept-roster MaxPF), so
  A - real MaxPF = table mean                     (A - A0: the scatter tables are 201 quantiles from the smallest to
                                                   the largest game; drawn by straight lines between them, the top
                                                   step reaches the single biggest game on record, so the draws
                                                   average above 1 for deep-bench players, 2-6%)
                 + games + points a game          (player projections: A0 - GP, split between the two by averaging the
                                                   orders A0->G0->GP and A0->P->GP)
                 + scatter                        (GP - R: the simulated week-to-week scatter and the best-lineup max
                                                   against the one real season; per team mostly luck, on average a
                                                   check that the aggregation isn't biased)
                 + moves                          (R - real: trades and pickups after the checkpoint)
GP's levels are averages of the same season's points, so the scatter it draws on top counts some of that season's
luck twice; that part (`cond`, measured inside the model by conditioning()) is moved from scatter to points a game.
Pick odds: the slot log score of each run against the real slot by the league rule; R's single outcome is scored as
the share of teams it puts in their real slot.

usage: python3 -I fit/replay_split.py <username> [n_sims] [weeks, e.g. 0,4,6,9,11,13]
writes fit/replay/split.csv.gz and prints the tables (python3 -I fit/replay_split.py --report: again from the file)
"""
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from replay import (AsOf, OUT, Sleeper, cached, chain_for, then_db, usage, lg, sc, outcome,   # noqa: E402
                    roster_maxpf, table_mean)
import maxpf.sim as simmod                                                                  # noqa: E402
from maxpf import model                                                                     # noqa: E402
from maxpf.sim import Player                                                                # noqa: E402
from replay_players import played                                                           # noqa: E402

RUNS = ('A', 'A0', 'G0', 'P', 'GP', 'R')
_table, _scat = model.noise_table, model.scatter_table


def unit_table(pos, tier):
    q = np.asarray(_table(pos, tier), float)
    return q / model.drawn_mean(q)                                     # table_mean(), on the unpatched table


def unit_scatter(pos, ratio):
    q = np.asarray(_scat(pos, ratio), float)
    return q / model.drawn_mean(q)


def real_season(c, Li):
    """(weeks, players) real points and played flags for every simulated week."""
    pts = np.zeros((len(Li.sim.weeks), len(Li.players)))
    play = np.zeros_like(pts, bool)
    for k, w in enumerate(Li.sim.weeks):
        st = c.week_stats(Li.season, w)
        for i, p in enumerate(Li.players):
            x = st.get(p.pid) or {}
            pts[k, i] = sc.league_points(x, Li.scoring)
            play[k, i] = played(x, p.pos) or (p.pos in ('K', 'DEF') and bool(x) and p.nfl_team != '')
    return pts, play


def run(Li, players, act=None, n=2000, unit=False):
    """simulate() with the availability draw replaced by the real played flags when act is given, and with scatter
    tables of mean 1 when unit."""
    orig = simmod._availability
    if act is not None:
        simmod._availability = lambda pl, season, rng, m: np.broadcast_to(act, (m,) + act.shape).copy()
    if unit:
        model.noise_table, model.scatter_table = unit_table, unit_scatter
    try:
        return simmod.simulate(players, Li.teams, Li.slots, Li.sim, n_sims=n, seed=1)
    finally:
        simmod._availability = orig
        model.noise_table, model.scatter_table = _table, _scat


def variants(Li, pts, play, n):
    reg = [k for k, w in enumerate(Li.sim.weeks) if w in Li.sim.reg_weeks]
    out = {'A': run(Li, Li.players, n=n), 'A0': run(Li, Li.players, n=n, unit=True),
           'G0': run(Li, Li.players, play, n=n, unit=True)}
    real_lvl = []
    for i, p in enumerate(Li.players):
        g = play[reg, i].sum()
        rows = reg if g else [k for k in range(len(Li.sim.weeks))]
        g = max(play[rows, i].sum(), 1)
        ppg = float(pts[rows, i].sum() / g)
        tier = model.tier_of(p.pos, ppg, Li.M.get(p.pos))     # the scatter table his real average would get
        # games stay as projected: the availability chain keeps the tier it had (avail_tier), only the scatter moves
        real_lvl.append(Player(**{**p.__dict__, 'level': ppg / table_mean(p.pos, tier), 'tier': tier, 'rel_sd': 0.0,
                                  'week_mult': None, 'draws': None,
                                  'avail_tier': p.tier if p.avail_tier is None else p.avail_tier}))
    out['P'] = run(Li, real_lvl, n=n)
    out['GP'] = run(Li, real_lvl, play, n=n)
    out['R'] = run(Li, fixed_at(Li.players, pts, Li.sim.weeks), play, n=10)
    return out, real_lvl


def fixed_at(players, pts, weeks):
    return [Player(**{**p.__dict__, 'fixed': {w: float(pts[k, i]) for k, w in enumerate(weeks)}}) for i, p in enumerate(players)]


def conditioning(Li, real_lvl, play, k_draws=24, n=400, seed=11):
    """How far above a season's MaxPF the GP run lands by construction, per team: its levels are averages of that same
    season's points, so the scatter it draws on top counts some of the season's spread twice (a bench player's average
    over two games already holds those games' luck). Measured inside the model: seasons drawn from the real games and
    real averages with the scatter tables, each run through GP with its own averages, against its own MaxPF."""
    rng = np.random.default_rng(seed)
    W = len(Li.sim.weeks)
    reg = [k for k, w in enumerate(Li.sim.weeks) if w in Li.sim.reg_weeks]
    lvl = np.array([p.level for p in real_lvl])
    mq = np.array([table_mean(p.pos, p.tier) for p in real_lvl])
    gaps = []
    for _ in range(k_draws):
        y = lvl[None, :] * simmod._scatter(real_lvl, rng, (1, W, len(real_lvl)), Li.sim.pool)[0] * play
        R = run(Li, fixed_at(real_lvl, y, Li.sim.weeks), play, n=10).maxpf.mean(0)
        syn = []
        for i, p in enumerate(real_lvl):
            g = play[reg, i].sum()
            rows = reg if g else list(range(W))
            g = max(play[rows, i].sum(), 1)
            syn.append(Player(**{**p.__dict__, 'level': float(y[rows, i].sum() / g / mq[i])}))
        gaps.append(run(Li, syn, play, n=n).maxpf.mean(0) - R)
    return np.mean(gaps, 0)


def main():
    if sys.argv[1] == '--report':
        report(pd.read_csv(os.path.join(OUT, 'split.csv.gz')))
        return
    user = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    checks = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else [0, 4, 6, 9, 11, 13]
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
        o = outcome(base, L)
        for W in checks:
            t0 = time.time()
            db = then_db(db_now, S, W + 1, gsis, now)
            c = AsOf(lid, W, db)
            Li = lg.load(c, lid)
            pts, play = real_season(c, Li)
            res, real_lvl = variants(Li, pts, play, n)
            cond = conditioning(Li, real_lvl, play)
            kept = roster_maxpf(c, Li, [w for w in range(W + 1, Li.reg_end + 1)])
            for i, t in enumerate(Li.teams):
                r = {'league': L['name'], 'season': S, 'week': W, 'team': o['names'][i], 'real': float(o['maxpf'][i]),
                     'kept': float(t.banked_maxpf + kept[i]), 'slot_real': int(o['slot'][i]), 'cond': float(cond[i])}
                for k, x in res.items():
                    r['maxpf_' + k] = float(x.maxpf[:, i].mean())
                    r['p_slot_' + k] = float((x.slot[:, i] == o['slot'][i]).mean())
                rows.append(r)
            print(f"{L['name']} {S} week {W}: {time.time() - t0:.0f}s", flush=True)
    D = pd.DataFrame(rows)
    os.makedirs(OUT, exist_ok=True)
    D.to_csv(os.path.join(OUT, 'split.csv.gz'), index=False)
    report(D)


def report(D):
    D = D.copy()
    D['table'] = D.maxpf_A - D.maxpf_A0
    D['games'] = ((D.maxpf_A0 - D.maxpf_G0) + (D.maxpf_P - D.maxpf_GP)) / 2
    # P and GP sit `cond` above the season by construction (conditioning()): moved from scatter back to points a game
    D['ppg'] = ((D.maxpf_A0 - D.maxpf_P) + (D.maxpf_G0 - D.maxpf_GP)) / 2 + D.cond
    D['players'] = D.maxpf_A0 - D.maxpf_GP + D.cond
    D['scatter'] = D.maxpf_GP - D.maxpf_R - D.cond
    D['moves'] = D.maxpf_R - D.real
    D['total'] = D.maxpf_A - D.real
    D['check'] = D.maxpf_R - D.kept
    parts = ['total', 'table', 'players', 'games', 'ppg', 'scatter', 'moves']
    pd.set_option('display.width', 220)
    g = D.groupby('week')
    print('MaxPF, projected minus real, per team (points). Bias = mean; RMS = root mean square over the 48 team-seasons')
    print(pd.concat({'bias': g[parts].mean(), 'RMS': g[parts].apply(lambda x: np.sqrt((x ** 2).mean()))}, axis=1).round(1).to_string())
    print(f"\ncheck, R against the replay's kept-roster MaxPF: largest gap {D.check.abs().max():.3f}")
    print('GP above its own season by construction (moved from scatter to points a game), mean per team: '
          + ', '.join(f'week {w} {v:.1f}' for w, v in g.cond.mean().items()))
    lg_ = lambda c: np.log(np.clip(D[c], 1e-3, 1))
    sc_ = pd.DataFrame({k: lg_('p_slot_' + k) for k in ('A', 'A0', 'G0', 'P', 'GP')}).groupby(D.week).mean()
    sc_['R: share in real slot'] = (D.p_slot_R > 0.5).groupby(D.week).mean()
    print('\nDraft slot, log score of the real slot (blind -2.48), by run:')
    print(sc_.round(3).to_string())


if __name__ == '__main__':
    main()
