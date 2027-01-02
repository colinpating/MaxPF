"""Additional peer leagues for next season. Run with private C and S as in peer_sample.

Discover related public leagues without collecting standings for selection. The
original peer set stays in development. Partition by the oldest linked league,
never by team. Only summaries may leave the external cache.
"""
import argparse
import json
from collections import Counter

from fit.peer_sample import api, history, LEAGUES

YEARS = tuple(range(2022, 2027))
FORMATS = ('sf', '1qb')


def style(a):
    if not api.broad(a) or a['total_rosters'] != 12:
        return None
    slots = a['roster_positions']
    s = a['settings']
    if (s.get('best_ball') or s.get('playoff_week_start') != 15 or s.get('playoff_teams') != 6
            or s.get('start_week', 1) != 1 or not 3 <= s.get('draft_rounds', 0) <= 6
            or set(slots).intersection({'REC_FLEX', 'WRRB_FLEX'}) or not 8 <= slots.count('BN') <= 14):
        return None
    starters = len(slots) - slots.count('BN')
    if starters not in (9, 10, 11) or slots.count('TE') != 1 or slots.count('WR') > 3:
        return None
    shape = tuple(slots.count(p) for p in ('SUPER_FLEX', 'K', 'DEF'))
    return {(1, 0, 0): 'sf', (0, 1, 1): '1qb'}.get(shape)


def distance(a):
    slots = a['roster_positions']
    sc, st = a['scoring_settings'], a['settings']
    sf = style(a) == 'sf'
    rec = abs(sc.get('rec', 0) - .5)
    te = abs(sc.get('bonus_rec_te', 0) - .5 * sf)
    players = abs(slots.count('BN') - (10 if sf else 11)) + abs((st.get('taxi_slots') or 0) - 5)
    depth = abs(len(slots) - slots.count('BN') - 10)
    shape = abs(slots.count('WR') - 2) + abs(slots.count('RB') - 2)
    return (2 * depth + 2 * rec + .45 * shape + .45 * te + abs(sc.get('pass_td', 0) - 4) / 10
            + .15 * players + .25 * abs(st['draft_rounds'] - 5))


def seeds():
    own = set()
    for lid in LEAGUES:
        while lid and lid != '0':
            own.add(lid)
            lid = json.loads((api.S / f'league_{lid}.json').read_text()).get('previous_league_id')
    return own


def seen():
    return list(dict.fromkeys(api.recall('peer_panel') + api.recall('peer_five')))


def _expand(d, banned):
    # Seek every parent to the winter before the first forecast. The same
    # league should never appear in two groups after a renewal.
    for yr in reversed(YEARS):
        ids = {a.get('previous_league_id') for a in d.values() if int(a['season']) == yr and style(a)}
        ids = sorted(i for i in ids if i and i != '0' and i not in banned and i not in d)
        for a in api.batch([f'league/{i}' for i in ids]):
            if a:
                d[a['league_id']] = a


def discover():
    path = api.C / 'outlook_candidates.json'
    d = api.recall('outlook_candidates' if path.exists() else 'discovery')
    banned = seeds()
    for fmt in ('1qb', 'sf'):
        for hop in range(3):
            targets = [a for a in d.values() if a['season'] == '2026' and style(a) == fmt
                       and a['league_id'] not in banned]
            half = [a for a in targets if a['scoring_settings'].get('rec') == .5]
            print(fmt, hop, 'targets', len(targets), 'half', len(half), api.counts, flush=True)
            if len(half) >= 110:
                break
            pool = sorted(targets, key=lambda a: (a['scoring_settings']['rec'], distance(a),
                                                   api.key(a['league_id'])))
            ids = [a['league_id'] for a in pool[:24 + hop * 20]]
            members = sorted((u for u in api.owners(ids)
                              if not api.cache(f'user/{u}/leagues/nfl/2026').is_file()), key=api.key)
            if not members:
                break
            for k in range(0, min(192, len(members)), 24):
                for leagues in api.batch([f'user/{u}/leagues/nfl/2026' for u in members[k:k + 24]]):
                    for a in leagues or []:
                        if a['league_id'] not in banned and style(a) and (
                                a['scoring_settings']['rec'] == .5 or style(a) == '1qb'):
                            d.setdefault(a['league_id'], a)
                api.remember('outlook_candidates', d)
    # Only trace promising seeds beyond the original panel. Avoid collecting
    # years of histories for unrelated formats in the original discovery.
    wanted = set(seen())
    for fmt in FORMATS:
        pool = [a for a in d.values() if style(a) == fmt and a['season'] == '2026']
        pool.sort(key=lambda a: (distance(a), api.key(a['league_id'])))
        wanted.update(a['league_id'] for a in pool[:150])
    cut = {k: v for k, v in d.items() if k in wanted}
    for year in reversed(YEARS):
        for a in list(cut.values()):
            pid = a.get('previous_league_id')
            if pid in d and pid not in banned and int(a['season']) == year:
                cut[pid] = d[pid]
    for k, v in list(cut.items()):
        if k in banned:
            del cut[k]
    _expand(cut, banned)
    api.remember('outlook_discovery', cut)
    print('Discovery', len(cut), api.counts, flush=True)
    inventory(cut)


