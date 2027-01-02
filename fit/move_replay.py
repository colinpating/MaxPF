"""Offline transfer scenarios from the cached active panel. See MOVEMENT.md."""
import argparse
from collections import defaultdict
from dataclasses import replace
from datetime import datetime, timezone
from functools import lru_cache
from unittest.mock import patch

import numpy as np
import pandas as pd

from fit import move_grade, movement, peer_replay as peer, roster_history
from fit.draft_order import replay
from fit.peer_inputs import template
from fit.peer_sample import api, cached, history, skill
from maxpf import league, lineup, nextseason as ns, sim


def collect():
    ids = api.recall('peer_panel') + api.recall('peer_five') + list(roster_history.LEAGUES)
    for w in range(15):
        rows = api.batch([f'league/{i}/transactions/{w}' for i in ids])
        if any(r is None for r in rows):
            raise ValueError('Missing transaction responses')


@lru_cache(None)
def dates(year):
    games = pd.read_csv(api.S / 'games.csv', usecols=['season', 'game_type', 'week', 'gameday'])
    reg = games[(games.season == year) & (games.game_type == 'REG')]
    # First kickoff date, then Tuesday after each window’s final Monday game.
    return [pd.Timestamp(reg[reg.week == 1].gameday.min(), tz='UTC')] + [
        pd.Timestamp(reg[reg.week == w].gameday.max(), tz='UTC') + pd.Timedelta(days=1, hours=12)
        for w in (7, 14)]


def donor(a, family, L, inputs):
    year, i = int(a['season']), a['league_id']
    if year != L.season + 1:
        raise ValueError('Wrong winter')
    players, _, _ = ns.build(L, np.empty((1, 12)), None, inputs=inputs)
    level, age, order = movement.profiles(L, players)
    veterans = {p.pid: j for j, p in enumerate(players) if p.nfl_team != 'WAIVER' and p.pos in lineup.CORE}
    ranks = [order.argsort(), order.argsort(), move_grade.standings(a, 7)['rank'].argsort().argsort()]
    windows = [dict() for _ in ranks]
    seen = set()
    ends = dates(year)
    trades = [tx for w in range(15) for tx in cached(i, 'transactions/' + str(w))
              if tx['type'] == 'trade' and tx['status'] == 'complete']
    for tx in sorted(trades, key=lambda t: t['status_updated']):
        when = datetime.fromtimestamp(tx['status_updated'] / 1000, timezone.utc)
        if tx['transaction_id'] in seen or when.year != year or when >= ends[-1]:
            continue
        seen.add(tx['transaction_id'])
        stage = sum(when >= end for end in ends)
        if (tx['adds'] or {}).keys() != (tx['drops'] or {}).keys():
            raise ValueError('Ambiguous player transfer')
        for pid, target in (tx['adds'] or {}).items():
            if pid not in veterans:
                continue
            # Collapse a sequence of trades involving this player within a window.
            # A drop and reacquisition breaks the chain and is not an extra trade.
            source = tx['drops'][pid]
            first, last = windows[stage].get(pid, (source, source))
            windows[stage][pid] = (first if last == source else source, target)
    bundles = []
    for rank, pairs in zip(ranks, windows):
        moves = []
        for pid, (seller, buyer) in pairs.items():
            if seller == buyer:
                continue
            j = veterans[pid]
            moves.append(movement.Move(rank[seller-1], rank[buyer-1], players[j].pos, level[j], age[j]))
        bundles.append(tuple(sorted(moves, key=lambda m: -m.level)))
    return movement.Path(year, family, tuple(bundles))


def summary(mx, pf, field, slot, wins):
    return pd.DataFrame(dict(mx=mx.mean(0), pf=pf.mean(0), sd=mx.std(1).mean(),
                             lo=np.percentile(mx, 10, axis=0), hi=np.percentile(mx, 90, axis=0),
                             playoff=field.mean(0), top1=(slot == 1).mean(0),
                             top3=(slot <= 3).mean(0), wins=wins.mean(0)))


