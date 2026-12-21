"""On private pools compare the insertion detector with explicit roster moves."""

from measure import Log, np, sim


def run(lg, year):
    p = Log(lg, year)
    if p.sf:
        p.ref = sim.Format(lg, year)
        p.ref.prep()
    p.prep()
    seed = 50173 + year * 251
    owner = p.claims(p.deal(seed, 0.1), seed, 0.2 if p.sf else 0.3)
    target = np.random.default_rng(seed).integers(0, 12, len(p.test), dtype="i")
    p.starts = np.zeros((len(p.test), p.W))
    p.delta = np.zeros_like(p.starts)
    p.play(owner, p.test, target)
    for i in np.arange(0, len(p.test), 3):
        actual = owner.copy()
        player = p.test[i]
        actual[:, player] = target[i]
        # Order is preserved for owners. Moving a tied candidate would insert
        # at the player's numeric index, whereas the experiment adds him last.
        _, s, _, _ = sim.Format.play(p, actual)
        start = (s[:, target[i]] == player).any(axis=1)
        tied = ((p.exp == p.exp[:, player, None]) & (actual == target[i])).sum(
            axis=1
        ) > 1
        same = (owner[:, player] == target[i]) | ~tied
        np.testing.assert_array_equal(p.starts[i, same], start[same])
    print(lg, year, "passed")


if __name__ == "__main__":
    for lg in ["sf", "1qb"]:
        for year in [2015, 2025]:
            run(lg, year)
