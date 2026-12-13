"""Dec 13, 2026 (fit/replay/README.md, "Fixing the adding-up and deep-bench games"): each simulated season draws a
player's own miss rate around his tier's (players differ in how often they get hurt), next season keeps fixed rates,
and the preseason level is fitted per game played. No network.

  python -m pytest tests/test_games_and_levels.py
"""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, os.pardir)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'fit'))

from maxpf import model, sim
from maxpf import nextseason as ns
from maxpf.sim import Player, Season


def _player(pos='RB', tier=0, **kw):
    return Player(pid=pos + str(tier), name=pos, pos=pos, nfl_team='KC', owner=0, level=10.0, rel_sd=0.0, tier=tier, **kw)


def _exact_games(n, pf, h, stay, strength=None):
    """Expected games out of n under the weekly chain (first game pf, then miss rate h after a game played, stay-out
    rates by run length), averaged over model.miss_nodes when the rate is drawn."""
    out = []
    for hk in model.miss_nodes(h, strength):
        pm = np.r_[hk, stay]                                   # chance of missing next, by run 0, 1, ..., 5+
        dist = np.zeros(6); dist[0] = pf; dist[1] = 1 - pf
        total = pf
        for _ in range(n - 1):
            play = (dist * (1 - pm)).sum()
            miss = dist * pm
            dist = np.zeros(6); dist[0] = play
            dist[1:] += miss[:5]; dist[5] += miss[5]
            total += play
        out.append(total)
    return float(np.mean(out))


# ---------------------------------------------------------------- drawn miss rates

def test_miss_draws_keep_the_rate_and_spread_it_by_games_worth():
    A = model.miss_spread()
    assert A and A > 0
    ps = [_player(), _player(miss_n=0), _player(miss_n=4 * A), _player(pos='K'), _player(pos='DEF')]
    h = np.full(len(ps), 0.12)
    d = sim._miss_draws(ps, h, np.random.default_rng(3), 200_000)
    assert d.shape == (200_000, len(ps))
    assert abs(d[:, 0].mean() - 0.12) < 0.002 and abs(d[:, 2].mean() - 0.12) < 0.002
    assert d[:, 0].var() == pytest.approx(0.12 * 0.88 / (A + 1), rel=0.03)           # Beta(A h, A (1 - h))
    assert d[:, 2].var() == pytest.approx(0.12 * 0.88 / (4 * A + 1), rel=0.03)       # more games' worth: tighter
    assert (d[:, 1] == 0.12).all() and (d[:, 3] == 0.12).all() and (d[:, 4] == 0.12).all()   # fixed, kickers, defenses
    hz = np.array([0.0, 1.0, 0.0, 0.0, 0.0])                 # a rate of 0 or 1 stays put
    assert (sim._miss_draws(ps, hz, np.random.default_rng(3), 10) == hz).all()


def test_miss_draws_leave_everyone_elses_draws_alone():
    """Changing one player's miss rate changes his games only (the draws have their own random stream)."""
    season = Season(weeks=list(range(1, 15)), reg_weeks=list(range(1, 15)), schedule={}, byes={}, playoff_teams=6,
                    playoff_rounds=[])
    a = sim._availability([_player(), _player(pos='WR')], season, np.random.default_rng(5), 2000)
    b = sim._availability([_player(miss=0.3, miss_n=40), _player(pos='WR')], season, np.random.default_rng(5), 2000)
    assert (a[:, :, 1] == b[:, :, 1]).all()
    assert a[:, :, 0].sum() > b[:, :, 0].sum()


def test_simulated_games_match_the_fit_and_beat_a_fixed_rate():
    """The simulator's games for one back over 14 weeks match the expected games the fit uses (miss_nodes), and
    drawing the rate gives more games than one fixed rate (a healthy player keeps playing)."""
    av = model.availability('RB', 0)
    h, stay = av['miss_after_play'], av['stay_out']
    season = Season(weeks=list(range(1, 15)), reg_weeks=list(range(1, 15)), schedule={}, byes={}, playoff_teams=6,
                    playoff_rounds=[])
    n = 200_000
    games = {}
    for name, kw in (('drawn', {}), ('fixed', {'miss_n': 0})):
        p = _player(p_first=0.9, **kw)
        games[name] = sim._availability([p], season, np.random.default_rng(11), n)[:, :, 0].sum(1).mean()
    A = model.miss_spread()
    assert games['drawn'] == pytest.approx(_exact_games(14, 0.9, h, stay, A), abs=0.03)
    assert games['fixed'] == pytest.approx(_exact_games(14, 0.9, h, stay), abs=0.03)
    assert games['drawn'] > games['fixed'] + 0.05