def forecast(L, players, library, n, seed, own, batches=2):
    """Read the engine's player draws without changing any production behavior."""
    profile = movement.profiles(L, players)
    scenario = np.random.default_rng([seed, 177])
    streams = defaultdict(list)
    # Capture one batch at a time. Only the regular-season arrays enter the grade.
    engine, finish = ns.simulate, sim._finish

    def process(ps, teams, slots, season, n_sims, seed):
        chunks, weekly = [], []

        def grab(teams, season, mx, pf, index, n):
            weekly.append(np.stack([mx[:, :14], pf[:, :14]]))
            return finish(teams, season, mx, pf, index, n)

        with patch.object(sim, '_finish', grab):
            original = engine(ps, teams, slots, season, n_sims=n_sims, seed=seed, capture=chunks)
        # Preserve the engine's chunk boundaries. Changing them changes the RNG stream.
        scores, expected = (np.concatenate([c[j] for c in chunks]) for j in (0, 1))
        chunks.clear()
        for name, (mx, pf) in movement.replay(slots, ps, season, profile, library, scores, expected,
                                              weekly[0], own, scenario):
            order, wins = movement.standings(pf, season, 14)
            field = order.argsort(1) < 6
            total = mx.sum(1, dtype=float)
            slots_out = np.where(field, np.inf, total).argsort(1).argsort(1) + 1
            if name == 'base':
                np.testing.assert_array_equal(total, original.maxpf)
                np.testing.assert_array_equal(field, original.playoffs)
                np.testing.assert_array_equal(slots_out[~field], original.slot[~field])
            streams[name].append((total, pf.sum(1, dtype=float), field, slots_out, wins))
        return original

    with patch.object(ns, 'simulate', process):
        ns.simulate_next(L, players, n, seed, batches=batches)
    return pd.concat([summary(*(np.concatenate(v) for v in zip(*chunks))).assign(variant=name)
                      for name, chunks in streams.items()])


def outlook(L, slots, inputs, board, personal, me, paths, seed=1):
    """Local scenarios on a frozen Desk run, with no real team or pick changes."""
    L = no_limits(L)
    players, _, _ = ns.build(L, slots, board, seed=seed, me=me, own=personal, inputs=inputs)
    return forecast(L, players, movement.earlier(paths, L.season + 1, None), len(slots), seed,
                    own_first(L), batches=5)


def evaluate(table, labels, actual, started, ok):
    return pd.concat([t.assign(**move_grade.grade(labels, t.playoff, t.top1, t.top3,
                                                  t.wins if 'wins' in labels else None),
                               actual=actual, starter=started, verified=ok,
                               field=labels['playoffs'], first=labels['slot'] == 1,
                               early=labels['slot'] <= 3)
                      for _, t in table.groupby('variant', sort=False)])


def no_limits(L):
    return replace(L, roster_limits=None, adjust_opponents=False)


def own_first(L):
    return np.array([L.picks.get((L.season + 2, 1, t), t) == t for t in range(12)])


def peer_inputs(a, d, tpl):
    prev = d[a['previous_league_id']]
    L, inputs, order, winter, flags = peer.origin(prev, tpl)
    # Restore the prior league's standings rules and the first AFTER this upcoming draft.
    div = move_grade._division(prev, peer.rosters(prev['league_id']))
    prior = replace(L.sim, median_win=bool(prev['settings'].get('league_average_match')), division=div)
    for p in cached(prev['league_id'], 'traded_picks'):
        if int(p['season']) == L.season + 2 and p['round'] == 1:
            L.picks[L.season+2, 1, p['roster_id']-1] = p['owner_id']-1
    return no_limits(replace(L, sim=prior)), inputs, order, winter, flags


def local_inputs(fmt, year):
    L, order, labels = roster_history.load(fmt, year, api.S)
    inputs = ns.next_inputs(L)
    if not inputs[0] or inputs[1]:
        raise ValueError('Missing prior player inputs')
    return L, order, labels, inputs


