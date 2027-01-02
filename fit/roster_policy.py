"""Paired winter replays. Run with private C and S caches from PEER_REPLAY.md.

Only the roster rules vary. Compare both primary policies with and without
the same picks. Local stages separate cuts, taxi promotions and legal waivers.
"""
import argparse
from dataclasses import replace

import numpy as np
import pandas as pd

from fit import move_grade, peer_replay as peer, roster_history
from fit.draft_order import replay
from fit.move_replay import local_inputs
from fit.peer_drafts import draft_audit
from fit.peer_inputs import template
from fit.peer_sample import api, cached, history, skill
from fit.roster_replay import evaluate, summarize
from maxpf import nextseason as ns
from maxpf.tank import gone


def trial(L, order, inputs, board, n, seed, *, local=False, repeat=False):
    if not L.roster_limits or L.adjust_opponents:
        raise ValueError('Expected league limits and consensus order')
    slots = np.broadcast_to(order, (n, len(L.teams)))
    players, _, _ = ns.build(L, slots, board, seed=seed, inputs=inputs)
    # Old forecasts offered one free option per skill position and no K/DEF.
    # Leave zero columns in place to align the RNG in every comparison.
    old = [replace(p, level=0.) if p.nfl_team == 'WAIVER' and p.pos in ('K', 'DEF') else p for p in players]
    cases = [('previous', None, old)]
    if local and not repeat:
        none = [gone(p) if p.nfl_team == 'WAIVER' else p for p in players]
        cases += [('cutdown', replace(L.roster_limits, promotions=False), none),
                  ('promote', L.roster_limits, none),
                  ('immediate', replace(L.roster_limits, wait_for_repeat=False), players)]
    cases.append(('limited', L.roster_limits, players))
    for label, limits, ps in cases:
        league = replace(L, roster_limits=limits)
        args = dict(seed=seed, batches=5 if local else 2)
        res = ns.simulate_next(league, ps, n, **args)
        if (res.maxpf + .01 < res.pf).any():
            raise ValueError('Starter score exceeds MaxPF')
        rows = dict(variant=label, pred=res.maxpf.mean(0), pf=res.pf.mean(0),
                    dispersion=res.maxpf.std(1).mean())
        if not repeat and label in ('previous', 'limited'):
            base = ns.simulate_next(league, ps, n, without_rookies=True, **args)
            rows.update(pred_base=base.maxpf.mean(0), pred_draft=(res.maxpf - base.maxpf).mean(0),
                        pf_base=base.pf.mean(0), pf_draft=(res.pf - base.pf).mean(0))
        yield res, rows