def test_own_miss_reports_its_games_worth():
    A = model.params()['own_miss_prior']
    w = (model.params().get('own_miss_weight') or [1.0] * 3)[1]   # what a starter's miss counts (Dec 13 evening)
    h0 = model.availability('WR', 1)['miss_after_play']
    seq = [True] * 6 + [False, True, True]                    # 6 games played, a miss, 2 more
    pp, pm = 6, w * 1                                         # played then played; played then missed (weighted)
    h, c = model.own_miss('WR', 1, seq, strength=True)
    assert h == pytest.approx((A * h0 + pm) / (A + pp + pm))
    assert c == pytest.approx(A + pp + pm)
    assert model.own_miss('WR', 1, seq) == pytest.approx(h)   # the plain call is unchanged
    assert model.own_miss('K', 1, seq, strength=True) == (None, None)
    assert model.own_miss('WR', 1, [True], strength=True) == (None, None)


def test_next_season_keeps_fixed_miss_rates(monkeypatch):
    """nextmodel fits a share of games to the plain chain, so next season's players don't draw their rates."""
    seen = {}

    class Stop(Exception):
        pass

    def fake_simulate(ps, teams, slots, season, n_sims, seed):
        seen['ps'] = ps
        raise Stop

    monkeypatch.setattr(ns, 'simulate', fake_simulate)
    L = SimpleNamespace(teams=[SimpleNamespace(rid=1, name='A'), SimpleNamespace(rid=2, name='B')], reg_end=14,
                        sim=SimpleNamespace(playoff_rounds=[[15], [16], [17]]), playoff_teams=2, slots=None,
                        M_now={}, M={q: 10.0 for q in model.CORE})
    players = [_player(), _player(miss=0.2, miss_n=30)]
    with pytest.raises(Stop):
        ns.simulate_next(L, players, 10, batches=1)
    assert [q.miss_n for q in seen['ps']] == [0, 0]
    assert seen['ps'][1].miss == 0.2 and players[1].miss_n == 30          # the inputs are left alone


# ---------------------------------------------------------------- preseason level per game played

def test_level_fit_weights_player_seasons_by_games():
    """Players with no history: half play 4 games at 4 a game, half 16 at 10 (M = 10). Per game played the unknown
    player is worth (4 x 4 + 16 x 10) / 20 = 8.8 = 0.88 M; per player-season (until Dec 13) (4 + 10) / 2 = 0.7 M."""
    import levels as L
    n = 40
    X = pd.DataFrame({'p1': 0.0, 'g1': 0.0, 'p2': 0.0, 'g2': 0.0, 'p3': 0.0, 'g3': 0.0, 'M': 10.0, 'age': 27.0,
                      'y': [4.0, 10.0] * (n // 2), 'gy': [4.0, 16.0] * (n // 2)})
    m_game = L.fit(X, 'WR', per_game=True)[2]
    m_player = L.fit(X, 'WR', per_game=False)[2]
    assert m_game == pytest.approx(0.88, abs=0.01)
    assert m_player == pytest.approx(0.70, abs=0.01)
    Z = pd.concat([X, X.iloc[:4].assign(gy=0.0, y=30.0)], ignore_index=True)   # no games this season: left out
    assert L.fit(Z, 'WR', per_game=True)[2] == pytest.approx(m_game, abs=1e-6)


# ---------------------------------------------------------------- season-wide swing in scoring

def test_season_swing_widens_maxpf_not_its_mean():
    """One factor a simulated season on every QB, RB, WR and TE: MaxPF spreads more, its mean stays (lognormal with
    mean 1), and the sd left shrinks with weeks played."""
    from maxpf.lineup import parse_slots
    from maxpf.sim import Team, simulate
    assert model.season_swing(0) > model.season_swing(6) > model.season_swing(12) > 0
    slots = parse_slots(['QB', 'RB', 'WR', 'TE', 'FLEX'])
    ps = [Player(pid=f'{q}{t}{i}', name=q, pos=q, nfl_team='KC', owner=t, level=12.0, rel_sd=0.0, tier=1, p_first=1.0,
                 miss=0.0, miss_n=0) for t in range(2) for i, q in enumerate(('QB', 'RB', 'WR', 'TE', 'WR'))]
    out = {}
    for sw in (0.0, 0.08):
        season = Season(weeks=list(range(1, 16)), reg_weeks=list(range(1, 15)), schedule={w: [(0, 1)] for w in range(1, 15)},
                        byes={}, playoff_teams=2, playoff_rounds=[[15]], swing_sd=sw)
        r = simulate(ps, [Team(0, 'A'), Team(1, 'B')], slots, season, n_sims=4000, seed=3)
        out[sw] = r.maxpf[:, 0]
    assert abs(out[0.08].mean() / out[0.0].mean() - 1) < 0.01
    assert out[0.08].std() > 1.3 * out[0.0].std()
