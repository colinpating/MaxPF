"""Pricing rules checked offline against the replay inputs and the local KTC snapshot."""
import json
from pathlib import Path

import numpy as np

from fit.ktc import one_method as method


def test_scoring_and_started_levels_agree():
    inputs = Path(__file__).resolve().parents[1] / 'fit/leagues'
    assert method.RULE == {'sf': ['100'] * 5, '1qb': ['50'] * 5}
    sf = json.loads((inputs / 'superflex.json').read_text())
    replay = json.loads((inputs / 'superflex_levels.json').read_text())
    for cfg in [sf, replay['league']]:
        assert cfg['ppr'] == cfg['te_bonus'] == 0.5
    for pos, level in method.LV['100'].items():
        np.testing.assert_allclose(replay['started'][pos]['est'], level, atol=5e-8, rtol=0)


def test_superflex_market_uses_standard_prices(monkeypatch):
    # Use the refresh scripts' import layout.
    ktc = Path(method.K)
    monkeypatch.syspath_prepend(str(ktc))
    import compare_ktc

    monkeypatch.setattr(compare_ktc, 'KTC_FILE', ktc / 'current/ktc.csv')
    board = compare_ktc.load_ktc('sf')
    tight_ends = board.loc[board.pos == 'TE']
    assert len(tight_ends) > 12
    np.testing.assert_array_equal(tight_ends.ktc, tight_ends.sf)
