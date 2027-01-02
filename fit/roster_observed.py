"""Offline reality check for cutdown, taxi use and waiver turnover.

Run python -m fit.roster_observed with C and S from fit.peer_rookies after
the regular and five-round panels. Uses realized outcomes for diagnosis only.
Weekly Sleeper matchups include taxi and IR without designations. Only the
archived roster snapshot identifies them, so promotion dates are unknown.
"""
import argparse
from dataclasses import replace
import gzip
import json
from unittest.mock import patch

import numpy as np
import pandas as pd

from fit.peer_drafts import draft_audit
from fit.peer_sample import api, cached
from fit.roster_history import CASES, LEAGUES


def local(key):
    return json.loads((api.S / (key.replace('/', '_') + '.json')).read_text())


def cases():
    for ref, fmt in LEAGUES.items():
        while ref and ref != '0':
            a = local('league/' + ref)
            if (fmt, int(a['season'])) in CASES:
                yield fmt, a, True
            ref = a.get('previous_league_id')

    leagues = api.recall('discovery')
    for name, tag in [('peer_panel', 'regular'), ('peer_five', 'five')]:
        for j, ref in enumerate(api.recall(name)):
            flags = pd.read_csv(api.C / f'draft-{tag}-1700-400/{j}.csv')
            if (len(flags) != 12 or flags.active.isna().any() or flags.active.nunique() != 1
                    or not flags.pair.eq(j).all() or not flags.season.eq(int(leagues[ref]['season'])).all()):
                raise ValueError('Incomplete activity screen')
            if flags.active.all():
                yield tag, leagues[ref], False


def audit(a, own):
    def read(ref, key):
        return local(f'league/{ref}/{key}') if own else cached(ref, key)

    ref, prev = a['league_id'], a['previous_league_id']
    winter = {p for m in read(prev, 'matchups/17') for p in m['players']}
    key = 'draft/' + a['draft_id'] + '/picks'
    picks = local(key) if own else json.loads(gzip.decompress(api.cache(key).read_bytes()))
    rookies = {p['player_id']: p['round'] for p in picks if str(p['metadata']['years_exp']) == '0'}
    if own:
        if len(rookies) != 60 or winter.intersection(rookies):
            raise ValueError('Unexpected local draft')
    elif rookies != draft_audit(a, winter)[1]:
        raise ValueError('Unexpected peer draft')

    weeks, starts = [], set()
    for week in range(1, 15):
        rows = read(ref, f'matchups/{week}')
        roster = {pid: m['roster_id'] for m in rows for pid in m['players']}
        if ({m['roster_id'] for m in rows} != set(range(1, 13)) or len(rows) != 12
                or len(roster) != sum(len(m['players']) for m in rows)):
            raise ValueError('Missing or duplicate matchup entries')
        weeks.append(roster)
        starts.update(pid for m in rows for pid in m['starters'])
    # New appearances from outside the prior week's entire player pool, including
    # re-adds. Trades between two occupied rosters are excluded by construction.
    incoming = sum(len(after.keys() - before.keys()) for before, after in zip(weeks, weeks[1:]))

    rows = read(ref, 'rosters')
    if len(rows) != 12 or any((set(r['taxi'] or []) | set(r['reserve'] or [])) - set(r['players'])
                              for r in rows):
        raise ValueError('Incomplete roster snapshot')
    taxi = {p for row in rows for p in row['taxi'] or []}
    prior = {p for row in read(prev, 'rosters') for p in row['taxi'] or []}
    active = [len(set(r['players']) - set(r['taxi'] or []) - set(r['reserve'] or [])) for r in rows]
    capacity = len(a['roster_positions'])
    counts = dict(week1=len(weeks[0]) / 12, week14=len(weeks[-1]) / 12,
                  adds_per_week=incoming / (12 * 13), active=sum(active) / 12, limit=capacity,
                  full=active.count(capacity) / 12, over=sum(n > capacity for n in active) / 12,
                  ir=sum(len(r['reserve'] or []) for r in rows) / 12, taxi=len(taxi) / 12,
                  taxi_cap=a['settings']['taxi_slots'], carried=len(taxi & prior) / 12)
    selection = []
    for p in picks:
        pid, team = p['player_id'], p['roster_id']
        if pid in rookies:
            selection.append(dict(round=rookies[pid], picks=1,
                                  held1=pid in weeks[0], same1=weeks[0].get(pid) == team,
                                  held14=pid in weeks[-1], same14=weeks[-1].get(pid) == team,
                                  ever_started=pid in starts, snapshot_taxi=pid in taxi))
    return counts, selection