def run(panel, n, seed, repeat=False):
    fp, mdd, _ = replay.download(api.S)
    cache = roster_history.Cache(api.S)
    out = api.C / f'roster-{panel}-{seed}-{n}{"-repeat" if repeat else ""}'
    out.mkdir(mode=0o700, exist_ok=True)
    local = panel == 'local'
    cases = roster_history.CASES if local else api.recall('peer_panel' if panel == 'main' else 'peer_five')
    if not local:
        d = api.recall('discovery')
        groups = [history(i, d) for i in cases]
    models = {}
    files = []
    for j, entry in enumerate(cases):
        path = out / f'{j}.csv'
        files.append(path)
        if path.exists():
            continue
        if local:
            fmt, year = entry
            L, order, actual, inputs = local_inputs(fmt, year)
            meta = dict(active=True, skill=10, history=fmt, case=f'{fmt}-{year}')
        else:
            a = d[entry]
            year = int(a['season'])
            if year not in models:
                models[year] = template(cache, year)
            prev = d[a['previous_league_id']]
            L, inputs, order, winter, flags = peer.origin(prev, models[year])
            div = move_grade._division(prev, peer.rosters(prev['league_id']))
            L.sim = replace(L.sim, median_win=bool(prev['settings'].get('league_average_match')), division=div)
            meta = dict(active=flags['active'], skill=skill(a), history=groups.index(groups[j]), case=year)
        sims = list(trial(L, order, inputs, replay.board(fp, mdd, year), n, seed if local else seed + j,
                          local=local, repeat=repeat))
        if not local:
            _, drafted, _ = draft_audit(a, {p for m in winter for p in m['players']})
            score = peer.actual(a, L, winter, drafted=drafted)
            grade = move_grade.labels(a)
            actual = dict(maxpf=score['actual'], pf=score['starter'], playoffs=grade['playoffs'], slot=grade['slot'])
            meta.update(ok=(abs(score['ppts_gap']) <= .025) & (abs(score['fpts_gap']) <= .025),
                        actual_draft=score['actual_draft'], actual_base=score['actual_base'])
        frames = []
        for res, row in sims:
            frame = evaluate(res, actual).assign(**row, **meta, season=year, actual=actual['maxpf'], starter=actual['pf'])
            if meta['skill'] != 10:
                frame['pf_err'] = np.nan
            frames.append(frame)
        frame = pd.concat(frames, ignore_index=True)
        tmp = path.with_suffix('.tmp')
        frame.to_csv(tmp, index=False)
        tmp.replace(path)
        print(panel, j + 1, year, 'done', flush=True)
    pieces = []
    for j, path in enumerate(files):
        frame = pd.read_csv(path)
        if not local:
            # Keep a pick-heavy cohort fixed across both policies, even if
            # different teams have the highest projected rookie contribution.
            prev = d[cases[j]]['previous_league_id']
            rights = cached(prev, 'traded_picks')
            count = pick_counts(rights, int(d[cases[j]]['season']), d[prev]['settings']['draft_rounds'])
            if not frame.groupby('variant').size().eq(12).all():
                raise ValueError('Missing team in roster replay')
            frame['picks'] = count[frame.groupby('variant').cumcount().to_numpy()]
        pieces.append(frame)
    data = pd.concat(pieces, ignore_index=True)
    if local:
        for case, frame in data.groupby('case'):
            print(case, summarize(frame).to_string())
        print('All', summarize(data).to_string())
    else:
        report(data)


def pick_counts(rights, year, rounds):
    """Winter pick inventory from the source league, including later rounds."""
    owner = {(p['round'], p['roster_id']): p['owner_id'] for p in rights if int(p['season']) == year}
    held = [owner.get((r, t), t) for r in range(1, rounds + 1) for t in range(1, 13)]
    if any(t not in range(1, 13) for t in held):
        raise ValueError('Unknown pick owner')
    return np.bincount(held, minlength=13)[1:]


def report(data):
    x = data[data.active & data.ok].copy()
    if x.groupby(['season', 'history', 'variant']).size().max() > 12:
        raise ValueError('Repeated history')
    x['mse'] = x.err ** 2
    x['started_mse'] = x.pf_err ** 2
    group = x.groupby(['season', 'history', 'variant'])
    x['rank'] = group.pred.rank()
    x['truth'] = group.actual.rank()
    league = group.mean(numeric_only=True)
    league['rank'] = group[['rank', 'truth']].corr().xs('rank', level=-1).truth
    league['teams'] = group.size()
    annual = league.groupby(level=[0, 2]).mean()
    annual['teams'] = league.teams.groupby(level=[0, 2]).sum()
    print('Verified leagues', league.groupby(level=[0, 2]).size())
    for tab in [annual, annual.groupby(level=1).mean()]:
        print(tab.assign(rmse=tab.mse**.5, starter_rmse=tab.started_mse**.5).round(4).to_string())
    if 'pred_draft' in x:
        print('Eight or more picks in the source winter')
        many = x[x.picks >= 8].groupby(['season', 'variant'])
        print(many[['pred_draft', 'actual_draft']].mean().assign(teams=many.size()).round(2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', choices=['local', 'main', 'five'])
    parser.add_argument('--sims', type=int, default=400)
    parser.add_argument('--seed', type=int, default=1700)
    parser.add_argument('--repeat', action='store_true', help='Skip the intermediate stages and no-pick runs')
    args = parser.parse_args()
    run(args.panel, args.sims, args.seed, args.repeat)
