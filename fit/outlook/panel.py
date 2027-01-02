"""Offline, paired winter inputs. Only the last function reads target outcomes.

The format template supplies scoring, byes and starter slots. The peer supplies
rosters, limits, median games, divisions and outstanding picks. All persistent
rows (including anonymous ordinals) stay in the private cache.
"""
from dataclasses import replace
from functools import lru_cache

import numpy as np
import pandas as pd

from fit import move_grade, peer_replay as peer
from fit.draft_order import replay
from fit.outlook.sample import api, history, style
from fit.peer_drafts import draft_audit
from fit.peer_inputs import template
from fit.peer_vintage import earlier
from fit.roster_history import Cache
from maxpf import lineup, scoring


def specialists(L, i):
    """Match league.load's K and DEF pool, in the home scoring system.

    Use only the prior regular season, including rostered zeros and byes.
    The template itself has no weekly fantasy rosters to estimate this from.
    """
    if L.format['superflex']:
        return L
    pool = L.M_now.copy()
    pos = peer.positions()
    lines = peer.stats(L.season)
    for q in lineup.SOLO:
        scores = {}
        for w in peer.WEEKS:
            for m in peer.week(i, w):
                for pid in m.get('players_points') or {}:
                    if pos.get(pid) == q:
                        scores.setdefault(pid, []).append(scoring.league_points(lines[w].get(pid), L.scoring))
        means = sorted(np.mean(x) for x in scores.values() if len(x) >= 2)
        if means:
            pool[q] = float(np.mean(means[-12:]))
    return replace(L, M_now=pool)


class Panel:
    def __init__(self, name, vintage):
        self.data = api.recall('outlook_discovery')
        self.ids = api.recall('outlook_panels')[name]
        self.roots = [history(i, self.data) for i in self.ids]
        self.vintage = pd.read_parquet(vintage)
        self.source = Cache(api.S)
        self.fp, self.mdd, _ = replay.download(self.source.root)

    @lru_cache(None)
    def template(self, fmt, year):
        L, inputs, lookup = template(self.source, year, fmt)
        if year <= 2025:
            inputs, _ = earlier(L, inputs, lookup, self.vintage)
        return L, inputs, lookup

    @lru_cache(None)
    def board(self, year):
        return replay.board(self.fp, self.mdd, year)

    def case(self, j):
        target = self.data[self.ids[j]]
        prev = target['previous_league_id']
        source = self.data[prev]
        fmt = style(source)
        year = int(source['season']) + 1
        L, inputs, order, winter, flags = peer.origin(source, self.template(fmt, year))
        rows = peer.rosters(prev)
        div = move_grade._division(source, rows)
        L.sim = replace(L.sim, median_win=bool(source['settings'].get('league_average_match')), division=div)
        L = specialists(L, prev)
        meta = dict(fmt=fmt, season=year, history=self.roots.index(self.roots[j]), case=j, **flags,
                    rounds=L.draft_rounds, taxi=L.roster_limits.taxi, active_size=L.roster_limits.active)
        for k in ('ppts', 'fpts'):
            meta['last_' + k] = np.array([r['settings'][k] + r['settings'][k + '_decimal'] / 100 for r in rows])
        meta['firsts'] = np.bincount([L.picks.get((year, 1, t), t) for t in range(12)], minlength=12)
        return L, order, inputs, self.board(year), meta, winter

    def labels(self, j, L, winter):
        a = self.data[self.ids[j]]
        try:
            _, drafted, _ = draft_audit(a, {p for m in winter for p in m['players']})
        except ValueError:
            drafted = None
        result = peer.actual(a, L, winter, drafted=drafted)
        result['ok'] = (abs(result['ppts_gap']) <= .025) & (abs(result['fpts_gap']) <= .025)
        # Rescore actual lineups only if the teams used the same starter count.
        result['skill'] = peer.skill(a)
        result['shape'] = lineup.parse_slots(a['roster_positions']) == L.slots
        result['native_rec'] = a['scoring_settings']['rec']
        result['native_tep'] = a['scoring_settings'].get('bonus_rec_te', 0)
        result['same_owner'] = [p.get('owner_id') == r.get('owner_id')
                                for p, r in zip(peer.rosters(a['previous_league_id']), peer.rosters(a['league_id']))]
        try:
            grade = move_grade.labels(a)
        except ValueError:
            result.update(playoffs=np.nan, top1=np.nan, top3=np.nan, wins=np.nan)
        else:
            result.update(playoffs=grade['playoffs'], top1=grade['slot'] <= 1,
                          top3=grade['slot'] <= 3, wins=grade['wins'])
        return result