def trace(L, players, n, seed):
    """Audit decisions in the same production run, before examining outcomes."""
    from maxpf import nextseason, sim
    original = sim.roster_masks
    rows = []

    def inspect(players, slots, season, *args, **kwargs):
        held, taxi, claims = original(players, slots, season, *args, **kwargs)
        roster = held | claims
        last = len(season.reg_weeks) - 1
        end = kwargs['offset'] + len(held)
        chosen = np.zeros_like(held[:, 0])
        for j, player in enumerate(players):
            if player.draft_level is not None:
                chosen[:, j] = player.draft_level[kwargs['offset']:end] > 0
        if (taxi.sum(2) > L.roster_limits.taxi).any() or (claims & held).any():
            raise ValueError('Invalid roster assignments')
        rows.append(dict(n=len(held), taxi1=taxi[:, 0].sum(), taxi14=taxi[:, last].sum(),
                         total1=roster[:, 0].sum(), total14=roster[:, last].sum(),
                         waiver=claims[:, :last+1].sum() / (last+1),
                         drafted=chosen.sum(), kept=(chosen & held[:, 0]).sum()))
        return held, taxi, claims

    with patch.object(sim, 'roster_masks', inspect):
        nextseason.simulate_next(L, players, n, seed=seed)
    counts = pd.DataFrame(rows).sum()
    if counts['n'] != n * len(L.teams):
        raise ValueError('Incomplete roster trace')
    return (counts.drop('n') / counts['n']).round(3).to_dict()


def policies(n, seed):
    from fit.draft_order import replay
    from fit.move_replay import local_inputs
    from maxpf import nextseason
    fp, mdd, _ = replay.download(api.S)
    for fmt, year in CASES:
        L, order, _, inputs = local_inputs(fmt, year)
        slots = np.broadcast_to(order, (n, len(L.teams)))
        players, _, _ = nextseason.build(L, slots, replay.board(fp, mdd, year), seed=seed, inputs=inputs)
        for wait in (False, True):
            limits = replace(L.roster_limits, wait_for_repeat=wait)
            print(fmt, year, 'repeat' if wait else 'immediate',
                  trace(replace(L, roster_limits=limits), players, n, seed), flush=True)


def main():
    totals, selections = [], []
    for tag, a, own in cases():
        counts, draft = audit(a, own)
        totals.append(dict(panel=tag, season=int(a['season']), **counts))
        selections.extend(dict(panel=tag, season=int(a['season']), **p) for p in draft)
    print('Team means. Adds from weekly lists in Weeks 2–14. Status columns from the roster snapshot.')
    df = pd.DataFrame(totals)
    df['leagues'] = 1
    print(df.groupby(['panel', 'season']).agg({k: 'sum' if k == 'leagues' else 'mean'
                                               for k in df.columns[2:]}).round(3).to_string())
    print('Rookie counts. Held by any team or same drafting team in Weeks 1 and 14. Starts in Weeks 1–14.')
    draft = pd.DataFrame(selections)
    print(draft.drop(columns='season').groupby(['panel', 'round']).sum().to_string())
    print('Earlier seasons only (2024 and 2025)')
    print(draft[draft.season < 2026].drop(columns='season').groupby(['panel', 'round']).sum().to_string())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--policies', action='store_true', help='Compare promotion behavior on the local replay')
    if parser.parse_args().policies:
        policies(400, 17)
    else:
        main()
