"""Grade real superflex leagues under one set of scoring rules. See PEER_REPLAY.md.

All source data, linkage keys and row-level output stay in the private cache.
Set C and S as in peer_sample.py. Run python -m fit.peer_replay.
"""
import argparse
from collections import Counter
from dataclasses import replace
from functools import lru_cache
from unittest.mock import patch

import numpy as np
import pandas as pd

from fit.draft_order import replay
from fit.peer_inputs import template
from fit.peer_sample import YEARS, api, cached, history, skill
from fit.roster_churn import _selector
from fit.roster_fixes import adjust, leaders
from fit.roster_history import Cache, _finish
from fit.roster_replay import paired_players
from maxpf import league, lineup, nextseason as ns, scoring
from maxpf.desk_names import LEAGUES
from maxpf.roster import Limits

WEEKS = range(1, 15)
TEAMS = set(range(1, 13))
VARIANTS = ['winter', 'old', 'revised', 'learn', 'rb', 'games', 'both']


@lru_cache(None)
def stats(year):
    cache = Cache(api.S)
    return {w: cache.get(f'stats/nfl/regular/{year}/{w}') for w in WEEKS}


@lru_cache(None)
def positions():
    return {pid: league.fantasy_position(p) for pid, p in Cache(api.S).get('players/nfl').items()}


def week(i, w):
    games = cached(i, f'matchups/{w}')
    if not games or len(games) != 12 or {g['roster_id'] for g in games} != TEAMS:
        raise ValueError('Missing matchup')
    return sorted(games, key=lambda g: g['roster_id'])


def rosters(i):
    rows = cached(i, 'rosters')
    if not rows or len(rows) != 12 or {r['roster_id'] for r in rows} != TEAMS:
        raise ValueError('Missing roster')
    return sorted(rows, key=lambda r: r['roster_id'])


def activity(weekly, rows, games, slots):
    """Previous regular season only. A change of team does not necessarily mean a trade."""
    seen, acquired, moved = {}, set(), set()
    empty = inactive = 0
    for w in WEEKS:
        for m in weekly[w]:
            starters = [p for p in m.get('starters') or [] if p and p != '0']
            empty += slots - len(starters)
            inactive += sum(scoring.games(games[w].get(p)) <= 0 for p in starters)
            for pid in m.get('players') or []:
                rid = m['roster_id']
                if pid in seen and seen[pid] != rid:
                    moved.add(pid)
                if pid not in seen and w > 1:
                    acquired.add(pid)
                seen[pid] = rid
    n = 12 * len(WEEKS) * slots
    filled = all(r.get('owner_id') for r in rows)
    managed = filled and 0 <= empty <= .01 * n and inactive <= .04 * n
    active = managed and len(acquired) >= 24 and len(moved) >= 6
    return dict(active=active, managed=managed, filled=filled, empty=empty / n,
                inactive=inactive / n, new=len(acquired), moved=len(moved))


def origin(src, tpl):
    """Use the old league's Week 17 matchup lists, never the renewed rosters."""
    L, inputs, lookup = tpl
    i = src['league_id']
    year = int(src['season'])
    if year != L.season:
        raise ValueError('Mismatched template year')
    rows = rosters(i)
    prior = activity({w: week(i, w) for w in WEEKS}, rows, stats(year), skill(src))
    _, slots = _finish(rows, cached(i, 'winners_bracket'))
    if sorted(slots) != list(range(1, 13)):
        raise ValueError('Missing prior finish')
    winter = week(i, 17)
    players = [p for m in winter for p in m.get('players') or []]
    owned = set(players)
    if len(owned) != len(players) or any(not m.get('players') for m in winter):
        raise ValueError('Incomplete winter')
    raw = []
    for t, m in enumerate(winter):
        taxi = set(rows[t].get('taxi') or [])
        for pid in m['players']:
            if pid in lookup:
                raw.append(dict(lookup[pid], owner=t, taxi=pid in taxi))
    prior['missing_winter'] = len(players) - len(raw)
    # Historical player files also list zero-stat future and retired players.
    fa = [x for x in L.fa_raw if x['pid'] not in owned and (x['team'] or x['n'] or x['hist'][0][1])]
    picks = {(year + 1, p['round'], p['roster_id'] - 1): p['owner_id'] - 1
             for p in cached(i, 'traded_picks') if int(p['season']) == year + 1}
    if any(o not in range(12) or v not in range(12) for (_, _, o), v in picks.items()):
        raise ValueError('Missing past pick owner')
    limits = Limits.from_league(src, lineup.parse_slots(src['roster_positions']))
    L = replace(L, roster_limits=limits, raw=raw, fa_raw=fa, draft_rounds=src['settings']['draft_rounds'],
                picks=picks)
    return L, inputs, slots.astype(int), winter, prior


