"""Paired next-season forecasts. Run from MaxPF with python -m fit.roster_replay CACHE.

CACHE is a private directory outside this checkout for league and NFL inputs.
No season outcomes feed the player model, the rookie board or roster decisions.
"""
import argparse
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from fit import roster_history
from fit.draft_order import replay
from maxpf import nextseason as ns


def paired_players(L, slots, board, inputs, seed, me=None, own=None):
    """Keep even the never-used positions of each pick in both simulations.

    Changing the number of columns shifts all of the engine's random streams.
    Reuse the union of the two supports, setting absent positions to zero.
    """
    out = []
    for adjust in (False, True):
        league = replace(L, adjust_opponents=adjust)
        players, _, _ = ns.build(league, slots, board, seed=seed, inputs=inputs, me=me, own=own)
        out.append({p.pid: p for p in players})
    union = out[0] | out[1]
    return [[ps[k] if k in ps else replace(p, draws=np.zeros_like(p.draws), draft_level=None)
             for k, p in union.items()] for ps in out]


def forecasts(L, finish, board, inputs, sims, seed, **kwargs):
    slots = np.broadcast_to(finish, (sims, len(L.teams)))
    old, new = paired_players(L, slots, board, inputs, seed, **kwargs)
    if L.roster_limits is None:
        raise ValueError('Missing roster capacity')
    cuts = replace(L.roster_limits, free_waivers=True)
    for label, ps, limits in [('baseline', old, None), ('cuts', old, cuts),
                              ('roster', old, L.roster_limits), ('draft', new, None),
                              ('combined', new, L.roster_limits)]:
        if limits is None:
            # Use zero columns to preserve common draws. The old engine had
            # no streaming K or DEF. These positions have dedicated slots.
            ps = [replace(p, level=0.) if p.nfl_team == 'WAIVER' and p.pos in ('K', 'DEF') else p
                  for p in ps]
        yield label, ns.simulate_next(replace(L, roster_limits=limits), ps, sims, seed=seed, learn_starters=False)


def evaluate(res, outcomes):
    """Row per team. Positive bias is overprediction. Brier scores are lower-is-better."""
    actual = outcomes['maxpf']
    avg = res.maxpf.mean(0)
    lo, hi = np.percentile(res.maxpf, [10, 90], axis=0)
    picks = outcomes['slot']
    rows = pd.DataFrame(dict(err=avg - actual, pf_err=res.pf.mean(0) - outcomes['pf'],
                             covered=(lo <= actual) & (actual <= hi),
                             width=hi - lo, spread=avg.std(), actual_sd=actual.std(),
                             rank=pd.Series(avg).corr(pd.Series(actual), method='spearman'),
                             playoff_brier=(res.playoffs.mean(0) - outcomes['playoffs']) ** 2,
                             slot_mae=abs(res.slot.mean(0) - picks)))
    for k in (1, 3):
        # The playoff field is known before the title game. Even if its
        # specific picks are unsettled, none of those teams can pick top 3.
        target = np.where(outcomes['playoffs'], False, picks <= k)
        rows[f'top{k}_brier'] = ((res.slot <= k).mean(0) - target) ** 2
    return rows


def summarize(frame):
    summary = frame.groupby('variant', sort=False).mean(numeric_only=True)
    for key in ('err', 'pf_err'):
        summary[key.replace('err', 'rmse')] = np.sqrt(frame[key].pow(2).groupby(frame.variant).mean())
    return summary.round(4)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache', type=Path)
    ap.add_argument('--sims', type=int, default=2000)
    ap.add_argument('--seed', type=int, default=17)
    args = ap.parse_args()
    cache = roster_history.Cache(args.cache).root
    fp, mdd, _ = replay.download(cache)
    frames = []
    for fmt, year in roster_history.CASES:
        L, slots, actual = roster_history.load(fmt, year, cache)
        inputs = ns.next_inputs(L)
        if not inputs[0] or inputs[1]:
            raise ValueError(f'Check data availability: {inputs[1]}')
        board = replay.board(fp, mdd, year)
        for variant, res in forecasts(L, slots, board, inputs, args.sims, args.seed):
            tab = evaluate(res, actual).assign(variant=variant, case=f'{fmt}-{year}')
            frames.append(tab)
            print(fmt, year, variant, flush=True)
    frame = pd.concat(frames, ignore_index=True)
    for case, rows in frame.groupby('case'):
        print(case, summarize(rows).to_string(), sep='\n')
    print('2026', summarize(frame[frame.case.str.endswith('-2026')]).to_string(), sep='\n')
    print('All', summarize(frame).to_string(), sep='\n')


if __name__ == '__main__':
    main()