def inventory(d):
    used = {history(i, d) for i in seen()}
    groups = Counter()
    for i, a in d.items():
        p = d.get(a.get('previous_league_id'))
        fmt = style(a)
        if fmt and p and style(p) == fmt and int(a['season']) in YEARS and history(i, d) not in used:
            groups[fmt, a['season'], a['scoring_settings']['rec']] += 1
    print(sorted(groups.items()), flush=True)


def cohorts(d, original, banned):
    """Freeze histories that have never entered a replay before looking at scores."""
    old = {history(i, d) for i in original}
    banned = set(banned)
    panels = {key: [] for key in ('development', 'validation')}
    eligible = {fmt: [] for fmt in FORMATS}
    for i, a in d.items():
        previous = a.get('previous_league_id')
        fmt = style(a)
        if (not fmt or previous not in d or i in banned or previous in banned or style(d[previous]) != fmt
                or int(a['season']) not in YEARS or int(d[previous]['season']) != int(a['season']) - 1):
            continue
        eligible[fmt].append(i)
    # Same assignment even if a league changes format or goes inactive.
    for fmt, pool in eligible.items():
        for yr in YEARS:
            used = set()
            sizes = Counter()
            for i in sorted((i for i in pool if int(d[i]['season']) == yr),
                            key=lambda k: (k not in original, distance(d[k]), api.key(k))):
                root = history(i, d)
                if root in used:
                    continue
                fresh = root not in old and int(api.key('outlook:' + root)[:8], 16) % 2
                name = 'validation' if fresh else 'development'
                if sizes[name] < 20 or i in original:
                    panels[name].append(i)
                    used.add(root)
                    sizes[name] += 1
    dev, val = ({history(i, d) for i in p} for p in panels.values())
    if (dev | old) & val or any(len(set(p)) != len(p) for p in panels.values()):
        raise ValueError('Overlapping peer histories')
    return panels


def collect():
    d = api.recall('outlook_discovery')
    panels = cohorts(d, seen(), seeds())
    if (api.C / 'outlook_panels.json').exists() and panels != api.recall('outlook_panels'):
        raise ValueError('Use a fresh external cache for a new sample')
    api.remember('outlook_panels', panels)
    for label, ids in panels.items():
        print(label, 'histories', len({history(i, d) for i in ids}),
              sorted(Counter((style(d[i]), d[i]['season']) for i in ids).items()), flush=True)
    missing = 0
    for label, ids in panels.items():
        for j, i in enumerate(ids):
            src = d[i]['previous_league_id']
            paths = [f'league/{k}/matchups/{w}' for k in (src, i) for w in range(1, 15)]
            paths += [f'league/{k}/rosters' for k in (src, i)]
            paths += [f'league/{src}/{p}' for p in ('matchups/17', 'traded_picks', 'winners_bracket')]
            paths.append(f'league/{i}/drafts')
            if d[i].get('draft_id'):
                paths.append(f"draft/{d[i]['draft_id']}/picks")
            missing += sum(row is None for row in api.batch(paths))
            print(label, j + 1, 'missing', missing, api.counts, flush=True)
    if missing:
        raise SystemExit('Check incomplete inputs before grading')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['discover', 'inventory', 'collect'])
    args = parser.parse_args()
    if args.action == 'discover':
        discover()
    elif args.action == 'collect':
        collect()
    else:
        inventory(api.recall('outlook_discovery'))
