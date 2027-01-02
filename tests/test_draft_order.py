"""Rookie availability should move with independent NFL information only."""
from types import SimpleNamespace

import numpy as np
import pandas as pd

from maxpf.draft_order import opponent_ranks
from maxpf.nextseason import RookieDraft


def example():
    rank = np.arange(1, 21)
    return pd.DataFrame(dict(player=['R' + str(i) for i in rank], pos=['WR'] * 19 + ['QB'],
                             rank_sf=rank, rank_1qb=rank, proj_pick=[70] * 19 + [5],
                             nfl_slot=['estimated'] * 19 + ['prospect model']))


def test_early_qb_moves_more_in_superflex_and_more_with_actual_pick():
    board = example()
    before = board.copy()
    sf = {'superflex': True}
    projected = opponent_ranks(board, sf)
    real = opponent_ranks(board.assign(nfl_slot=board.nfl_slot.replace('prospect model', 'actual')), sf)
    assert real[-1] < projected[-1] < opponent_ranks(board, {})[-1] == 20
    assert sorted(projected) == list(range(1, 21))
    np.testing.assert_array_equal(projected[:-1], np.sort(projected[:-1]))
    pd.testing.assert_frame_equal(board, before)


def test_unknown_and_rank_derived_slots_do_not_change_order():
    board = example()
    for case in [board.drop(columns='rank_sf'), board.drop(columns='nfl_slot'),
                 board.assign(nfl_slot='estimated'), board.assign(nfl_slot='other'),
                 board.assign(proj_pick=np.nan), board.assign(proj_pick=0),
                 board.assign(proj_pick=np.inf)]:
        np.testing.assert_array_equal(opponent_ranks(case, {'superflex': True}), np.arange(1, 21))


def test_capital_moves_opponents_only_and_preserves_consensus_and_random_draws():
    b = example()
    own = b.assign(title_tep_sf=np.arange(20))
    league = SimpleNamespace(draft_rounds=5, season=2026, format={'superflex': True, 'tep': True}, picks={},
                             adjust_opponents=True)
    slot = np.tile([2, 1, 3, 4], (256, 1))
    rng = np.random.default_rng
    draft = RookieDraft(league, slot, b.iloc[::-1], own, 1, rng(19))
    assert draft.board.player.tolist() == b.player.tolist()
    assert draft.preference[0] == 19
    rank = opponent_ranks(b, league.format)
    np.testing.assert_allclose(draft.noisy, rank + rng(19).standard_normal((256, 20)) * (1.5 + .2 * rank))
    league.adjust_opponents = False
    normal = RookieDraft(league, slot, b, own, 1, rng(19))
    assert not normal.nfl_adjusted
    public = np.arange(1, 21)
    np.testing.assert_allclose(normal.noisy, public + rng(19).standard_normal((256, 20)) * (1.5 + .2 * public))
    chosen = np.stack([who for _, _, _, who, _ in draft.picks()])
    assert (chosen[0] == 19).all()
    assert (np.sort(chosen, axis=0) == np.arange(20)[:, None]).all()
