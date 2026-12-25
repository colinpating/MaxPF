"""Pricing rules checked offline against the replay inputs and the local KTC snapshot."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from fit.ktc import one_method as method


def test_scoring_agrees_with_the_replay():
    inputs = Path(__file__).resolve().parents[1] / 'fit/leagues'
    assert method.RULE == {'sf': ['100'] * 5, '1qb': ['50'] * 5}
    sf = json.loads((inputs / 'superflex.json').read_text())
    replay = json.loads((inputs / 'superflex_levels.json').read_text())
    for cfg in [sf, replay['league']]:
        assert cfg['ppr'] == cfg['te_bonus'] == 0.5


def test_levels_and_rates_fit_replay_dollars():
    # Use the identical player-season fantasy rows, never the legacy d_title responses.
    for lg, rule in [('sf', '100'), ('1qb', '50')]:
        points = method.replay_points(lg)
        rows = pd.read_csv(Path(method.K) / f'replay_title_odds_{lg}.csv')
        rows = rows.set_index(['pid', 'season']).sort_index()
        assert len(points) == 6318 and rows.index.equals(points.sort_index().index)
        pos = pd.Categorical(rows.pos, categories=method.POS).codes
        assert min(pos) >= 0
        pts, games = rows.pts.values, rows.g.values
        cash = points.reindex(rows.index).values * 37

        def residual(theta):
            return theta[0] * np.maximum(0, pts - games * theta[1:][pos]) - cash

        theta = least_squares(residual, [3., 12., 8., 8., 6.]).x
        np.testing.assert_allclose(theta[1:], [method.LV[rule][p] for p in method.POS], atol=1e-4)
        frame = rows.reset_index().rename(columns={'pid': 'player_id', 'pts': rule})
        np.testing.assert_allclose(theta[0], 37 * method.rate(frame.set_index(['player_id', 'season']), lg), atol=1e-5)


def test_superflex_market_uses_ktc_te_plus(monkeypatch):
    # Use the refresh scripts' import layout.
    ktc = Path(method.K)
    monkeypatch.syspath_prepend(str(ktc))
    import compare_ktc

    monkeypatch.setattr(compare_ktc, 'KTC_FILE', ktc / 'current/ktc.csv')
    board = compare_ktc.load_ktc('sf')
    tight_ends = board.loc[board.pos == 'TE']
    assert len(tight_ends) > 12
    # KTC's TE+ on Dec 24, 2026: Bowers 7,903 to 8,746 and Kraft 3,925 to 4,419.
    ratio = tight_ends.ktc / tight_ends.sf
    assert ratio.between(1.09, 1.8).all() and ratio.nlargest(1).index[0] != tight_ends.sf.idxmax()
    others = board.loc[board.pos != 'TE']
    np.testing.assert_array_equal(others.ktc, others.sf)
    one = compare_ktc.load_ktc('1qb')
    np.testing.assert_array_equal(one.ktc, one.oneqb)


def test_list_survives_one_unpriced_player(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(method.K)))
    import ktc_lists
    import pytest

    def write(zeros):
        rows = [f'P{i},WR{i},WR,DET,{0 if i < zeros else 9999 - i},24,No' for i in range(450)]
        head = '"Last updated: December 22, 2026 10:51 PM UTC"\nUpdated,Position Rank,Position,Team,Value,Age,Rookie\n'
        path = tmp_path / f'{zeros}.csv'
        path.write_text(head + '\n'.join(rows))
        return path
    assert len(ktc_lists.read(write(1))) == 449
    with pytest.raises(AssertionError):
        ktc_lists.read(write(6))
