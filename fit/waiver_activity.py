"""Week 8–14 activity by entering record, on the anonymous peer replay panel.

Run python -m fit.waiver_activity after caching peer_rookies and transactions
for legs 0 through 14. Reads private caches only. No team-level output.

Use native records (including median wins) and points as the tiebreaker.
This is a standings proxy, independent of division or draft-order rules.
First ownership starts with the prior archive and follows completed trades.
Neither ownership nor lagging in the standings establishes an intent to lose.

'adds' counts successful player pickups in each window. 'initiated' further
requires the request to have been submitted in that window. 'bought' and
'sold' count traded players, not picks. 'fresh_pf' removes this window's
pickups from the actual weekly roster and reoptimizes under common rules.
'claim_pf' removes all still-held acquisitions since Week 2 as of the Sunday
cutoff, including the fresh subset. They are not additive. 'maiden' counts
league debuts excluding prior winter rosters and the completed rookie draft.
"""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
import json

import numpy as np
import pandas as pd

from fit.roster_churn import _selector
from maxpf import league, lineup, scoring
from maxpf.desk_names import LEAGUES


def window(year, week):
    """Tuesday after the prior Monday game until Sunday 17 UTC. Sleeper legs
    can include the next Wednesday's waivers so use completion timestamps.
    """
    labor = date(year, 9, 1)
    labor += timedelta(days=(-labor.weekday()) % 7)
    start = datetime(year, 9, labor.day + 1, 12, tzinfo=timezone.utc) + timedelta(weeks=week - 1)
    stop = start + timedelta(days=5, hours=5)
    return int(start.timestamp() * 1000), int(stop.timestamp() * 1000)


def standings(games, median):
    """Head-to-head wins plus half for ties, with a second result vs median when applicable."""
    points = np.array([m['points'] for m in games])
    pairs = defaultdict(list)
    for j, m in enumerate(games):
        pairs[m['matchup_id']].append(j)
    wins = np.zeros(len(games))
    for a, b in pairs.values():
        wins[a] = .5 + .5 * np.sign(points[a] - points[b])
        wins[b] = 1 - wins[a]
    if median:
        wins += .5 + .5 * np.sign(points - np.median(points))
    return wins, points


class Tracking:
    """Roll completed transactions forward in time, including drops and trades."""
    def __init__(self, year, picks, transactions):
        self.year = year
        self.first = {p['roster_id']: p['owner_id'] for p in picks
                      if int(p['season']) == year + 1 and p['round'] == 1}
        self.claims = {}
        completed = {t['transaction_id']: t for t in transactions if t['status'] == 'complete'}
        self.queue = sorted(completed.values(), key=lambda t: t['status_updated'], reverse=True)
        self.broken = 0

    def through(self, stop, *, start=None):
        counts = defaultdict(lambda: defaultdict(int))
        while self.queue and self.queue[-1]['status_updated'] < stop:
            t = self.queue.pop()
            for p in t.get('draft_picks') or []:
                original = p['roster_id']
                if int(p['season']) == self.year + 1 and p['round'] == 1:
                    if self.first.get(original, original) != p['previous_owner_id']:
                        self.broken += 1
                    self.first[original] = p['owner_id']
            for pid, rid in (t.get('drops') or {}).items():
                self.claims.pop(pid, None)
                if t['type'] == 'trade':
                    counts[rid]['sold'] += 1
            for pid, rid in (t.get('adds') or {}).items():
                self.claims.pop(pid, None)
                if t['type'] in ('free_agent', 'waiver'):
                    counts[rid][t['type']] += 1
                    if start is not None and t['created'] >= start:
                        counts[rid]['initiated'] += 1
                    if t['status_updated'] >= window(self.year, 2)[0]:
                        self.claims[pid] = rid, t['status_updated']
                elif t['type'] == 'trade':
                    counts[rid]['bought'] += 1
        return counts


