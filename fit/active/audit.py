"""Offline replay invariants on frozen NFL seasons, no league credentials or output rows."""

import numpy as np
from panel import Format
from sim import core, lib

# isort: split
import engine


def check(lg, y):
    p = Format(lg, y)
    p.prep()
    s = p.source
    loc = core(lg, y)[1]["loc"]
    assert np.array_equal(p.pid[loc], s.pid)
    # Verify the compiled legacy interface against the original audit binary.
    rng = np.random.default_rng(1203)
    own = s.deal(rng)
    tar = rng.integers(0, 12, len(s.test), dtype="i")
    wa = s.waivers(own)
    old = engine.lib

    def legacy():
        return s.simulate(own, wa, s.test, tar)

    baseline = legacy()
    try:
        engine.lib = lib
        for a, b in zip(legacy(), baseline, strict=True):
            np.testing.assert_array_equal(a, b)
    finally:
        engine.lib = old
    # Counterfactual results must not affect the deal, free agent assignment,
    # or projected starts. Include projected absences and unexpected zeroes.
    orig = p.deal(y, -7)
    own = p.claims(orig, y, 0.45)
    t = p.play(own)[1]
    p.pts = rng.standard_normal(p.exp.shape)
    p.games[:] = 1 - p.games
    p.prep()
    other = p.claims(p.deal(y, -7), y, 0.45)
    np.testing.assert_array_equal(own, other)
    np.testing.assert_array_equal(t, p.play(other)[1])
    assert p.draft[orig >= 0].all()
    for w, row in enumerate(t):
        a = row[row >= 0]
        assert len(a) == len(set(a))
        assert (p.exp[w, a] > 0).all()
    return [(p.exp[:, loc] > 0).sum(), ((p.exp[:, loc] > 0) & ~s.games).sum()]


if __name__ == "__main__":
    for lg in ["sf", "1qb"]:
        print(lg, np.sum([check(lg, y) for y in range(2015, 2026)], axis=0))
