"""Paired QB-WR scoring test on mock 12-team leagues after week six.

python -I fit/receiver_replay.py /path/to/nflw --draws 1500 --seeds 11 29 47
Expects nflverse stats_player_week_YEAR.csv. The preselected weights use
2018-22 scoring errors only. All other inputs and RNG streams stay paired.
"""
import argparse
from dataclasses import replace
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from maxpf import model, sim
from maxpf.lineup import parse_slots, count_vectors, best_and_started

POOL = {'QB': 16., 'RB': 9., 'WR': 9., 'TE': 6.}
CUT = 6
N = 12


def data(path, year):
    d = pd.read_csv(path / f'stats_player_week_{year}.csv')
    d = d[(d.season_type == 'REG') & d.position.isin(POOL) & (d.week <= 17)].copy()
    if d.duplicated(['player_id', 'week']).any() or not (d.season == year).all():
        raise ValueError('Expected a single season and one row per player-week')
    d['score'] = d.fantasy_points_ppr - .5 * d.receptions.fillna(0.)
    if set(d.week) != set(range(1, 18)) or not np.isfinite(d.score).all():
        raise ValueError('Incomplete game data')
    return d.sort_values('week')


def pool(early):
    """Only the first six weeks determine team, player pool, level and starting order."""
    if early.week.max() > CUT:
        raise ValueError('Future stat lines in pool')
    players = []
    for pid, g in early.groupby('player_id'):
        pos = g.position.iloc[-1]
        games = [(w, y, None) for w, y in zip(g.week, g.score)]
        lvl, sd = model.inseason_level(pos, POOL[pos], .35, games, use_x=False)
        lvl = max(.1, lvl)
        tier = model.tier_of(pos, lvl, POOL[pos])
        first, run = model.first_game(None, pos, tier)
        players.append(sim.Player(pid, pid, pos, g.team.iloc[-1], 0, lvl, sd, tier, first, run))
    return players