def evaluate(year, cfg, control, weekly, winter, drafted, tracking, positions, stats, rules, rosters, *, native=False):
    choose = _selector(lineup.parse_slots(rules['roster_positions']))
    scoring_rules = league.forecast_scoring(rules)
    median = bool(cfg['settings'].get('league_average_match'))
    wins, pf, best = np.zeros((3, 12))
    seen = winter | drafted
    results = []
    for w in range(1, 15):
        games = weekly[w]
        start, stop = window(year, w)
        tracking.through(start)
        owns = {i: tracking.first.get(i, i) == i for i in range(1, 13)}
        counts = tracking.through(stop, start=start)
        prior = best.copy()
        order = np.lexsort((-pf, -wins))
        ranks = order.argsort() + 1
        if w == 8:
            entering = ranks
        current = set()
        for j, m in enumerate(games):
            rid = j + 1
            if m['roster_id'] != rid:
                raise ValueError('Wrong matchup order')
            players = m['players']
            current.update(players)
            rows = {}
            for pid in players:
                pos = positions.get(pid)
                if native and pos in lineup.CORE + lineup.SOLO:
                    # Local Super Dynasty needs the same TE adjustment as roster_history.
                    bonus = scoring_rules.get('bonus_rec_te', 0) - cfg['scoring_settings'].get('bonus_rec_te', 0)
                    adj = bonus * (stats[w].get(pid) or {}).get('rec', 0) if pos == 'TE' else 0
                    rows[pid] = dict(pos=pos, points=m['players_points'][pid] + adj)
                    continue
                if pos not in lineup.CORE:
                    continue
                line = stats[w].get(pid) or {}
                if pos == 'TE':
                    line = dict(line, bonus_rec_te=line.get('rec', 0))
                rows[pid] = dict(pos=pos, points=scoring.league_points(line, scoring_rules))

            def score(exclude):
                return sum(x['points'] for x in choose([p for pid, p in rows.items() if pid not in exclude]))

            total = score(set())
            best[j] += total
            if w < 8 or not control.valid.iloc[j]:
                continue
            recent = {p for p in players if p in tracking.claims and tracking.claims[p][0] == rid}
            fresh = {p for p in recent if tracking.claims[p][1] >= start}
            maiden = set(players) - seen
            additions = counts[rid]
            results.append(dict(week=w, year=year, rank=ranks[j], own=owns[rid],
                                bottom=entering[j] > 9, games_back=(wins[order[5]] - wins[j]) / (1 + int(median)),
                                prior=prior[j] / (w - 1), expected=control.pred.iloc[j],
                                waiver=additions['waiver'], free=additions['free_agent'],
                                adds=additions['waiver'] + additions['free_agent'],
                                initiated=additions['initiated'], bought=additions['bought'], sold=additions['sold'],
                                maiden=len(maiden), maiden_pf=total - score(maiden),
                                held=len(recent), claim_pf=total - score(recent),
                                fresh_pf=total - score(fresh)))
        seen.update(current)
        added, scored = standings(games, median)
        wins += added
        pf += scored
    official = [r['settings']['wins'] + .5 * r['settings']['ties'] for r in rosters]
    np.testing.assert_allclose(wins, official)
    np.testing.assert_allclose(best, control.actual, atol=.011)
    return pd.DataFrame(results)


