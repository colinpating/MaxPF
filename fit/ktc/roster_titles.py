"""Five-season lineup value points for the trade-check page.

Inputs, from the folder it runs in: the projections from dynasty_title.py for each league (dynasty_title.csv in Super
Dynasty's scoring, dynasty_title_1qb.csv in Die Nasty's) after one_method.py updates veteran values.
recal.py preserves those rows, recalibrates the baseline and discounts later seasons. Other inputs include KTC's
values in each league's format (ktc_2026-11-30.csv by compare_ktc.load_ktc: superflex with one TE premium in Super
Dynasty, 1QB in Die Nasty) and the veterans what KTC pays is fit on (compare_ktc.py's ktc_vs_dynasty_title_tep.csv and
ktc_vs_dynasty_title_1qb.csv). Each player's and pick's gap is his KTC value minus that curve at his title odds,
rookies included (they are left out of the fit only). Rosters come from the MaxPF page's latest.json
(tools/publish.py); draft picks, with their title odds, from pick_values.py (pick_values.json beside the projections,
if it is there).

Every season after 2027 counts 8% less a year, players and picks alike (recal.discount; Colin, Nov 30, 2026).

Picks are named the way KTC names them, by the expected spot in the round: Early (1-4), Mid (5-8), Late (9-12), e.g.
"2027 Mid 1st (Rb Factory)" for a pick expected at 1.06, and take KTC's value for that tier.

Each league also carries its trades this season (from MaxPF's latest.json, tools/publish.py), mapped to the page's
players and picks, for loading as examples as they happened.

Each league also carries the contender edge (fit/leagues/<league>_contender.json, from MaxPF's fit/contender.py):
the title odds a point adds by the team's preseason rank, against an average team. The page applies it to 2027 at the
team's projected 2027 rank, as a line under the trade, and leaves the headline in the average team's terms.

Rookies of the 2025 and 2026 classes with fewer than 4 NFL games take the prospect model's projection instead
(prospect_recent.py, rookie_shares.py; Nov 30, 2026, Colin: "fix Mendoza and rookie problems"): its title odds over
their first five seasons, each after the first counting 8% less (three until Dec 7, 2026), spread over 2027-31 the way
past draftees' careers went at their position. From 4 games on,
their NFL play: blending the prospect model in after that, fading as games pile up, was tested held out and didn't help
(see README).

A player needs 4 games over 2025-26 to be valued from his NFL play (the held-out check had the same floor); fewer and he shows as
unvalued rather than taking a projection from one or two games.

usage: python3 roster_titles.py <latest.json> <out.json>
"""
import json
import os
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent))
import nflweek
AGE_DIR = Path(os.environ.get('KTC_AGE_DIR', HERE))

import boosted
import recal
from compare_ktc import KTC_FILE, at, canon, load_ktc, pays

MIN_GAMES = 4
norm = lambda s: re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', re.sub(r"[^a-z ]", '', str(s).lower())).strip()


def league_values(suf):
    key = 'sf' if suf == '' else '1qb'
    O, cal, cell = recal.apply(pd.read_csv(f'dynasty_title{suf}.csv'), pd.read_csv(f'dynasty_title_check{suf}.csv'),
                               f'{HERE}/replay_title_odds_{key}.csv', f'{AGE_DIR}/season_age_{key}.json')
    return recal.discount(O)


ORD = {1: '1st', 2: '2nd', 3: '3rd', 4: '4th', 5: '5th'}
PICKS = None


def pick_rows(L, key):
    """The league's picks as rows of the page: 'PICK' for the position, the original team in the name."""
    global PICKS
    if PICKS is None:
        try:
            PICKS = json.load(open('pick_values.json'))
        except FileNotFoundError:
            PICKS = {}
    out = []
    w = recal.weights(range(L['season'] + 1, L['season'] + 6))
    for p in PICKS.get(key, {}).get('picks', []):
        r = p['round']
        t = [round(v * x, 2) for v, x in zip(p['t'], w)]          # the same discount as the players'
        tier = tier_of(p['exp'])
        row = {'n': f"{p['season']} {tier} {ORD[r]} ({L['teams'][p['frm']]})", 'p': 'PICK', 'o': p['owner'], 't': t, 't5': round(sum(t), 1),
               'season': p['season'], 'rd': r, 'frm': p['frm'],
                    'x': f"{r}.{round(p['exp']):02d}", 'lo': f"{r}.{p['lo']:02d}", 'hi': f"{r}.{p['hi']:02d}"}
        kp = KTC_PICKS[key].get((p['season'], tier, r))            # KTC's value for the tier, in the league's format
        if kp is not None:
            row['k'] = kp
        out.append(row)
    return out


