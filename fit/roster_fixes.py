"""Paired scoring diagnostics on the four real league seasons. No changes to publication.

Run python -m fit.roster_fixes CACHE --sims 2000 --seed 17.
"""
import argparse
from dataclasses import replace
from functools import partial
from math import comb
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from fit import roster_history as history
from fit.draft_order import replay
from fit.roster_replay import evaluate, paired_players, summarize
from maxpf import lineup, model, nextseason as ns, scoring

# One fixed group per position across formats, selected before scoring.
TOP = dict(QB=24, RB=36, WR=36, TE=18)


def expected_games(p):
    miss = p.miss if p.miss is not None else model.availability(p.pos, p.tier)['miss_after_play']
    return 13 * (1 - p.p_lost) * model.season_share(p.pos, p.tier, miss, games=13)


def returning(ps):
    return [p for p in ps if p.draws is None and p.nfl_team != 'WAIVER' and p.pos in TOP]


def leaders(ps):
    out = set()
    veterans = returning(ps)
    for pos, count in TOP.items():
        group = sorted((p for p in veterans if p.pos == pos), key=lambda p: -p.level * expected_games(p))
        out.update(p.pid for p in group[:count])
    return out


def adjust(ps, top, *, rb=1., games=1.):
    """Keep rates and attendance as distinct interventions. Freeze tier, exits and first game."""
    def change(p):
        if p.pid not in top:
            return p
        new = p
        if rb != 1. and p.pos == 'RB':
            new = replace(p, level=p.level * rb)
        if games != 1. and p.miss is not None:
            share = model.season_share(p.pos, p.tier, p.miss)
            miss = model.miss_rate_for(p.pos, p.tier, min(.995, share * games))
            new = replace(new, miss=min(miss, p.miss))
        return new
    return [change(p) for p in ps]


def position_effects(slots, players, simulated, actual):
    """Split the winter gap, averaging the cost of each replacement over every position order.

    Mix actual and simulated weeks, then optimize again. A back can displace
    a receiver in a flex spot. Crediting both their totals would miss that.
    """
    owners = sorted({p.owner for p in players})
    total = np.zeros(16)
    for owner in owners:
        pos = {q: [j for j, p in enumerate(players) if p.owner == owner and p.pos == q]
               for q in lineup.CORE}
        vectors = lineup.count_vectors(slots, {q: len(ix) for q, ix in pos.items()})
        pre = [(lineup.prefix(simulated[..., ids]), lineup.prefix(actual[..., ids])) for ids in pos.values()]
        for mask in range(16):
            src = [pair[(mask >> i) & 1] for i, pair in enumerate(pre)]
            best = np.maximum.reduce([sum(a[..., k] for a, k in zip(src, v)) for v in vectors])
            total[mask] += best.sum(-1).mean() / len(owners)
    effect = {}
    for i, q in enumerate(lineup.CORE):
        bit = 1 << i
        effect[q] = sum((total[m | bit] - total[m]) / (4 * comb(3, m.bit_count()))
                        for m in range(16) if not m & bit)
    np.testing.assert_allclose(sum(effect.values()), total[-1] - total[0], atol=1e-5)
    return total[0], total[-1], pd.Series(effect)


def winter_audit(cache, L, old, new, n, seed):
    """SF only. Partition the miss before any cutdown. Never use future games to rank players."""
    if not L.format.get('superflex') or L.reg_end != 14:
        raise ValueError('Expected Super Dynasty')
    limitless = replace(L, roster_limits=None)
    veterans = returning(old)
    top = leaders(new)

    def no_wire(players):
        return [replace(p, level=0.) if p.nfl_team == 'WAIVER' else p for p in players]

    def average(league, players, winter=False):
        return ns.simulate_next(league, players, n, seed, without_rookies=winter, learn_starters=False).maxpf.mean()

    # Reuse the simulation's read-only capture hook just for this diagnostic.
    captured = []
    with patch.object(ns, 'simulate', partial(ns.simulate, capture=captured)):
        winter = average(limitless, no_wire(old), True)
    means = {'winter': winter,
             'winter + old draft': average(limitless, no_wire(old)),
             'old with waivers': average(limitless, old),
             'revised without waivers': average(L, no_wire(new)),
             'revised with waivers': average(L, new)}
    stats = [cache.get(f'stats/nfl/regular/{L.season + 1}/{w}') for w in range(1, 15)]
    actual = np.array([[scoring.league_points(week.get(p.pid), L.scoring)
                        for p in veterans] for week in stats])
    games = np.array([sum(scoring.stat_line(week.get(p.pid)) for week in stats) for p in veterans])
    columns = {p.pid: i for i, p in enumerate(old)}
    idx = [columns[p.pid] for p in veterans]
    simulated = np.concatenate([s[:, :14, idx] for s, _, _ in captured])
    base, means['actual winter'], effects = position_effects(L.slots, veterans, simulated, actual)
    np.testing.assert_allclose(base, winter, atol=.001)
    annual = pd.DataFrame({'pos': [p.pos for p in veterans], 'top': [p.pid in top for p in veterans],
                           'actual': actual.sum(0), 'at_actual_games': games * [p.level for p in veterans],
                           'forecast': [p.level * expected_games(p) for p in veterans]})
    return pd.Series(means), annual.groupby(['pos', 'top']).sum() / len(L.teams), effects


