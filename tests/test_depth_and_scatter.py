"""Dec 13, 2026 (fit/replay/README.md, "Fixing the adding-up and deep-bench games"): games counted as the fit counts
them (a stat line, not a snap), game-scatter tables read at each player's level / position average, and deep-bench
backs, receivers and tight ends by the role Sleeper's projection gives them. No network.

  python -m pytest tests/test_depth_and_scatter.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir))
sys.path.insert(0, HERE)
import numpy as np

from maxpf import league as lg
from maxpf import model, sim
from maxpf import scoring as sc
from maxpf.sim import Player
from test_preseason_sleeper import FakeSleeper, WEEK, offline


# ---------------------------------------------------------------- games counted as the fit counts them

def test_stat_line_needs_more_than_a_snap():
    assert not sc.stat_line({})
    assert not sc.stat_line({'gp': 0, 'rec_tgt': 1})
    assert not sc.stat_line({'gp': 1, 'gms_active': 1, 'off_snp': 3, 'st_snp': 14, 'tm_off_snp': 60, 'pos_rank_ppr': 200})
    assert sc.stat_line({'gp': 1, 'st_snp': 14, 'st_tkl_solo': 1})          # a special-teams tackle is a stat line
    assert sc.stat_line({'gp': 1, 'off_snp': 20, 'rec_tgt': 1})              # a target without a catch too
    assert sc.stat_line({'gp': 1, 'off_snp': 30, 'penalty': 1})              # nflverse keeps penalty-only games
    assert sc.games({'gp': 1, 'st_snp': 14}) == 1                            # Sleeper's own count is unchanged


class SnapsOnly(FakeSleeper):
    """WR0 played 16 games last season by Sleeper's count, 10 of them with a stat line (6 on special teams alone);
    everyone else has a stat line every week."""

    LINE = {'gp': 1, 'rec': 4, 'rec_yd': 50}
    SNAP = {'gp': 1, 'gms_active': 1, 'st_snp': 12}

    def season_stats(self, season, final=True):
        out = super().season_stats(season, final)
        if out:
            out['WR0'] = {'gp': 16, 'rec': 40, 'rec_yd': 500}
        return out

    def week_stats(self, season, week, final=True):
        if season != 2025 or week > 17:
            return {}
        out = {pid: dict(self.LINE) for pid in self.db}
        out['WR0'] = dict(self.LINE) if week <= 10 else (dict(self.SNAP) if week <= 16 else {})
        return out


def test_history_counts_games_with_a_stat_line():
    L = lg.load(SnapsOnly(lambda pid, pos: dict(WEEK[pos])), 'fake', fetch_csv=offline, fetch_bytes=offline)
    raw = {r['pid']: r for r in L.raw}
    ppg, g = raw['WR0']['hist'][0]
    assert g == 10 and abs(ppg - (0.5 * 40 + 0.1 * 500) / 10) < 1e-9          # not 16 games at 4.4
    ppg1, g1 = raw['WR1']['hist'][0]
    assert g1 == 17                                                         # the fake's season total for everyone else


def test_history_falls_back_to_sleepers_count_without_weekly_stats():
    L = lg.load(FakeSleeper(lambda pid, pos: dict(WEEK[pos])), 'fake', fetch_csv=offline, fetch_bytes=offline)
    raw = {r['pid']: r for r in L.raw}
    assert raw['WR1']['hist'][0][1] == 17                                    # FakeSleeper has no weekly stats


# ---------------------------------------------------------------- scatter by level / position average

def test_scatter_tables_mean_one_and_wider_lower_down():
    assert 'scatter' in model.params(), 'params.json has no scatter tables (run fit/fit_params.py)'
    for pos in model.CORE:
        sds = []
        for r in (0.15, 0.4, 0.7, 1.0, 1.5):
            q = model.scatter_table(pos, r)
            assert len(q) == 201 and abs(model.drawn_mean(q) - 1) < 2e-3, (pos, r, model.drawn_mean(q))
            assert np.all(np.diff(q) >= -1e-9) and q[0] >= 0
            u = (np.arange(20000) + 0.5) / 20000 * 200
            lo = np.floor(u).astype(int)
            sds.append(float((q[lo] + (u - lo) * (q[np.minimum(lo + 1, 200)] - q[lo])).std()))
        assert sds[0] > sds[2] > sds[4], (pos, sds)                          # a deep-bench player scatters more
        for t in range(3):
            assert abs(model.drawn_mean(model.noise_table(pos, t)) - 1) < 2e-3


def test_simulator_reads_the_table_at_the_players_level():
    pl = [Player('a', 'A', 'WR', 'X', 0, 1.5, 0.0, 0, 1.0), Player('b', 'B', 'WR', 'X', 0, 7.0, 0.0, 0, 1.0)]
    rng = np.random.default_rng(3)
    e = sim._scatter(pl, rng, (20000, 1, 2), pool={'WR': 10.0})[:, 0, :]
    assert abs(e[:, 0].mean() - 1) < 0.05 and abs(e[:, 1].mean() - 1) < 0.03
    assert e[:, 0].std() > 1.3 * e[:, 1].std()                               # 0.15 of the average vs 0.7, same tier
    same = sim._scatter(pl, np.random.default_rng(3), (20000, 1, 2))[:, 0, :]    # no pool: one tier-0 table for both
    assert abs(same[:, 0].std() / same[:, 1].std() - 1) < 0.05


# ---------------------------------------------------------------- deep-bench roles from Sleeper's projection

class DeepBench(FakeSleeper):
    """Three rostered receivers with a deep-bench past (tier 0): no projection, a small one, a starter's."""

    def season_stats(self, season, final=True):
        out = super().season_stats(season, final)
        if out:
            for pid in ('WR3', 'WR4', 'WR5'):
                out[pid] = {'gp': 17, 'rec': 9, 'rec_yd': 95}
        return out


