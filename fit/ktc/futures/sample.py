"""Offline only. Pipe anonymous inputs to node check_slots.cjs from outside the repo.
C and S as in fit/active, T = dated trade curves, POSDIR = historical projections,
RAW = nflverse inputs. The argument is the original private list of cached histories.
"""
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'active'))
from collect import cached, fmt, recall, root

D = recall('discovery')


@lru_cache(None)
def rosters(i):
    return {r['roster_id']: r for r in cached(f'league/{i}/rosters') or []}


def finish(i):
    bracket = cached(f'league/{i}/winners_bracket') or []
    matches = {m['p']: (m.get('w'), m.get('l')) for m in bracket if m.get('p')}
    if not {1, 3, 5} <= matches.keys():
        return []
    order = [*matches[5], *reversed(matches[3]), *reversed(matches[1])]
    r = rosters(i)
    if len(r) != 12 or len(set(order)) != 6 or not set(order) <= r.keys():
        return []
    mp = {t: 100 * a['settings'].get('ppts', 0) + a['settings'].get('ppts_decimal', 0)
          for t, a in r.items() if t not in order}
    if not min(mp.values()) or len(set(mp.values())) != 6:
        return []
    return sorted(mp, key=mp.get) + order


@lru_cache(None)
def vintage(y, lg):
    assert 2020 <= y < 2025
    r = pd.read_parquet(Path(os.environ['RAW']) / f'roster_weekly_{y}.parquet',
                        columns=['sleeper_id', 'gsis_id']).dropna().drop_duplicates()
    ids = json.loads((Path(os.environ['S']) / 'ids.json').read_text())
    ids.update(dict(zip(r.sleeper_id.astype(str).str.split('.').str[0], r.gsis_id)))
    w = 16 if y == 2020 else 17
    rule = '100' if lg == 'sf' else '50'
    z = pd.read_parquet(Path(os.environ['POSDIR']) / rule / f'week-{w}.parquet',
                        filters=[('t', '=', y)])
    assert z.closed.all() and z.lg.eq(lg).all() and z.player_id.is_unique
    player = {p.player_id: dict(p=p.pos, t=[p.v0, p.v1, p.v2, p.v3])
              for p in z.itertuples() if pd.isna(p.entrant) or not p.entrant}
    # Main comparison uses the last already published ladder. Sensitivity
    # uses the new year-end recalculation made with the player vintage.
    folder = Path(os.environ['T'])
    cutoff = y
    if '--aligned' in sys.argv:
        folder = Path(os.environ['POSDIR']) / rule
        cutoff = y + 1
    curve = pd.read_parquet(folder / f'pick-{lg}-{cutoff}.parquet').sort_values('slot')
    means = curve[['v0','v1','v2','v3']].to_numpy().reshape(5, 12, 4).mean(axis=1)
    return ({k: player[v] for k, v in ids.items() if v in player}, means.tolist(),
            curve[['v0','v1','v2','v3','v4']].to_numpy().tolist())


def samples(targets):
    histories = {}
    for i in targets:
        a = D[i]
        year = int(a['season'])
        if not 2020 < year <= 2025:
            continue
        order = finish(i)
        if not order:
            continue
        lg, j = fmt(a), i
        hist = histories.setdefault(root(i, D), len(histories))
        for lag in range(1, min(4, year - 2020) + 1):
            j = D[j].get('previous_league_id')
            if j not in D or int(D[j]['season']) != year-lag or fmt(D[j]) != lg:
                break
            prior = rosters(j)
            if set(prior) != set(order) or any(not v.get('players') for v in prior.values()):
                continue
            original = {r['owner_id']: t for t, r in prior.items() if r.get('owner_id')}
            if any(original.get(rosters(i)[t]['owner_id'], t) != t for t in prior):
                continue
            players, rounds, curve = vintage(year-lag, lg)
            squads = [[players[p] for p in prior[t]['players'] if p in players] for t in sorted(prior)]
            if min(map(len, squads)) < 6:
                continue
            yield dict(lg=lg, year=year, lag=lag, hist=hist, squads=squads, rounds=rounds, curve=curve,
                       slots=[order.index(t)+1 for t in sorted(prior)])


if __name__ == '__main__':
    json.dump(list(samples(json.loads(Path(sys.argv[1]).read_text()))), sys.stdout, allow_nan=False)
