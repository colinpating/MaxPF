"""Separate the lineup policy and drafted class in the private peer replay.

Use the same C and S as peer_replay. First cache draft labels with peer_drafts.
Run python -m fit.peer_rookies, then repeat with --five or --seed 4100 --sims 250.
"""
import argparse
from dataclasses import replace
from functools import partial
from unittest.mock import patch

import numpy as np
import pandas as pd

from fit import peer_replay as peer
from fit.draft_order import replay
from fit.peer_drafts import draft_audit
from fit.peer_inputs import template
from fit.peer_sample import api, history, skill
from fit.roster_history import Cache
from maxpf import lineup, nextseason as ns


def contributions(L, players, chunks):
    """Score the same starters counting only rookies. Also remove waiver options
    from both best-lineup pools to test sensitivity to the replacement assumption.
    Only valid for the uncapped forecast, where captured scores need no roster masks.
    """
    if L.roster_limits:
        raise ValueError('Requires uncapped rosters')
    draws = sum(len(scores) for scores, _, _ in chunks)
    gross_pf, winter, with_draft = np.zeros((3, draws, len(L.teams)))
    for t in range(len(L.teams)):
        cols = [j for j, p in enumerate(players) if p.owner == t]
        roster = [players[j] for j in cols]
        pos = np.array([p.pos for p in roster])
        idx = {k: np.flatnonzero(pos == k) for k in set(pos)}
        combos = lineup.count_vectors(L.slots, {k: len(v) for k, v in idx.items()})
        drafted = np.array([p.draws is not None for p in roster])
        held = np.array([p.nfl_team != 'WAIVER' for p in roster])
        cursor = 0
        for scores, expected, _ in chunks:
            sc, ex = scores[:, :L.reg_end, cols], expected[:, :L.reg_end, cols]
            # Starter choice depends only on ex. Masking the hindsight scores
            # changes only MaxPF when starter_scores is provided explicitly.
            full, gross = lineup.best_and_started(sc * held, ex, idx, L.slots, combos, starter_scores=sc * drafted)
            base, _ = lineup.best_and_started(sc * (held & ~drafted), ex, idx, L.slots, combos)
            end = cursor + len(sc)
            gross_pf[cursor:end, t] = gross.sum(1)
            winter[cursor:end, t] = base.sum(1)
            with_draft[cursor:end, t] = full.sum(1)
            cursor = end
    return gross_pf, winter, with_draft


def project(L, inputs, order, board, n, seed, batches=2):
    """Freeze the winter forecast before reading any actual selections or scores."""
    L = replace(L, roster_limits=None, adjust_opponents=False)
    players, _, _ = ns.build(L, np.broadcast_to(order, (n, len(L.teams))), board, inputs=inputs, seed=seed)
    run = partial(ns.simulate_next, L, players, n, seed=seed, batches=batches)
    prior = run(learn_starters=False)
    chunks = []
    with patch.object(ns, 'simulate', partial(ns.simulate, capture=chunks)):
        full = run()
    base = run(without_rookies=True)
    np.testing.assert_array_equal(prior.maxpf, full.maxpf)
    gross, winter, with_draft = contributions(L, players, chunks)
    lift = full.maxpf - base.maxpf
    if lift.min() < -.001:
        raise ValueError('Adding options reduced uncapped MaxPF')
    return pd.DataFrame(dict(pred=full.maxpf.mean(0), pred_base=base.maxpf.mean(0),
                             pred_draft=lift.mean(0), no_waiver=(with_draft - winter).mean(0),
                             sd_winter=winter.std(1).mean(), sd_only_draft=with_draft.std(1).mean(),
                             sd_base=base.maxpf.std(1).mean(), sd_all=full.maxpf.std(1).mean(),
                             pf_old=prior.pf.mean(0),
                             pf=full.pf.mean(0), pf_base=base.pf.mean(0), gross=gross.mean(0)))


def run(n, seed, five):
    d = api.recall('discovery')
    ids = api.recall('peer_five' if five else 'peer_panel')
    histories = [history(i, d) for i in ids]
    source = Cache(api.S)
    fp, mdd, _ = replay.download(source.root)
    models = {}
    tag = 'five' if five else 'regular'
    root = api.C / f'draft-{tag}-{seed}-{n}'
    root.mkdir(exist_ok=True, mode=0o700)
    for j, i in enumerate(ids):
        out = root / f'{j}.csv'
        if out.exists():
            continue
        a = d[i]
        year = int(a['season'])
        if year not in models:
            models[year] = template(source, year), replay.board(fp, mdd, year)
        tpl, board = models[year]
        L, inputs, order, winter, flags = peer.origin(d[a['previous_league_id']], tpl)
        tab = project(L, inputs, order, board, n, seed + j)
        _, drafted, audit = draft_audit(a, {p for m in winter for p in m['players']})
        labels = peer.actual(a, L, winter, drafted=drafted)
        native = lineup.parse_slots(a['roster_positions'])
        exact = (native == L.slots and a['scoring_settings']['rec'] == .5
                 and a['scoring_settings'].get('bonus_rec_te', 0) == .5)
        tab = tab.assign(**labels, **audit, active=flags['active'], matching=exact,
                         expected_rounds=L.draft_rounds, season=year, skill=skill(a),
                         history=histories.index(histories[j]), pair=j)
        tmp = out.with_suffix('.tmp')
        tab.to_csv(tmp, index=False)
        tmp.replace(out)
        print(tag, j + 1, year, 'complete', flush=True)


def local(n, seed):
    from fit import roster_churn, roster_history
    source = Cache(api.S)
    fp, mdd, _ = replay.download(source.root)
    for fmt, year in roster_history.CASES:
        L, order, actual = roster_history.load(fmt, year, api.S)
        inputs = ns.next_inputs(L)
        if not inputs[0] or inputs[1]:
            raise ValueError('Incomplete winter inputs')
        tab = project(L, inputs, order, replay.board(fp, mdd, year), n, seed, batches=5)
        audit = roster_churn.audit(source, fmt, year)['Draft added last'].iloc[0]
        np.testing.assert_allclose(audit.actual_base + audit.actual_draft, actual['maxpf'].mean(), atol=.011)
        print(fmt, year, tab.assign(actual=actual['maxpf'], starter=actual['pf'],
                                    **audit).mean().round(2).to_dict(), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sims', type=int, default=400)
    p.add_argument('--seed', type=int, default=1700)
    p.add_argument('--five', action='store_true')
    p.add_argument('--local', action='store_true')
    args = p.parse_args()
    if args.local:
        local(args.sims, args.seed)
    else:
        run(args.sims, args.seed, args.five)