def variants(L, old, new):
    """Without changing the random stream, isolate each intervention."""
    unlimited = replace(L, roster_limits=None)
    baseline = [replace(p, level=0.) if p.nfl_team == 'WAIVER' and p.pos in model.SOLO else p for p in old]
    top = leaders(new)
    yield 'baseline', unlimited, baseline, False
    yield 'baseline_learn', unlimited, baseline, True
    yield 'draft', L, new, False
    yield 'learn', L, new, True
    yield 'games', L, adjust(new, top, games=1.04), False
    yield 'rb5', L, adjust(new, top, rb=1.05), False
    yield 'rb10', L, adjust(new, top, rb=1.10), False
    yield 'learn_games', L, adjust(new, top, games=1.04), True
    yield 'learn_rb5', L, adjust(new, top, rb=1.05), True
    yield 'both_learn', L, adjust(new, top, rb=1.05, games=1.04), True


def check(L, slots, board, inputs, outcomes, n, seed):
    old, new = paired_players(L, np.broadcast_to(slots, (n, 12)), board, inputs, seed)
    for label, league, players, learn in variants(L, old, new):
        res = ns.simulate_next(league, players, n, seed, learn_starters=learn)
        if label in ('baseline', 'draft'):
            fixed = res.maxpf
        if label in ('baseline_learn', 'learn'):
            np.testing.assert_array_equal(fixed, res.maxpf)
        tab = evaluate(res, outcomes)
        tab['league_sd'] = res.maxpf.mean(1).std()
        tab['league_pct'] = (res.maxpf.mean(1) <= outcomes['maxpf'].mean()).mean()
        tab['realized_sd'] = res.maxpf.std(1).mean()
        tab['champion'] = (res.place == 1).mean(0)
        yield tab.assign(variant=label)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache', type=Path)
    ap.add_argument('--sims', type=int, default=2000)
    ap.add_argument('--seed', type=int, default=17)
    ap.add_argument('--winter', action='store_true', help='Only the Super Dynasty winter decomposition')
    a = ap.parse_args()
    root = history.Cache(a.cache).root
    fp, mdd, _ = replay.download(root)
    frames = []
    for fmt, year in history.CASES:
        if a.winter and fmt != 'sf':
            continue
        L, slots, outcomes = history.load(fmt, year, root)
        inputs = ns.next_inputs(L)
        if not inputs[0] or inputs[1]:
            raise ValueError(f'Check data availability: {inputs[1]}')
        board = replay.board(fp, mdd, year)
        if a.winter:
            old, new = paired_players(L, np.broadcast_to(slots, (a.sims, 12)), board, inputs, a.seed)
            totals, players, effects = winter_audit(history.Cache(root), L, old, new, a.sims, a.seed)
            print(totals.round(2), players.round(2), 'Winter MaxPF difference by position', effects.round(2), sep='\n')
            return
        for tab in check(L, slots, board, inputs, outcomes, a.sims, a.seed):
            frames.append(tab.assign(case=f'{fmt}-{year}'))
            print(fmt, year, tab.variant.iloc[0], flush=True)
    frame = pd.concat(frames, ignore_index=True)
    frame.to_csv(root / f'fixes-{a.seed}.csv', index=False)
    for case, rows in frame.groupby('case'):
        print(case, summarize(rows).to_string(), sep='\n')
    print('All', summarize(frame).to_string(), sep='\n')


if __name__ == '__main__':
    main()
