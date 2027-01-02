"""Collect public Sleeper histories for peer_replay. Keep C and S outside Git.

Set C to a new private discovery directory and S to a roster_history cache.
Run python -m fit.peer_sample with discover, supplement, then collect.
Only the aggregate counts can leave these caches.
"""
import argparse
import gzip
import json
from collections import Counter

from fit.active import discover as api
from maxpf.desk_names import LEAGUES

YEARS = (2024, 2025, 2026)


def skill(a):
    return len(a['roster_positions']) - a['roster_positions'].count('BN')


def match(a):
    if not api.candidate(a):
        return False
    p, s = a['roster_positions'], a['settings']
    return (p.count('SUPER_FLEX') == 1 and not set(p) & {'K', 'DEF', 'REC_FLEX', 'WRRB_FLEX'}
            and not s.get('best_ball') and s.get('playoff_week_start') == 15
            and s.get('playoff_teams') == 6 and s.get('start_week', 1) == 1
            and 3 <= s.get('draft_rounds', 0) <= 6)


def history(i, d):
    seen = set()
    while i in d and d[i].get('previous_league_id') not in (None, '0', 0, ''):
        if i in seen:
            raise ValueError('Invalid season link')
        seen.add(i)
        i = d[i]['previous_league_id']
    return i


def distance(a):
    p, sc, s = a['roster_positions'], a['scoring_settings'], a['settings']
    shape = abs(p.count('WR') - 2) + abs(p.count('RB') - 2) + abs(p.count('TE') - 1)
    depth = abs(p.count('BN') - 10) + abs((s.get('taxi_slots') or 0) - 5)
    return (abs(sc['rec'] - .5), abs(skill(a) - 10),
            abs(sc.get('bonus_rec_te', 0) - .5) + abs(sc.get('pass_td', 0) - 4) / 4,
            shape, depth, abs(s['draft_rounds'] - 5), api.key(a['league_id']))


def panel(d, size):
    """One entry per history per year. No target scores, standings or activity."""
    by_year = {}
    for year in YEARS:
        used, chosen = set(), []
        pairs = [a for a in d.values() if int(a['season']) == year and match(a)
                 and match(d.get(a['previous_league_id'], {}))
                 and int(d[a['previous_league_id']]['season']) == year - 1]
        for a in sorted(pairs, key=distance):
            i = a['league_id']
            h = history(i, d)
            if h not in used and len(chosen) < size:
                chosen.append(i)
                used.add(h)
        by_year[year] = chosen
    return [ids[j] for j in range(max(map(len, by_year.values()))) for ids in by_year.values() if j < len(ids)]


def broad_sf(a):
    return (api.candidate(a) and a['roster_positions'].count('SUPER_FLEX') == 1
            and not set(a['roster_positions']) & {'K', 'DEF', 'REC_FLEX', 'WRRB_FLEX'}
            and not a['settings'].get('best_ball') and a['settings'].get('playoff_week_start') == 15)


def discover():
    seen, d = set(), {}
    members = {t['owner_id'] for lid in LEAGUES
               for t in json.loads((api.S / ('league_' + lid + '_rosters.json')).read_text()) if t['owner_id']}
    for hop in range(3):
        for j in range(0, len(members), 6):
            users = sorted(members, key=api.key)[j:j + 6]
            paths = [f'user/{u}/leagues/nfl/{y}' for u in users for y in range(2026, 2022, -1)]
            for row in api.batch(paths):
                for a in row or []:
                    if a['league_id'] not in LEAGUES:
                        d.setdefault(a['league_id'], a)
            seen.update(users)
            api.remember('discovery', d)
            n = sum(broad_sf(a) and broad_sf(d.get(a.get('previous_league_id'), {})) for a in d.values())
            print(hop, len(seen), len(d), n, api.counts, flush=True)
            if n >= 120 or len(seen) >= 160:
                return
        seeds = [i for i, a in d.items() if api.broad(a) and 'SUPER_FLEX' in a['roster_positions']
                 and a['season'] == '2026']
        seeds.sort(key=lambda i: (not broad_sf(d[i]), d[i]['scoring_settings'].get('rec'), api.key(i)))
        members = api.owners(seeds[:24]) - seen