def following_first(fmt, year):
    """Reconstruct prior rights from completed earlier trades only."""
    source = roster_history.Cache(api.S)
    i, = [k for k, v in roster_history.LEAGUES.items() if v == fmt]
    records = []
    while i:
        a = source.get('league/' + i)
        if int(a['season']) < year:
            for w in range(19):
                records.extend(tx for tx in source.get(f'league/{i}/transactions/{w}') or []
                               if datetime.fromtimestamp(tx['status_updated']/1000, timezone.utc).year < year)
        i = a.get('previous_league_id')
    rights = roster_history._rights(records, year + 1)
    return league.pick_transfers(rights, year-1, {i: i-1 for i in range(1, 13)})


def local(paths, fp, mdd, n, seed, outdir):
    for fmt, year in roster_history.CASES:
        if year <= 2024:
            continue
        L, order, labels, inputs = local_inputs(fmt, year)
        L = no_limits(L)
        L.picks.update(following_first(fmt, year))
        board = replay.board(fp, mdd, year)
        players, _, _ = ns.build(L, np.broadcast_to(order, (n, 12)), board, inputs=inputs, seed=seed)
        tab = forecast(L, players, movement.earlier(paths, year, None), n, seed, own_first(L), batches=5)
        graded = evaluate(tab, labels, labels['maxpf'], labels['pf'], np.ones(12, bool))
        graded.assign(year=year, history=fmt, skill=L.slots.n_starters, pair=fmt+str(year)).to_csv(
            outdir / f'{fmt}{year}.csv', index=False)
        print(fmt, year, 'complete', flush=True)


def run(n, seed, group='main'):
    d = api.recall('discovery')
    primary = api.recall('peer_panel')
    families = [history(i, d) for i in primary]
    outdir = api.C / f'movement-{group}-{seed}-{n}'
    outdir.mkdir(mode=0o700, exist_ok=True)
    source = roster_history.Cache(api.S)
    fp, mdd, _ = replay.download(source.root)

    @lru_cache(None)
    def winter_model(y):
        return template(source, y)

    paths = []
    for j, i in enumerate(primary):
        a, y = d[i], int(d[i]['season'])
        if group != 'outlook' and y >= 2026:
            continue
        L, inputs, _, _, flags = peer_inputs(a, d, winter_model(y))
        if flags['active']:
            paths.append(donor(a, families[j], L, inputs))
    for year in sorted({p.year for p in paths}):
        print('training', year, np.mean([[len(w) for w in p.windows] for p in paths if p.year == year],
                                        axis=0).round(2), flush=True)
    if group == 'outlook':
        return paths
    if group == 'local':
        return local(paths, fp, mdd, n, seed, outdir)

    ids = primary if group == 'main' else api.recall('peer_five')
    for j, i in enumerate(ids):
        a, family = d[i], history(i, d)
        year = int(a['season'])
        path = outdir / f'{j}.csv'
        if year <= 2024 or path.exists():
            continue
        L, inputs, order, winter, flags = peer_inputs(a, d, winter_model(year))
        if not flags['active']:
            continue
        bank = movement.earlier(paths, year, family)
        board = replay.board(fp, mdd, year)
        players, _, _ = ns.build(L, np.broadcast_to(order, (n, 12)), board, inputs=inputs, seed=seed+j)
        tab = forecast(L, players, bank, n, seed+j, own_first(L))
        actual = peer.actual(a, L, winter)
        ok = (abs(actual['ppts_gap']) <= .025) & (abs(actual['fpts_gap']) <= .025)
        graded = evaluate(tab, move_grade.labels(a), actual['actual'], actual['starter'], ok)
        graded = graded.assign(year=year, history=families.index(family) if family in families else len(primary)+j,
                               skill=skill(a), pair=j, train=len(bank))
        tmp = path.with_suffix('.tmp')
        graded.to_csv(tmp, index=False)
        tmp.replace(path)
        print(j, year, len(bank), 'complete', flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--collect', action='store_true')
    p.add_argument('--sims', type=int, default=240)
    p.add_argument('--seed', type=int, default=1700)
    p.add_argument('--group', choices=['main', 'five', 'local'], default='main')
    args = p.parse_args()
    if args.collect:
        collect()
    else:
        run(args.sims, args.seed, args.group)