def actual(target, L, winter, *, drafted=None):
    """Check the native scoreboard, then re-optimize under the reference league’s rules."""
    year, i = int(target['season']), target['league_id']
    if year != L.season + 1:
        raise ValueError('Mismatched target year')
    native = _selector(lineup.parse_slots(target['roster_positions']))
    common = _selector(L.slots)
    pos = positions()
    actuals = stats(year)
    fixed, moved, started, bank, points = np.zeros((5, 12))
    if drafted is not None:
        base, draft_starts, retained, reshuffled = np.zeros((4, 12))
        winter_ids = {p for m in winter for p in m['players']}

    def best(choose, pool):
        return sum(r['points'] for r in choose(pool))

    for w in WEEKS:
        def player(pid, raw=None):
            q = pos.get(pid)
            if raw is not None and year == 2024 and w == 11 and pid == '4381':
                q = 'QB'
            if q not in lineup.CORE + lineup.SOLO:
                if raw or (actuals[w].get(pid) or {}).get('pts_ppr'):
                    raise ValueError('Unmapped scorer')
                return None
            if raw is None:
                line = actuals[w].get(pid) or {}
                if q == 'TE':
                    line = dict(line, bonus_rec_te=line.get('rec', 0))
                raw = scoring.league_points(line, L.scoring)
            return dict(pos=q, points=raw)

        games = week(i, w)
        if drafted is not None:
            rostered = {p for m in games for p in m['players']}
        for t, m in enumerate(games):
            roster = m.get('players') or []
            scores = m.get('players_points') or {}
            if not roster or any(p not in scores for p in roster):
                raise ValueError('Missing weekly players')
            bank[t] += best(native, [v for pid in roster if (v := player(pid, scores[pid]))])
            points[t] += m['points']
            matched = {pid: v for pid in roster if (v := player(pid))}
            moved[t] += best(common, matched.values())
            started[t] += sum(matched[p]['points'] for p in m.get('starters') or [] if p in matched)
            if drafted is not None:
                # Separate leaving the league, changing teams and other arrivals.
                # A transfer may be a drop and claim. Snapshot data cannot tell.
                retained[t] += best(common, [v for p in winter[t]['players']
                                             if p in rostered and (v := player(p))])
                reshuffled[t] += best(common, [v for p, v in matched.items() if p in winter_ids])
                base[t] += best(common, [v for pid, v in matched.items() if pid not in drafted])
                draft_starts[t] += sum(matched[p]['points'] for p in m.get('starters') or []
                                       if p in matched and p in drafted)
            fixed[t] += best(common, [v for pid in winter[t]['players'] if (v := player(pid))])
    rows = rosters(i)
    checks = {}
    for vec, col in [(bank, 'ppts'), (points, 'fpts')]:
        official = [r['settings'][col] + r['settings'][col + '_decimal'] / 100 for r in rows]
        checks[col + '_gap'] = np.round(vec - official, 3)
    if drafted is not None:
        checks.update(actual_base=base, actual_draft=moved - base, draft_starts=draft_starts,
                      retained=retained, reshuffled=reshuffled)
    return dict(winter=fixed, actual=moved, starter=started, **checks)


def simulate(L, inputs, order, board, n, seed, variants, batches=2):
    slots = np.broadcast_to(order, (n, 12))
    old, new = paired_players(L, slots, board, inputs, seed)
    top = leaders(new)
    unlimited = replace(L, roster_limits=None)
    zero = [replace(p, level=0.) if p.nfl_team == 'WAIVER' else p for p in old]
    fixed = None
    for name in variants:
        roster = dict(winter=zero, old=old, revised=new, learn=new).get(name)
        if roster is None:
            rb, games = {'rb': (1.05, 1.), 'games': (1., 1.04), 'both': (1.05, 1.04)}[name]
            roster = adjust(new, top, rb=rb, games=games)
        result = ns.simulate_next(unlimited if name in ('winter', 'old') else L, roster, n, seed,
                                  batches=batches, without_rookies=name == 'winter', learn_starters=name == 'learn')
        mx = result.maxpf
        if name == 'revised':
            fixed = mx
        if name == 'learn':
            np.testing.assert_array_equal(mx, fixed)
        lo, hi = np.percentile(mx, [10, 90], axis=0)
        yield pd.DataFrame(dict(variant=name, pred=mx.mean(0), pf=result.pf.mean(0),
                                lo=lo, hi=hi, dispersion=mx.std(1).mean()))