def read(five=False):
    from fit.peer_drafts import draft_audit
    from fit.peer_sample import api, cached, history
    from fit.peer_replay import week, rosters

    def local(key):
        return json.loads((api.S / (key.replace('/', '_') + '.json')).read_text())

    @lru_cache(None)
    def stats(year):
        return {w: local(f'stats/nfl/regular/{year}/{w}') for w in range(1, 15)}

    positions = {pid: league.fantasy_position(p) for pid, p in local('players/nfl').items()}
    ref, = [i for i, label in LEAGUES.items() if label == 'sf']
    rules = local('league/' + ref)
    d = api.recall('discovery')
    ids = api.recall('peer_five' if five else 'peer_panel')
    tag = 'five' if five else 'regular'
    keys = [history(i, d) for i in ids]
    samples = []
    for j, lid in enumerate(ids):
        control = pd.read_csv(api.C / f'draft-{tag}-1700-400' / f'{j}.csv')
        if not control.active.all():
            continue
        control['valid'] = (control.ppts_gap.abs() <= .025) & (control.fpts_gap.abs() <= .025)
        a = d[lid]
        year, prev = int(a['season']), a['previous_league_id']
        winter = {p for m in week(prev, 17) for p in m['players']}
        draft, _, _ = draft_audit(a, winter)
        transactions = [tx for w in range(15) for tx in cached(lid, f'transactions/{w}')]
        track = Tracking(year, cached(prev, 'traded_picks'), transactions)
        weekly = {w: week(lid, w) for w in range(1, 15)}
        case = evaluate(year, a, control, weekly, winter, set(draft), track, positions, stats(year), rules,
                        rosters(lid))
        samples.append(case.assign(pair=j, history=keys.index(keys[j]), broken=track.broken))
    return pd.concat(samples, ignore_index=True)


OUTCOMES = ['adds', 'initiated', 'waiver', 'free', 'maiden', 'maiden_pf', 'held', 'fresh_pf', 'claim_pf', 'sold', 'bought']


def contrast(data):
    """Within-league-week comparison, then average leagues within each season."""
    side = np.where(data['rank'] > 6, 'outside', 'inside')
    cells = data.groupby(['year', 'pair', 'week', side])[OUTCOMES].mean().unstack()
    diff = cells.xs('outside', axis=1, level=1) - cells.xs('inside', axis=1, level=1)
    return diff.groupby(level=[0, 1]).mean()


def adjusted(data, *, ownership=False):
    """OLS with league-week intercepts, conditioning on preseason and prior MaxPF.
    Descriptive only. Previously acquired players can contribute to both controls and outcomes.
    """
    reg = data.assign(outside=(data['rank'] > 6).astype(float))
    fields = ['outside', 'expected', 'prior']
    if ownership:
        reg = reg.assign(kept=reg.own.astype(float), interaction=reg.own * reg.outside)
        fields += ['kept', 'interaction']
    x = reg[fields + OUTCOMES] - reg.groupby(['pair', 'week'])[fields + OUTCOMES].transform('mean')
    coef = np.linalg.lstsq(x[fields], x[OUTCOMES], rcond=None)[0]
    return pd.Series(coef[-1 if ownership else 0], index=OUTCOMES)


def by_incentive(data):
    """Does the association with keeping a first differ for the bottom half?
    Preserve linked histories together when estimating uncertainty.
    """
    def estimate(rows):
        gap = rows.groupby([rows['rank'] > 6, 'own']).adds.mean().unstack('own')
        delta = gap[True] - gap[False]
        return pd.Series(dict(inside=delta.loc[False], outside=delta.loc[True],
                              difference=delta.loc[True] - delta.loc[False],
                              adjusted_difference=adjusted(rows, ownership=True)['adds']))

    point = estimate(data)
    omit = pd.DataFrame([estimate(data[data.history != h]) for h in data.history.unique()])
    se = omit.std(ddof=0) * np.sqrt(len(omit) - 1)
    return pd.DataFrame(dict(gap=point, se=se))