def league_trades(L, rows):
    """The league's trades this season (MaxPF's latest.json, newest first) in the page's terms: each player or pick that
    moved as a page id with the team it went to and came from; what the page can't value (a player no longer rostered,
    a kicker, a pick from a draft already held) as a label."""
    by_pid = {r['pid']: f"{r['name']}|{r['pos']}" for r in L['rosters'] if r['pos'] in ('QB', 'RB', 'WR', 'TE')}
    ids = {f"{z['n']}|{z['p']}" for z in rows}
    picks = {(z['season'], z['rd'], z['frm']): f"{z['n']}|PICK" for z in rows if z['p'] == 'PICK'}
    out = []
    for t in L.get('trades') or []:
        items, other = [], []
        for m in t['moves']:
            i = by_pid.get(m['pid'])
            if i in ids and m['to'] is not None and m['from'] is not None:
                items.append({'id': i, 'to': m['to'], 'from': m['from']})
            else:
                other.append({'label': f"{m['name']} ({m['pos'] or '?'})", 'to': m['to'], 'from': m['from']})
        for d in t['picks']:
            i = picks.get((d['season'], d['round'], d['orig']))
            if i and d['to'] is not None and d['from'] is not None:
                items.append({'id': i, 'to': d['to'], 'from': d['from']})
            else:
                orig = L['teams'][d['orig']] if d['orig'] is not None else '?'
                other.append({'label': f"{d['season']} {ORD.get(d['round'], str(d['round']) + 'th')} ({orig})", 'to': d['to'], 'from': d['from']})
        if items or other:
            out.append({'when': t['when'], 'teams': t['teams'], 'items': items, 'other': other})
    return out