def draft(players, sf, seed):
    rng = np.random.default_rng(seed)
    roster = []
    # Randomized serpentine rounds within each position. At each position every
    # fantasy team has equal depth, including an additional QB in superflex.
    for pos, rounds in [('QB', 3 if sf else 2), ('RB', 6), ('WR', 7), ('TE', 3)]:
        ranked = sorted((p for p in players if p.pos == pos),
                        key=lambda p: -p.level * np.exp(rng.normal(0, .10)))
        if len(ranked) < rounds * N:
            raise ValueError(f'Insufficient {pos} players')
        owners = rng.permutation(N)
        for i, p in enumerate(ranked[:rounds*N]):
            owner = owners[i % N if (i // N) % 2 == 0 else N - 1 - i % N]
            roster.append(replace(p, owner=int(owner)))
    return roster


def schedule(seed):
    teams = list(np.random.default_rng(seed).permutation(N))
    out = {}
    for w in range(1, 15):
        out[w] = list(zip(teams[:N//2], teams[::-1][:N//2]))
        teams = teams[:1] + teams[-1:] + teams[1:-1]
    return out


def observed(roster, slots, d):
    # The same lineup rule as the engine, with actual active stat lines.
    scores = d.pivot(index='week', columns='player_id', values='score')
    mx, started = np.zeros((1, 17, N)), np.zeros((1, 17, N))
    for owner in range(N):
        ps = [p for p in roster if p.owner == owner]
        pos = {k: np.array([j for j, p in enumerate(ps) if p.pos == k]) for k in POOL}
        combos = count_vectors(slots, {k: len(v) for k, v in pos.items()})
        a = scores.reindex(index=range(1, 18), columns=[p.pid for p in ps]).to_numpy()
        ex = np.isfinite(a) * np.array([p.level for p in ps])
        m, st = best_and_started(np.nan_to_num(a), ex, pos, slots, combos)
        mx[0, :, owner], started[0, :, owner] = m, st
    return mx, started


def fixture(d, players, sf, seed):
    roster = draft(players, sf, seed)
    slots = parse_slots(['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX']
                        + (['FLEX', 'SUPER_FLEX'] if sf else []))
    mx, st = observed(roster, slots, d)
    sched = schedule(seed + 7919)
    # The NFL calendar is known in advance. Only the presence of a team game
    # enters the forecast. Future player usage and points are scoring data only.
    byes = {t: set(range(1, 18)) - set(g.week) for t, g in d.groupby('team')}
    season = sim.Season(list(range(1, 18)), list(range(1, 15)), sched, byes,
                        6, [[15], [16], [17]], pool=POOL, swing_sd=model.season_swing(CUT))
    teams = [sim.Team(i, str(i)) for i in range(N)]
    truth = sim._finish(teams, season, mx, st, {w: w - 1 for w in season.weeks}, 1)
    for i, t in enumerate(teams):
        t.banked_maxpf = mx[0, :CUT, i].sum()
        t.pf = st[0, :CUT, i].sum()
    for w in range(1, CUT + 1):
        for i, j in sched[w]:
            a, b = st[0, w - 1, [i, j]]
            teams[i].wins += int(a > b)
            teams[j].wins += int(b > a)
            teams[i].ties += int(a == b)
            teams[j].ties += int(a == b)
    season = replace(season, weeks=season.weeks[CUT:], reg_weeks=season.reg_weeks[CUT:])
    return roster, teams, slots, season, truth


def scores(r, truth):
    p = r.slot_probs()
    assert np.allclose(p.sum(axis=1), 1) and (np.sort(r.slot, axis=1) == np.arange(1, N+1)).all()
    bis = lambda a, y: np.mean((a.mean(0) - y[0])**2)
    error = r.maxpf.mean(0) - truth.maxpf[0]
    lo, hi = np.percentile(r.maxpf, [10, 90], axis=0)
    obs = truth.maxpf[0]
    return dict(rps=np.mean((np.cumsum(p, axis=1)[:, :-1] -
                             (truth.slot[0, :, None] <= np.arange(1, N)))**2),
                top3=bis(r.slot <= 3, truth.slot <= 3), playoff=bis(r.playoffs, truth.playoffs),
                title=bis(r.place == 1, truth.place == 1), mae=np.abs(error).mean(), bias=error.mean(),
                coverage=np.mean((lo <= obs) & (obs <= hi)),
                interval=np.mean(hi-lo + 10*np.maximum(0, np.maximum(lo-obs, obs-hi))))


def main(args):
    records = []
    for year in [2023, 2024, 2025]:
        d = data(args.path, year)
        early = pool(d[d.week <= CUT])
        for sf in (False, True):
            for league in range(args.leagues):
                ps, teams, slots, season, truth = fixture(d, early, sf, 100*year + league)
                for seed in args.seeds:
                    for arm, weights in [('base', ()), ('linked', (.34, .30))]:
                        r = sim.simulate(ps, teams, slots, replace(season, qb_wr=weights),
                                         n_sims=args.draws, seed=seed)
                        records.append(dict(year=year, sf=sf, league=league, seed=seed, arm=arm,
                                            **scores(r, truth)))
    out = pd.DataFrame(records).set_index(['year', 'sf', 'league', 'seed', 'arm'])
    delta = out.xs('linked', level='arm') - out.xs('base', level='arm')
    print(out.groupby(level='arm').mean().T.round(7))
    for key in ('year', 'sf', 'seed'):
        print(delta.groupby(level=key).mean()[['rps', 'top3', 'playoff', 'title', 'mae']].round(7))
    if args.output:
        out.to_csv(args.output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('--draws', type=int, default=1500)
    parser.add_argument('--leagues', type=int, default=3)
    parser.add_argument('--seeds', nargs='+', type=int, default=[11, 29, 47])
    parser.add_argument('--output', type=Path)
    main(parser.parse_args())
