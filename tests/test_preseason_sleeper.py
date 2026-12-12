"""Sleeper's projections before week 1 (Dec 12, 2026; fit/fit_role.py): QBs by role from Sleeper's projected throws,
skipped while Sleeper's entries carry no stats (the offseason), and the rescale over the NFL's players rather than the
league's rosters. A made-up 12-team league before week 1, no network.

  python -m pytest tests/test_preseason_sleeper.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))
import numpy as np

from maxpf import league as lg
from maxpf import model, sim
from maxpf.sim import Player

POS = ('QB', 'RB', 'WR', 'TE')
SEASON_STATS = {'QB': {'gp': 17, 'pass_yd': 3800, 'pass_td': 25, 'rush_yd': 150},
                'RB': {'gp': 17, 'rush_yd': 900, 'rec': 40, 'rec_yd': 300},
                'WR': {'gp': 17, 'rec': 80, 'rec_yd': 1000, 'rec_td': 6},
                'TE': {'gp': 17, 'rec': 55, 'rec_yd': 600, 'rec_td': 4}}
WEEK = {'QB': {'pass_att': 34, 'pass_yd': 240, 'pass_td': 1.6, 'rush_yd': 10},
        'RB': {'rush_yd': 60, 'rec': 2.5, 'rec_yd': 20},
        'WR': {'rec': 5, 'rec_yd': 65, 'rec_td': 0.4},
        'TE': {'rec': 3.5, 'rec_yd': 38, 'rec_td': 0.25}}


def offline(*args, **kwargs):
    raise OSError('offline')


class FakeSleeper:
    """A 12-team league before week 1. Every rostered player has a full past season; 20 more of each position sit
    unrostered with the same past. proj(pid, pos) gives Sleeper's week-1 stat line (None: no entry)."""

    def __init__(self, proj):
        self.proj = proj
        self.db = {}
        for q in POS:
            for t in range(32):
                self.db[f'{q}{t}'] = {'position': q, 'team': f'T{t}', 'full_name': f'{q} {t}', 'birth_date': '1998-01-01',
                                      'years_exp': 4}
        self.db['QB1']['team'] = 'T0'                 # QB0's backup

    def league(self, lid):
        return {'league_id': lid, 'name': 'Fake', 'season': '2026', 'status': 'in_season',
                'settings': {'last_scored_leg': 0, 'playoff_week_start': 15, 'playoff_teams': 6, 'draft_rounds': 5},
                'roster_positions': ['QB', 'RB', 'WR', 'TE', 'FLEX', 'BN'],
                'scoring_settings': {'pass_yd': 0.04, 'pass_td': 4, 'rush_yd': 0.1, 'rec': 0.5, 'rec_yd': 0.1, 'rec_td': 6}}

    def state(self):
        return {'season': '2026', 'season_type': 'pre', 'week': 0}

    def rosters(self, lid):
        return [{'roster_id': t + 1, 'owner_id': str(t), 'players': [f'{q}{t}' for q in POS],
                 'settings': {'wins': 0, 'losses': 0, 'fpts': 0, 'ppts': 0}} for t in range(12)]

    def users(self, lid):
        return [{'user_id': str(t), 'display_name': f'Team {t}'} for t in range(12)]

    def players(self):
        return self.db

    def season_stats(self, season, final=True):
        if season != 2025:
            return {}
        out = {pid: dict(SEASON_STATS[p['position']]) for pid, p in self.db.items()}
        out['QB0'] = {'gp': 4, 'pass_yd': 500, 'pass_td': 2, 'pass_int': 3}     # a backup last season, named the starter
        return out

    def week_stats(self, season, week, final=True):
        return {}

    def matchups(self, lid, week, final=False):
        return []

    def week_projections(self, season, week):
        out = {}
        for pid, p in self.db.items():
            x = self.proj(pid, p['position'])
            if x is not None:
                out[pid] = {'stats': x}
        return out

    def traded_picks(self, lid):
        return []


def load(proj):
    L = lg.load(FakeSleeper(proj), 'fake', fetch_csv=offline, fetch_bytes=offline)
    return L, {p.pid: p for p in L.players}


def qb_starter_others_backup(pid, pos):
    if pid in ('QB1', 'QB3'):
        return {}                                   # an entry without stats: Sleeper doesn't see him starting
    return dict(WEEK[pos])


def test_qbs_by_role_before_week_1():
    QR = model.params().get('qb_role_pre')
    assert QR, 'params.json has no qb_role_pre (run fit/fit_role.py)'
    L, P = load(qb_starter_others_backup)
    backup, starter, new_starter, no_stats = P['QB1'], P['QB2'], P['QB0'], P['QB3']
    assert abs(backup.p_first - QR['other']['p_first']) < 1e-9
    assert abs(backup.miss - QR['other']['miss_after_play']) < 1e-9
    assert starter.tier >= 1 and starter.avail_tier is None and starter.miss is None
    # no stats, and Sleeper names no other starter on his team: a gap in Sleeper's file, so the tier chain as before
    assert no_stats.miss is None and no_stats.avail_tier is None
    assert abs(no_stats.p_first - model.first_game(None, 'QB', no_stats.tier, week1=True)[0]) < 1e-9
    # last season's backup whom Sleeper projects to start: his level is low (tier 0), his availability a starter's
    assert new_starter.tier == 0 and new_starter.avail_tier == 1 and new_starter.miss is None
    assert abs(new_starter.p_first - model.first_game(None, 'QB', 1, week1=True)[0]) < 1e-9
    # and the simulation plays him on tier 1's chain, not tier 0's
    rng = np.random.default_rng(1)
    games = {}
    for at in (None, 1):
        q = Player(**{**new_starter.__dict__, 'avail_tier': at, 'p_lost': 0.0})
        games[at] = sim._availability([q], L.sim, rng, 4000).sum(axis=1).mean()
    assert games[1] > games[None] + 2, games


def test_no_qb_roles_while_sleeper_has_no_stats():
    # the offseason: Sleeper lists every player for week 1 with no stats, so no QB looks like a starter
    _, P = load(lambda pid, pos: {})
    for t in range(12):
        p = P[f'QB{t}']
        assert p.miss is None and p.avail_tier is None
        assert abs(p.p_first - model.first_game(None, 'QB', p.tier, week1=True)[0]) < 1e-9
        assert not p.week_mult                       # nothing usable to blend either


def test_rescale_over_the_nfl_not_the_rosters():
    # Sleeper likes the rostered receivers (0-11) more than the unrostered ones with the same past. Rescaled over the
    # league's rosters every rostered WR would sit at exactly our level; over the NFL's top players they move above it.
    def proj(pid, pos):
        x = dict(WEEK[pos])
        if pos == 'WR' and int(pid[2:]) >= 12:
            x = {k: v * 0.6 for k, v in x.items()}
        return x
    _, P = load(proj)
    mult = [P[f'WR{t}'].week_mult[1] for t in range(12)]
    assert min(mult) > 1.02, mult
