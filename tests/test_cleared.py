"""Dec 13, 2026 (evening; fit/fit_params.py, "players on a team with no injury tag"): in season, a player with no tag
who missed his team's last games has been cleared and comes back far more often than the weekly chain's stay-out
rates say; the healthy chance of playing the next game comes from players on a team; a player on a reserve list in
season often never plays again; and in his own record a starter's past misses (injuries that heal) no longer raise
his miss rate. A made-up 12-team league after week 6, no network.

  python -m pytest tests/test_cleared.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir))
sys.path.insert(0, HERE)
import numpy as np
import pytest

from maxpf import league as lg
from maxpf import model
from test_preseason_sleeper import FakeSleeper, WEEK, offline

MISSED = {'WR1': (5, 6), 'WR2': (1, 2, 3, 4, 5, 6), 'RB1': (3,)}


class AfterWeek6(FakeSleeper):
    """After week 6: every rostered player has a stat line every week but WR1 (missed weeks 5 and 6), WR2 (no game yet)
    and RB1 (missed week 3), none of them tagged now; WR3 is on IR. Sleeper projects week 7 for everyone but WR1 and
    WR2 (a projection for a player back from a miss: tests/test_back_role.py). proj: Sleeper's week-7 line by player."""

    def __init__(self, proj=None):
        super().__init__(proj or (lambda pid, pos: None if pid in ('WR1', 'WR2') else dict(WEEK[pos])))
        self.db['WR3']['injury_status'] = 'IR'

    def league(self, lid):
        L = super().league(lid)
        L['settings'] = dict(L['settings'], last_scored_leg=6)
        return L

    def state(self):
        return {'season': '2026', 'season_type': 'regular', 'week': 7}

    def week_stats(self, season, week, final=True):
        if season != 2026 or week > 6:
            return {}
        return {pid: {'gp': 1, **WEEK[p['position']]} for pid, p in self.db.items() if week not in MISSED.get(pid, ())}


@pytest.fixture(scope='module')
def players():
    L = lg.load(AfterWeek6(), 'fake', fetch_csv=offline, fetch_bytes=offline)
    return {p.pid: p for p in L.players}


def test_fitted_tables_are_there():
    P = model.params()
    assert P.get('return_play') and P.get('reserve_out_now') and P.get('own_miss_weight'), 'run fit/fit_params.py'
    assert isinstance(P['status_play']['healthy'], dict)


def test_cleared_player_back_from_a_miss(players):
    wr1, wr2 = players['WR1'], players['WR2']
    assert wr1.run0 == 2 and wr1.p_first == pytest.approx(model.back_game('WR', wr1.tier, 2, ever=True))
    assert wr2.run0 == 6 and wr2.p_first == pytest.approx(model.back_game('WR', wr2.tier, 6, ever=False))
    # a starter-level receiver with no tag comes back far more often than the chain's 1 - stay-out said
    stay = model.availability('WR', 1)['stay_out']
    assert model.back_game('WR', 1, 1) > 1 - stay[0] + 0.2
    assert model.back_game('WR', 1, 2, ever=False) < model.back_game('WR', 1, 2, ever=True)


def test_reserve_list_in_season(players):
    wr3 = players['WR3']
    assert wr3.p_first == 0.0 and wr3.run0 == 3
    assert wr3.p_lost == pytest.approx(model.reserve_out_now('WR', wr3.tier)) and 0 < wr3.p_lost < 1
    assert model.reserve_out_now('K', 0) == 0.0


def test_own_record_counts_a_starters_miss_differently(players):
    rb1 = players['RB1']
    A, w = model.params()['own_miss_prior'], model.params()['own_miss_weight'][min(rb1.tier, 2)]
    h0 = model.availability('RB', rb1.tier)['miss_after_play']
    pp, pm = 3, 1                                       # weeks 1-2, 4-5, 5-6 played then played; 2-3 played then missed
    assert rb1.miss == pytest.approx((A * h0 + w * pm) / (A + pp + w * pm))
    assert rb1.miss_n == pytest.approx(A + pp + w * pm)
    healthy = model.first_game(None, 'RB', rb1.tier)[0]
    assert rb1.p_first == pytest.approx(min(1.0, healthy * (1 - rb1.miss) / (1 - h0)))
    # deep-bench players' misses count whole: lost roles last
    assert model.params()['own_miss_weight'][0] == 1.0


def test_healthy_rate_by_position():
    sp = model.params()['status_play']['healthy']
    assert model.first_game(None, 'QB', 0)[0] == pytest.approx(sp['QB'][0])
    assert model.first_game(None, 'WR', 2)[0] == pytest.approx(sp['WR'][2])
    assert model.first_game(None, 'QB', 0)[0] < model.first_game(None, 'WR', 0)[0]   # QB backups sit more often


def test_without_the_tables_the_chain_stands(monkeypatch):
    P = {k: v for k, v in model.params().items() if k not in ('return_play', 'reserve_out_now', 'own_miss_weight')}
    monkeypatch.setattr(model, 'params', lambda: P)
    assert model.back_game('WR', 1, 2) == pytest.approx(1 - model.availability('WR', 1)['stay_out'][1])
    assert model.reserve_out_now('WR', 1) == 0.0