def evaluate(a, d, tpl, board, n, seed, variants):
    L, inputs, order, winter, flags = origin(d[a['previous_league_id']], tpl)
    outcomes = actual(a, L, winter)
    flags.update(season=int(a['season']), ppr=a['scoring_settings']['rec'],
                 premium=a['scoring_settings'].get('bonus_rec_te', 0), skill=skill(a),
                 bench=a['roster_positions'].count('BN'), depth=L.roster_limits.active + L.roster_limits.taxi,
                 rounds=L.draft_rounds, taxi=L.roster_limits.taxi)
    return pd.concat([t.assign(**outcomes, **flags) for t in simulate(L, inputs, order, board, n, seed, variants)])


def control():
    """Use the peer protocol on Super Dynasty, outside all peer fits."""
    source = Cache(api.S)
    i, = [i for i, fmt in LEAGUES.items() if fmt == 'sf']
    a = source.get('league/' + i)
    prev = a['previous_league_id']
    prior = {prev: source.get('league/' + prev)}
    tpl = template(source, 2026)
    board = replay.board(*replay.download(api.S)[:2], 2026)
    with patch(__name__ + '.cached', lambda k, path: source.get(f'league/{k}/{path}')):
        frame = evaluate(a, prior, tpl, board, 1200, 17, VARIANTS)
    assert frame[['ppts_gap', 'fpts_gap']].abs().max().max() <= .025
    print(frame.groupby('variant')[['pred', 'pf', 'actual', 'winter', 'starter', 'active', 'empty',
                                    'inactive', 'new', 'moved']].mean().round(3).to_string())


def run(n, seed, forward=None, five=False):
    d = api.recall('discovery')
    ids = api.recall('peer_five' if five else 'peer_panel')
    group = [history(i, d) for i in ids]
    if len(ids) != len(set((h, d[i]['season']) for h, i in zip(group, ids))):
        raise ValueError('Repeated league-season')
    source = Cache(api.S)
    fp, mdd, _ = replay.download(source.root)
    tag = 'early' if forward else 'five' if five else 'regular'
    variants = VARIANTS
    if forward:
        from fit.peer_vintage import earlier
        frame = pd.read_parquet(forward)
        variants = ['winter', 'revised', 'both']
    root = api.C / f'{tag}-{seed}-{n}'
    root.mkdir(exist_ok=True, mode=0o700)
    reasons = Counter()
    models = {}
    for j, i in enumerate(ids):
        year = int(d[i]['season'])
        if year not in YEARS or (forward and year == 2026):
            continue
        out = root / f'{j}.csv'
        if out.exists():
            continue
        if year not in models:
            L, inputs, rows = template(source, year)
            if forward:
                inputs, counts = earlier(L, inputs, rows, frame)
                print(year, counts)
            models[year] = (L, inputs, rows), replay.board(fp, mdd, year)
        tpl, board = models[year]
        try:
            tab = evaluate(d[i], d, tpl, board, n, seed + j, variants)
        except ValueError as err:
            reasons[str(err)] += 1
            print(j + 1, year, str(err), flush=True)
            continue
        tab = tab.assign(history=group.index(group[j]), pair=j)
        tmp = out.with_suffix('.tmp')
        tab.to_csv(tmp, index=False)
        tmp.replace(out)
        print(j + 1, year, 'complete', flush=True)
    print('Excluded on this pass', reasons)
    if reasons:
        raise SystemExit('Incomplete sample. Check exclusions before summarizing.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--sims', type=int, default=400)
    ap.add_argument('--seed', type=int, default=1700)
    ap.add_argument('--forward', help='Earlier player forecasts from roster_forward.py for 2024–25')
    ap.add_argument('--control', action='store_true', help='Run the separate Super Dynasty control')
    ap.add_argument('--five', action='store_true', help='Run the separate five-round sensitivity')
    args = ap.parse_args()
    if args.forward and args.five:
        ap.error('Earlier player fits cover only 2024–25')
    if args.control:
        control()
    else:
        run(args.sims, args.seed, args.forward, args.five)