def supplement():
    """Target half-PPR histories before measuring lineup activity or scoring."""
    d = api.recall('discovery')
    seeds = sorted((i for i, a in d.items() if a['season'] == '2026' and api.broad(a)
                    and 'SUPER_FLEX' in a['roster_positions'] and a['scoring_settings']['rec'] == .5),
                   key=api.key)
    members = sorted((u for u in api.owners(seeds[:32])
                      if not api.cache(f'user/{u}/leagues/nfl/2026').exists()), key=api.key)
    for j in range(0, min(len(members), 144), 12):
        rows = api.batch([f'user/{u}/leagues/nfl/2026' for u in members[j:j + 12]])
        for row in rows:
            for a in row or []:
                if a['league_id'] not in LEAGUES and match(a) and a['scoring_settings']['rec'] == .5:
                    d.setdefault(a['league_id'], a)
        for y in YEARS[::-1]:
            prior = {a.get('previous_league_id') for a in d.values() if int(a['season']) == y and match(a)
                     and a['scoring_settings']['rec'] == .5}
            missing = sorted(k for k in prior if k and k != '0' and k not in d and k not in LEAGUES)
            for a in api.batch([f'league/{k}' for k in missing]):
                if a:
                    d[a['league_id']] = a
        half = Counter(d[i]['season'] for i in panel(d, 12) if d[i]['scoring_settings']['rec'] == .5)
        print('additional memberships', j + 12, half, api.counts, flush=True)
        if all(half[str(y)] >= 6 for y in YEARS):
            break
    api.remember('discovery', d)


def cached(i, path):
    """Strictly offline replay."""
    f = api.cache(f'league/{i}/{path}')
    if not f.is_file():
        raise ValueError('Missing response')
    return json.loads(gzip.decompress(f.read_bytes()))


def collect(size, five=False):
    d = api.recall('discovery')
    name = 'peer_five' if five else 'peer_panel'
    ids = panel(d, len(d) if five else size)
    if five:
        # Secondary check on the other 2026 leagues with Super Dynasty's draft length.
        primary = set(api.recall('peer_panel'))
        ids = [i for i in ids if i not in primary and int(d[i]['season']) == 2026
               and d[d[i]['previous_league_id']]['settings']['draft_rounds'] == 5]
    own = set()
    for ref in LEAGUES:
        while ref and ref != '0':
            own.add(ref)
            ref = json.loads((api.S / f'league_{ref}.json').read_text()).get('previous_league_id')
    if own.intersection(ids) or own.intersection(d[i]['previous_league_id'] for i in ids):
        raise ValueError('Seed leagues cannot enter the peer comparison')
    if (api.C / (name + '.json')).exists() and api.recall(name) != ids:
        raise ValueError('Use a new cache for a different sample')
    print('Candidate pairs', len(panel(d, len(d))), 'sample', len(ids),
          'histories', len({history(i, d) for i in ids}),
          Counter((d[i]['season'], d[i]['scoring_settings']['rec'], skill(d[i])) for i in ids), flush=True)
    api.remember(name, ids)
    for j, i in enumerate(ids):
        src = d[i]['previous_league_id']
        paths = [f'league/{k}/matchups/{w}' for k in (src, i) for w in range(1, 15)]
        paths += [f'league/{k}/rosters' for k in (src, i)]
        paths += [f'league/{src}/{p}' for p in ('matchups/17', 'traded_picks', 'winners_bracket')]
        rows = api.batch(paths)
        print(j + 1, 'missing', sum(x is None for x in rows), api.counts, flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=['discover', 'supplement', 'collect'])
    ap.add_argument('--size', type=int, default=12, help='Maximum histories per season')
    ap.add_argument('--five', action='store_true', help='Collect the separate five-round sensitivity')
    args = ap.parse_args()
    if args.action == 'discover':
        discover()
    elif args.action == 'supplement':
        supplement()
    else:
        collect(args.size, args.five)