def report(data):
    print('Linked histories', data.history.nunique(), 'league-seasons', data.pair.nunique(),
          'team-seasons', len(data) // 7, 'team-weeks', len(data),
          'broken first-round chains', data.groupby('pair').broken.first().sum())
    participants = data.assign(group=np.where(data['rank'] <= 6, 'inside', 'outside'))
    rates = participants.groupby(['year', 'pair', 'week', 'group'])[OUTCOMES].mean().groupby(level=[0, 1, 3]).mean()
    print('Mean weekly rates by rank entering the week')
    print(rates.groupby(level=[0, 2]).mean().round(3).to_string())
    print('Equal-year weekly rates')
    print(rates.groupby(level=[0, 2]).mean().groupby(level=1).mean().round(3).to_string())
    gaps = contrast(data)
    if data.year.nunique() > 1:
        # Keep each linked history together across years. Does not account
        # for cross-league managers or common NFL shocks.
        linked = gaps.join(data.groupby(['year', 'pair']).history.first())
        omit = pd.DataFrame([linked.loc[linked.history != h, OUTCOMES].groupby(level=0).mean().mean()
                             for h in linked.history.unique()])
        se = omit.std(ddof=0) * np.sqrt(len(omit) - 1)
        print('Outside minus inside, equal years, linked-history jackknife SE')
        print(pd.DataFrame(dict(gap=gaps.groupby(level=0).mean().mean(), se=se)).round(3).to_string())
    print('Number of league-seasons with less outside the top six')
    print((gaps < 0).sum().to_string())
    print('Outside minus inside, adjusted for strength')
    print(adjusted(data).round(3).to_string())
    print('Fixed bottom three after Week 7 vs other nine, equal seasons')
    fixed = data.groupby(['year', 'pair', 'bottom'])[OUTCOMES].mean()
    print(fixed.groupby(level=[0, 2]).mean().groupby(level=1).mean().round(3).to_string())
    clean = participants[participants.broken == 0]
    print('Pooled by entering rank and next first, intact chains only',
          clean.pair.nunique(), 'league-seasons and', clean.history.nunique(), 'histories')
    groups = clean.groupby(['group', 'own'])
    print(groups[OUTCOMES].mean().assign(team_weeks=groups.size()).round(3).to_string())
    print('Adds when holding own first minus having traded it, linked-history jackknife SE')
    print(by_incentive(clean).round(3).to_string())
    print('Pooled sensitivity by normalized margin to sixth, at least two games back')
    print(data.groupby(data.games_back >= 2)[OUTCOMES].mean().round(3).to_string())


def local_activity():
    """Grade our 2026 leagues separately using their own lineup and scoring settings."""
    from fit.peer_sample import api, cached
    from fit.peer_replay import positions, stats
    from fit.roster_history import Cache
    source = Cache(api.S)
    for i, fmt in LEAGUES.items():
        cfg = source.get('league/' + i)
        if int(cfg['season']) != 2026:
            raise ValueError('Expected the 2026 reference league')
        prev = cfg['previous_league_id']
        weekly = {w: sorted(source.get(f'league/{i}/matchups/{w}'), key=lambda g: g['roster_id']) for w in range(1, 15)}
        roster = sorted(source.get(f'league/{i}/rosters'), key=lambda g: g['roster_id'])
        winter = {p for m in source.get(f'league/{prev}/matchups/17') for p in m['players']}
        picks = {p['player_id'] for p in source.get(f"draft/{cfg['draft_id']}/picks")}
        transfers = [tx for w in range(15) for tx in cached(i, f'transactions/{w}')]
        tracking = Tracking(2026, source.get(f'league/{prev}/traded_picks'), transfers)
        control = pd.read_csv(api.C / 'movement-local-17-900' / f'{fmt}2026.csv')
        control = control[control.variant == 'base'].rename(columns={'verified':'valid', 'mx':'pred'})
        table = evaluate(2026, cfg, control, weekly, winter, picks, tracking, positions(),
                         stats(2026), cfg, roster, native=True)
        print(fmt, '2026 by entering rank')
        print(table.groupby(np.where(table['rank'] <= 6, 'inside', 'outside'))[OUTCOMES].mean().round(3).to_string())


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local', action='store_true')
    if p.parse_args().local:
        local_activity()
        raise SystemExit
    for supplemental in (False, True):
        print('Five-round supplement' if supplemental else 'Main panel')
        report(read(supplemental))
