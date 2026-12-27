"""Regression tests for the single schedule-aware NFL projection."""
import numpy as np
import pandas as pd
import pytest

from fit.ktc import one_method as om


def test_target_uses_remaining_games_and_caps_exceptional_counts():
    seasons = np.array([2020, 2020, 2021, 2021, 2021, 2027, 2027])
    games = np.array([8, 15, 8, 16, 17, 1, 0])
    np.testing.assert_allclose(om.participation_target(games, seasons),
                               [.5, 1, 7 / 15, 1, 1, 0, 0])


def panel(base):
    rows = []
    for pos in om.POS:
        for i in range(32):
            t = base - 15 + i % 10
            for h in range(1, 6):
                g = (i * 7 + h * 3) % 16
                rows.append((f'{pos}{i}', pos, t, h, g, g * (3 + i % 23)))
        for i in range(2):
            for h in range(1, 6):
                rows.append((f'{pos}{i}', pos, base, h, np.nan, np.nan))
    d = pd.DataFrame(rows, columns=['player_id', 'pos', 't', 'h', 'games', 'total50'])
    d['total100'] = d.total50 + d.games * d.pos.eq('TE')
    d = d.assign(g=10, prev=8, rec=2., exp=2., age=25., avail=.8, pick=50., n=19.)
    for c in ('50', '100'):
        for stem in ('now', 'last', ''):
            d[stem + c] = 12.
    return d


@pytest.mark.parametrize('league', ['sf', '1qb'])
def test_projection_spans_schedule_boundary_and_fits_once_per_position(league, monkeypatch):
    # Neutral logits give 50% participation, 50% of remaining games,
    # 50% chance to beat replacement, and half the $-independent margin cap.
    calls = []

    def neutral(x, y, w, ridge):
        calls.append((y, w))
        return np.zeros(x.shape[1])

    monkeypatch.setattr(om, 'fit', neutral)
    b = panel(2018)
    pred, state = om.project(b, league, base=2018, with_fifth=True)
    assert len(calls) == 4 * len(om.POS)
    # Two 15-game windows, then three with 16. No extra game for the bye.
    expected = .5 * np.array([8, 8, 8.5, 8.5, 8.5]) * .5 * 12
    np.testing.assert_allclose(pred.to_numpy(), np.tile(expected, (len(pred), 1)))
    np.testing.assert_allclose(state.games_if_active, 8.5)

    b = panel(om.NOW)
    calls.clear()
    om.project(b, league)
    for i, pos in enumerate(om.POS):
        train = b[(b.t + b.h < om.NOW) & b.pos.eq(pos)]
        denom = np.where(train.t + train.h <= 2020, 14, 15)
        target, weight = calls[4 * i + 1]
        np.testing.assert_allclose(target, np.clip((train.games - 1) / denom, 0, 1))
        np.testing.assert_array_equal(weight > 0, train.games > 0)


@pytest.mark.parametrize('league', ['sf', '1qb'])
def test_absolute_job_target_medical_exclusion_and_no_future_labels(league):
    b = panel(om.NOW)
    jobs = pd.DataFrame([
        dict(player_id=f'QB{i}', h=h, medical=bool(i), retained=10 - h,
             opener2=.5, recent=.5, startcount=5)
        for i in range(2) for h in range(1, 6)
    ]).set_index(['player_id', 'h'])
    diagnostics = []
    pred, state = om.project(b, league, with_fifth=True, jobs=jobs, diagnostics=diagnostics)
    d = pd.concat(diagnostics).set_index(['player_id', 'h']).sort_index()
    np.testing.assert_allclose(d.loc['QB0'].expected_games, [9, 8, 7, 6, 5])
    np.testing.assert_allclose(d.loc['QB1'].expected_games, d.loc['QB1'].old_games)
    np.testing.assert_allclose((state.survival * state.games_if_active).loc['QB0'], 5)
    np.testing.assert_allclose(pred.iloc[:, -1],
                               state.survival * state.games_if_active * state.hit * state.margin)
    assert state.games_if_active.between(1, 16).all()
    b.loc[b.t == om.NOW, ['games', 'total50', 'total100']] = 999
    pd.testing.assert_frame_equal(om.project(b, league, jobs=jobs), pred)


@pytest.mark.parametrize('league', ['sf', '1qb'])
def test_fixed_conversion_is_independent_of_other_players(league):
    annual = np.array([[4., 3., 2., 1., .5], [0.] * 5])
    prices = om.nfl_price(league, annual, [1.1, 1.2])
    np.testing.assert_allclose(prices[0], annual[0] * 1.1 * om.NFL_SCALE[league])
    np.testing.assert_allclose(prices[0], om.nfl_price(league, annual[:1], [1.1])[0])
    np.testing.assert_allclose(prices[1], 0)
