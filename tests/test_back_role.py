"""Dec 14, 2026 (fit/fit_return.py): in season, a player with no injury tag back from missing his team's last games
plays the next one as often as the role Sleeper's projection for it gives him, not by his tier alone: a back, receiver
or tight end projected over 4.5 half-PPR points nearly always plays; a QB projected for 20+ throws too. With no
projection, or none fitted, the table by tier stands (model.back_game). A made-up 12-team league after week 6, no
network.

  python -m pytest tests/test_back_role.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir))
sys.path.insert(0, HERE)
import pytest

from maxpf import league as lg
from maxpf import model
from test_cleared import AfterWeek6, MISSED
from test_preseason_sleeper import WEEK, offline

LOW = {'rec': 1, 'rec_yd': 5}                 # 1.0 half-PPR: band 1 (0.5-1.5)


class Back(AfterWeek6):
    """As tests/test_cleared.py, plus QB2 missed weeks 5 and 6. Sleeper projects WR1 (back from two misses) in full,
    WR2 (no game yet) for a small role, QB2 for his usual 34 throws; nobody else changes."""

    def __init__(self):
        lines = {'WR2': LOW}
        super().__init__(lambda pid, pos: dict(lines.get(pid, WEEK[pos])))

    def week_stats(self, season, week, final=True):
        out = super().week_stats(season, week, final)
        if week in (5, 6):
            out.pop('QB2', None)
        return out


@pytest.fixture(scope='module')
def loaded():
    L = lg.load(Back(), 'fake', fetch_csv=offline, fetch_bytes=offline)
    return L, {p.pid: p for p in L.players}


def test_fitted_table_is_there():
    v = model.params().get('return_role')
    assert v, 'run fit/fit_return.py'
    assert v['p_back'][0] is None and all(0 < x < 1 for x in v['p_back'][1:])
    assert v['p_back'][1:] == sorted(v['p_back'][1:])           # a bigger role, back more often
    assert v['p_back'][-1] > 0.95 and v['qb_starter'] > 0.95


def test_back_role_by_band():
    v = model.params()['return_role']
    assert model.back_role('WR', 11.4) == pytest.approx(v['p_back'][4])
    assert model.back_role('TE', 4.5) == pytest.approx(v['p_back'][3])          # bands are right-closed, as the fit
    assert model.back_role('RB', 1.0) == pytest.approx(v['p_back'][1])
    assert model.back_role('RB', 0.5) is None and model.back_role('RB', 0.0) is None   # no projection: the table
    assert model.back_role('WR', None) is None
    assert model.back_role('QB', 9.0, 34) == pytest.approx(v['qb_starter'])
    assert model.back_role('QB', 9.0, 12) is None and model.back_role('QB', 9.0) is None
    assert model.back_role('K', 9.0) is None and model.back_role('DEF', 9.0) is None


def test_league_uses_the_role_for_players_back(loaded):
    L, P = loaded
    v = model.params()['return_role']
    wr1, wr2, qb2, rb1 = P['WR1'], P['WR2'], P['QB2'], P['RB1']
    assert wr1.run0 == 2 and wr1.p_first == pytest.approx(v['p_back'][4])
    assert wr1.p_first > model.back_game('WR', wr1.tier, 2, ever=True)
    assert wr2.run0 == 6 and wr2.p_first == pytest.approx(v['p_back'][1])
    assert qb2.run0 == 2 and qb2.p_first == pytest.approx(v['qb_starter'])
    assert rb1.run0 == 0                                # played his last game: not back from a miss, unchanged
    assert any('back from a missed game' in n for n in L.notes)


def test_without_a_projection_the_table_stands():
    """WR1 back from two misses with no Sleeper entry for week 7: back_game, as before."""
    L = lg.load(AfterWeek6(), 'fake', fetch_csv=offline, fetch_bytes=offline)
    wr1 = {p.pid: p for p in L.players}['WR1']
    assert wr1.p_first == pytest.approx(model.back_game('WR', wr1.tier, 2, ever=True))
    assert MISSED['WR1'] == (5, 6)
