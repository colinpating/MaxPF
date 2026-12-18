"""A rookie has the same draft and trade price, discounted once."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fit.ktc.prospect_years import annual_prices, fields, future
from maxpf.nextseason import board_titles, RookieDraft
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('key', ['sf', '1qb'])
def test_manager_and_trade_import(key):
    own = pd.read_csv(ROOT / 'data/prospect_model_2027.csv')
    board = pd.read_csv(ROOT / 'data/rookies_2027.csv')
    fmt = dict(superflex=key == 'sf', tep=key == 'sf')
    lg = SimpleNamespace(format=fmt, draft_rounds=4)
    sim = RookieDraft(lg, np.arange(12)[None, :], board, own, 0, np.random.default_rng(23))
    total = 100 * board_titles(own, fmt)
    p = annual_prices(own, key, total)
    prices = pd.Series(p @ (1.08 ** -np.arange(5)), index=own.player)
    np.testing.assert_allclose(sim.titles * 100, sim.board.player.map(prices), atol=.000051, rtol=0)
    plain = RookieDraft(lg, np.arange(12)[None, :], own, None, None, np.random.default_rng(23))
    assert board_titles(plain.board, fmt).is_monotonic_decreasing
    with pytest.raises(ValueError):
        annual_prices(own.drop(columns=fields(key)[2]), key, total)
    with pytest.raises(ValueError):
        annual_prices(own, key, total + 1)


def test_remaining_seasons_switch_to_historical_tail_only_after_year_five():
    r = pd.Series(dict(draft_class=2025, title_sf=9., **dict(zip(fields('sf'), range(1, 6)))))
    share = [.2] * 5 + [.1, .05]
    assert [future(r, 'sf', 2027 + h, share) for h in range(5)] == [3, 4, 5, .9, .45]
    legacy = r.drop(labels=fields('sf'))
    assert future(legacy, 'sf', 2027, share) == 1.8
    assert annual_prices(legacy.to_frame().T, 'sf', [9.]) is None
