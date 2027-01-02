"""Score one forecast without reading any labels. See README for the frozen control."""
from dataclasses import replace

import numpy as np
import pandas as pd


def build(engine, L, order, inputs, board, n, seed, **kwargs):
    """Hold even unused draft columns fixed across different rookie models.

    The player IDs are round, original team and position. Without padding, one
    extra simulated TE shifts the random draws for every player and team.
    """
    slots = np.broadcast_to(order, (n, len(order))) if order.ndim == 1 else order
    players, _, _ = engine.build(L, slots, board, seed=seed, inputs=inputs, **kwargs)
    by_id = {p.pid: p for p in players if p.draft_level is not None}
    if not by_id:
        return players
    result = [p for p in players if p.draft_level is None and p.nfl_team != 'WAIVER']
    rounds = max(p.rookie_round for p in by_id.values())
    zero = np.zeros(n, dtype=np.float32)
    for rd in range(1, rounds + 1):
        for orig in range(len(L.teams)):
            prefix = f'pick{L.season + 1}.{rd}.{orig}.'
            for pos in engine.CORE:
                pid = prefix + pos
                if pid in by_id:
                    result.append(by_id[pid])
                else:
                    owner = L.picks.get((L.season + 1, rd, orig), orig)
                    result.append(engine.Player(pid, 'Unused', pos, f'ROOKIE.{rd}.{orig}', owner,
                                                0., 0., 0, 0., draws=zero, rookie_round=rd))
    return result + [p for p in players if p.nfl_team == 'WAIVER']


def output(res):
    lo, hi = np.percentile(res.maxpf, [10, 90], axis=0)
    return pd.DataFrame(dict(pred=res.maxpf.mean(0), pf=res.pf.mean(0), lo=lo, hi=hi,
                             sigma=res.maxpf.std(0), spread=res.maxpf.std(1).mean(),
                             p_playoffs=res.playoffs.mean(0), p_top1=(res.slot == 1).mean(0),
                             p_top3=(res.slot <= 3).mean(0), p_title=(res.place == 1).mean(0)))


def run(engine, L, players, n, seed, batches, *, paired=False, uncapped=False):
    if uncapped:
        L = replace(L, roster_limits=None)
        players = [replace(p, level=0.) if p.nfl_team == 'WAIVER' and p.pos in ('K', 'DEF')
                   else p for p in players]
    opts = dict(n_sims=n, seed=seed, batches=batches, learn_starters=not uncapped)
    res = engine.simulate_next(L, players, **opts)
    out = output(res)
    if paired:
        no = engine.simulate_next(L, players, without_rookies=True, **opts)
        out['pred_base'] = no.maxpf.mean(0)
        out['pf_base'] = no.pf.mean(0)
        out['pred_draft'] = out.pred - out.pred_base
        out['pf_draft'] = out.pf - out.pf_base
    return out
