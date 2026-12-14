"""Optional QB-WR scoring dependence, independent of availability and fantasy owner."""
import unittest
from types import SimpleNamespace
import numpy as np
from scipy.special import ndtri
from maxpf import sim


def player(pos, team, level, owner=0):
    return SimpleNamespace(pos=pos, nfl_team=team, level=level, pid=str(level), owner=owner, tier=1)


class TestReceiverLink(unittest.TestCase):
    def test_starters_and_synthetic_teams(self):
        ps = [player('QB', 'A', 19), player('QB', 'A', 13), player('WR', 'A', 8),
              player('WR', 'A', 14, 1), player('WR', 'A', 6), player('TE', 'A', 10)]
        for club in ('FA', 'ROOKIE', 'ROOKIE.1.6', 'WAIVER', ''):
            ps.extend([player('QB', club, 10), player('WR', club, 9)])
        self.assertEqual(sim._passing_groups(ps, ()), [])
        self.assertEqual(sim._passing_groups(ps, (.34, .30)), [(0, [(3, .34), (2, .30)])])
        with self.assertRaises(ValueError):
            sim._passing_groups(ps, (.95, .5))

    def test_latent_weights_and_marginals(self):
        u = np.random.default_rng(109).random((150000, 1, 4), dtype=np.float32)
        original = u.copy()
        sim._link_uniforms(u, [(0, [(1, .34), (2, .30)])])
        z = ndtri(np.clip(u[:, 0].astype(float), 1e-8, 1 - 1e-8))
        np.testing.assert_allclose(np.corrcoef(z.T)[0], [1., .34, .30, 0.], atol=.01)
        np.testing.assert_array_equal(u[..., 1:], original[..., 1:])
        np.testing.assert_allclose(np.quantile(u[..., 0], [.1, .5, .9]), [.1, .5, .9], atol=.006)

    def test_draws_outside_the_link_and_rng_state_are_unchanged(self):
        ps = [player('QB', 'A', 15), player('WR', 'A', 9), player('QB', 'B', 17)]
        a, b = np.random.default_rng(77), np.random.default_rng(77)
        x = sim._scatter(ps, a, (500, 10, 3))
        y = sim._scatter(ps, b, (500, 10, 3), passing_groups=sim._passing_groups(ps, (.34,)))
        self.assertEqual(a.random(), b.random())
        np.testing.assert_array_equal(x[:, :, 1:], y[:, :, 1:])
        self.assertFalse(np.array_equal(x[:, :, 0], y[:, :, 0]))
        self.assertAlmostEqual(x[:, :, 0].mean(), y[:, :, 0].mean(), delta=.03)


if __name__ == '__main__':
    unittest.main()