def deep_proj(pid, pos):
    if pid == 'WR3':
        return None                                                          # Sleeper doesn't project him
    if pid == 'WR4':
        return {'rec': 1, 'rec_yd': 12}                                     # 1.7 half-PPR points: band 1.5-3
    if pid == 'WR5':
        return {'rec': 4, 'rec_yd': 50, 'rec_td': 0.3}                       # 8.8: band over 4.5
    return dict(WEEK[pos])


def test_deep_bench_roles_before_week_1():
    DR = model.params().get('depth_role_pre')
    assert DR, 'params.json has no depth_role_pre (run fit/fit_role.py)'
    L = lg.load(DeepBench(deep_proj), 'fake', fetch_csv=offline, fetch_bytes=offline)
    P = {p.pid: p for p in L.players}
    for pid, band in (('WR3', 0), ('WR4', 2), ('WR5', 4)):
        p = P[pid]
        assert p.tier == 0, (pid, p.tier, p.level)
        assert abs(p.p_first - DR['p_first'][band]) < 1e-9 and abs(p.miss - DR['miss_after_play'][band]) < 1e-9, pid
    assert P['WR1'].tier >= 1 and P['WR1'].miss is None                     # not deep bench: the tier chain
    assert any('deep-bench' in n for n in L.notes)
    games = {pid: sim._availability([Player(**{**P[pid].__dict__, 'p_lost': 0.0})], L.sim, np.random.default_rng(1), 4000)
             .sum(axis=1).mean() for pid in ('WR3', 'WR5')}
    assert games['WR5'] > 2 * games['WR3'], games


def test_no_deep_bench_roles_while_sleeper_has_no_stats():
    L = lg.load(DeepBench(lambda pid, pos: {}), 'fake', fetch_csv=offline, fetch_bytes=offline)
    P = {p.pid: p for p in L.players}
    for pid in ('WR3', 'WR4', 'WR5'):
        assert P[pid].miss is None
        assert abs(P[pid].p_first - model.first_game(None, 'WR', 0, week1=True)[0]) < 1e-9
