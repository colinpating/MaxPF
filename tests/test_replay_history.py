"""Display-only replay contracts. The regular suite needs no historical archive."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(root), str(root / 'fit/active')]

from tools.replay_history import paired_solver


class Waivers:
    """Three teams, two available players, one weekly loan to the top bidder."""

    def __init__(self):
        self.exp = np.array([[9, 7, 8, 0, 0], [9, 7, 8, 12, 10]])

    def prep(self):
        self.order = np.argsort(-self.exp, axis=1)

    def deal(self, seed, rho):
        return np.array([0, 1, 2, -1, -1])

    def claims(self, own, seed, bids):
        by_week = np.tile(own, (2, 1))
        available = [i for i in self.order[1] if own[i] < 0 and self.exp[1, i] > 0]
        by_week[1, available[0]] = seed % 3
        return by_week


def test_missing_free_agent_projection_does_not_redeal_weekly_rosters():
    pool = Waivers()

    def observe(pool, *, seed, rho, bids, draws, ownership):
        pool.prep()  # solve still refreshes the starting order
        assert not ownership.flags.writeable
        return pool.order.copy(), ownership.copy()

    replay = paired_solver(pool, observe, seed=3, rho=.1, bids=.3, draws=3)
    order, before = replay()
    pool.exp[1, 3] = 0
    new_order, after = replay()

    assert order[1, 0] == 3 and new_order[1, 0] == 4
    for draw in range(3):
        seed = draw + 3
        # Control: same seed, different waiver pickup if we ran claims again.
        redrawn = pool.claims(pool.deal(seed, .1), seed, .3)
        assert redrawn[1, 4] == draw and before[draw, 1, 4] == -1
        assert before[draw, 1, 3] == draw
    np.testing.assert_array_equal(after, before)


def check_archive():
    """Also exercise the compiled solver on a real draw in the offline build."""
    from colin import ancillary, calendar
    from sim import Format, solve

    pool = Format('1qb', 2020)
    calendar(pool)
    pool.kd = ancillary(pool.y, pool.W)
    seed = 50173 + pool.y * 251
    play = pool.play
    rosters = []

    def record(own, *args):
        rosters.append(own.copy())
        return play(own, *args)

    pool.play = record
    replay = paired_solver(pool, solve, seed, .1, .3, 1)
    with TemporaryDirectory() as folder:
        out = Path(folder) / 'control.csv'
        replay(out)
        free = pool.deal(seed, .1) < 0
        week, player = np.argwhere((rosters[0] >= 0) & free)[0]
        pool.exp = pool.exp.copy()
        pool.exp[week, player] = 0
        solve(pool, out, seed, .1, .3, 1)
        replay(out)
    baseline, redrawn, frozen = rosters
    assert np.count_nonzero(baseline != redrawn) > 1
    np.testing.assert_array_equal(baseline, frozen)


if __name__ == '__main__':
    check_archive()
    print('Historical 1QB free-agent control passed')