# rookies with fewer than 4 NFL games: the prospect model's title odds over their first five seasons (each after the first
# counting 8% less), spread over 2027-31 by how past draftees' careers went at their position (rookie_shares.py), each
# season then discounted like everyone's
PROSPECTS = pd.read_csv(os.environ.get('PROSPECTS_FILE') or f'{HERE}/current/prospect_recent.csv')   # refresh.sh's (the first: prospect_recent_2026-11-30.csv)
PROSPECTS['key'] = PROSPECTS.player.map(lambda v: re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', re.sub(r"[^a-z ]", '', str(v).lower())).strip())
SHARES = {k: json.load(open(f'{HERE}/rookie_shares_{k}.json'))['shares'] for k in ('sf', '1qb')}


def prospect_value(name, pos, key, yrs):
    m = PROSPECTS[(PROSPECTS.key == norm(name)) & (PROSPECTS.pos == pos)]
    if len(m) != 1 or pos not in SHARES[key]:
        return None
    r = m.iloc[0]
    sh = SHARES[key][pos]['share']
    w = recal.weights([c[1:] for c in yrs])
    t = []
    for c, wt in zip(yrs, w):
        s = int(c[1:]) - int(r.draft_class) + 1            # his NFL season number in that year
        t.append(round(float(r['title_' + key]) * (sh[s - 1] if 1 <= s <= len(sh) else 0.0) * wt, 2))
    return {'t': t, 't5': round(sum(t), 1), 'src': 'prospect', 'pick': None if pd.isna(r.pick) else int(r.pick), 'cls': int(r.draft_class)}


def tier_of(spot):
    """KTC's names for a pick's place in its round: Early (1-4), Mid (5-8), Late (9-12), by the expected spot."""
    s = round(spot)
    return 'Early' if s <= 4 else ('Mid' if s <= 8 else 'Late')


# KTC's pick values, superflex and 1QB: every tier of rounds 1-4, 2027-29 (ktc_2026-11-30.csv)
KTC_PICKS = {}
for _lg in ('sf', '1qb'):
    _kp = load_ktc(_lg, 0)
    _kp = _kp[_kp.pos == 'PICK']
    KTC_PICKS[_lg] = {(int(a), b, int(c)): int(v) for a, b, c, v in zip(_kp.season, _kp.tier, _kp['round'], _kp.ktc)}


def main():
    latest, out = sys.argv[1:3]
    D = json.load(open(latest))
    kf = pd.read_csv(KTC_FILE, usecols=lambda c: c == 'scraped', nrows=1)
    cut = nflweek.current()
    nflweek.check_snapshot(D, cut)
    week = cut.week
    res = {'asof': D['generated'][:10], 'week': week, 'boost': boosted.share_at(week), 'built': datetime.now(ZoneInfo('America/Phoenix')).strftime('%Y-%m-%d'),   # Colin's day
           'ktc_asof': kf.scraped.iloc[0][:10] if 'scraped' in kf else re.search(r'\d{4}-\d\d-\d\d', KTC_FILE).group(0), 'leagues': []}
    if cut.complete or cut.season != 2026:
        res.update(season=cut.season, complete=cut.complete, trained_through=cut.through)
    for L in D['leagues']:
        sf = 'superflex' in L['slots']
        key = 'sf' if sf else '1qb'
        O = league_values('' if sf else '_1qb')
        # KTC in the league's format, and what it pays for title odds (the curve through its veterans, compare_ktc.py)
        K = load_ktc(key, 1 if sf else 0)
        K = K[K.pos != 'PICK'].drop_duplicates(['key', 'pos'], keep=False)
        kv = {(k, p): int(v) for k, p, v in zip(K.key, K.pos, K.ktc)}
        G = pd.read_csv('ktc_vs_dynasty_title_tep.csv' if sf else 'ktc_vs_dynasty_title_1qb.csv')
        curve = pays(G.title5, G.ktc)
        gap = lambda k, t5: int(round(k - float(at(curve, t5))))
        noktc = []
        yrs = [c for c in O.columns if re.fullmatch(r't20\d\d', c)]
        if yrs != [f't{y}' for y in cut.years]:
            raise ValueError('Player values do not match the MaxPF window')
        by_id = O.set_index('player_id')
        O['key'] = O.name.map(norm)
        by_name = O.drop_duplicates(['key', 'pos'], keep=False).set_index(['key', 'pos'])
        rows, unmatched = [], []
        for r in L['rosters']:
            if r['pos'] not in ('QB', 'RB', 'WR', 'TE'):
                continue
            x = None
            if r.get('gsis') and r['gsis'] in by_id.index:
                x = by_id.loc[r['gsis']]
            elif (norm(r['name']), r['pos']) in by_name.index:
                x = by_name.loc[(norm(r['name']), r['pos'])]
            row = {'n': r['name'], 'p': r['pos'], 'nfl': r['nfl'], 'o': r['owner'], 'age': r.get('age'),
                   'r': 1 if (r.get('yexp') or 0) == 0 else 0, 's': r.get('status') or ''}
            if x is None:
                row.update(f='none', g=0)
                unmatched.append(r['name'])
            else:
                g = int(x.g + x.g_prev)
                row.update(age=float(x.age), g=g)
                if g < MIN_GAMES:
                    row['f'] = 'few'
                else:
                    row['t'] = [round(float(x[c]), 2) for c in yrs]
                    row['t5'] = round(float(x.title5), 1)
            if row.get('f'):                          # too few NFL games: a 2025 or 2026 rookie takes the prospect model's
                pv = prospect_value(r['name'], r['pos'], 'sf' if sf else '1qb', yrs)
                if pv:
                    row.pop('f'); row.update(pv)
                    if r['name'] in unmatched:
                        unmatched.remove(r['name'])
            k = kv.get((canon(r['name']), r['pos']))
            if k is None:
                noktc.append(r['name'])
            else:
                row['k'] = k
                if row.get('t5') is not None:
                    row['gap'] = gap(k, row['t5'])
            rows.append(row)
        prow = pick_rows(L, key)
        if PICKS[key].get('historical_first'):
            res['historical_first'] = True
        if {p['season'] for p in prow} != set(cut.years[:2]):
            raise ValueError('Draft values do not match the MaxPF window')
        # KTC's pick values sit at the average of their tier here: the mean over its four spots of each spot's title
        # odds, discounted the same way (a 2028 pick's player starts in 2028); 2029 picks have no title odds yet
        kpicks = []
        if PICKS.get(key):
            w = recal.weights(cut.years)
            for (season, tier, rnd), kp in sorted(KTC_PICKS[key].items()):
                spots = PICKS[key].get(f'spots_{season}')
                if not spots:
                    continue
                lag = season - cut.years[0]
                first = 12 * (rnd - 1) + {'Early': 0, 'Mid': 4, 'Late': 8}[tier]
                vals = [sum(spots[i][h] * w[h + lag] for h in range(5 - lag)) for i in range(first, first + 4)]
                t5 = round(float(np.mean(vals)), 1)
                kp_row = {'n': f'{season} {tier} {ORD[rnd]}', 'k': kp, 't5': t5, 'gap': gap(kp, t5)}
                now = PICKS[key].get(f'spots_{season}_now')       # 2027: in today's consensus order, before the NFL draft
                if now:
                    kp_row['t5_now'] = round(float(np.mean([sum(now[i][h] * w[h + lag] for h in range(5 - lag)) for i in range(first, first + 4)])), 1)
                if lag:                                           # a later pick's own five seasons, past 2031 too, for the 2027-or-2028 card
                    wa = recal.weights(range(cut.years[0], cut.years[-1] + 1 + lag))
                    kp_row['t5_all'] = round(float(np.mean([sum(spots[i][h] * wa[h + lag] for h in range(5)) for i in range(first, first + 4)])), 1)
                kpicks.append(kp_row)
        for z in prow:
            if 'k' in z:
                z['gap'] = gap(z['k'], z['t5'])
        rows += prow
        rows.sort(key=lambda z: -(z.get('t5') or -1))
        trades = league_trades(L, rows)
        lineup = {'QB': 0, 'RB': 0, 'WR': 0, 'TE': 0, 'FLEX': 0, 'SFLEX': 0}
        for part in L['slots'].split(','):
            n, what = part.strip().split(' ', 1)
            key = {'flex': 'FLEX', 'superflex': 'SFLEX'}.get(what.strip(), what.strip())
            if key in lineup:
                lineup[key] += int(n)
        # the contender edge from the replays (fit/contender.py): title odds per point by preseason rank, against average
        cj = f"{HERE.parent}/leagues/{'superflex' if sf else '1qb'}_contender.json"
        contend = json.load(open(cj))['multiplier'] if os.path.exists(cj) else None
        # MaxPF's next-season simulation as rosters stand (tools/publish.py): each team's playoff and title odds and where
        # its own pick in the draft after lands, for the page's contend-or-rebuild card
        nx = L.get('next') or {}
        mnext = {'season': L['season'] + 1, 'asof': (L.get('updated') or D['generated'])[:10],
                 'rows': [{'i': r['i'], 'playoffs': r['playoffs'], 'title': r.get('title'), 'exp_pick': r['exp_pick']} for r in nx['rows']]} if nx.get('rows') else None
        res['leagues'].append({'key': 'sf' if sf else '1qb', 'name': L['name'], 'slots': L['slots'], 'lineup': lineup, 'me': L['me'],
                               'contend': contend, 'ktc_picks': kpicks, 'trades': trades, 'maxpf_next': mnext,
                               'teams': L['teams'], 'years': [int(c[1:]) for c in yrs], 'disc': recal.DISCOUNT, 'players': rows,
                               'ktc': 'KTC TE+' if sf else 'KTC 1QB',
                               'curve': {'x': [round(float(v), 3) for v in curve[0]], 'y': [int(round(v)) for v in curve[1]], 'n': len(G)}})
        v = [z for z in rows if 't5' in z and z['p'] != 'PICK']
        print(f"{L['name']}: {len(rows)} players, {len(v)} valued, {sum(z.get('src') == 'prospect' for z in rows)} from the prospect model, {sum(z.get('f') == 'few' for z in rows)} with few games, "
              f"{len(unmatched)} without NFL games in {cut.season-1}-{cut.season} ({', '.join(unmatched[:12])}{'...' if len(unmatched) > 12 else ''})")
        print(f"   KTC ({'superflex TE+' if sf else '1QB'}): {sum('k' in z for z in rows if z['p'] != 'PICK')} players and {sum('k' in z for z in prow)} of {len(prow)} picks; "
              f"not in KTC's list: {', '.join(noktc)}; the curve through {len(G)} veterans, at 0/1/5/10/20 title odds "
              f"{', '.join(str(int(round(float(at(curve, x))))) for x in (0, 1, 5, 10, 20))}")
        tot = pd.DataFrame(v).groupby('o').t5.sum().sort_values(ascending=False)
        print('   five-season title odds by team:', ', '.join(f"{L['teams'][i]} {s:.0f}" for i, s in tot.items()))
        mine = sorted([z for z in v if z['o'] == L['me']], key=lambda z: -z['t5'])
        print('   yours:', ', '.join(f"{z['n']} {z['t5']}" for z in mine[:14]))
    json.dump(res, open(out, 'w'), separators=(',', ':'))
    print('wrote', out)


if __name__ == '__main__':
    main()
