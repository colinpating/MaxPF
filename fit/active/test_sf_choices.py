"""Small deterministic tests independent of snapshots and shared libraries."""

import runpy
from pathlib import Path
from types import SimpleNamespace

import numpy as np

rules = runpy.run_path(str(Path(__file__).with_name("sf_choices.py")))


def setup_pool():
    q = SimpleNamespace(W=3, p=np.array([0, 0, 0, 0, 0, 0, 1]), pre=np.arange(7))
    q.exp = np.tile([23.0, 19.0, 13.0, 15.0, 0.0, 22.0, 22.0], (3, 1))
    z = np.tile([0, 0, 0, 1, 1, -1, 1], (3, 1))
    z[1, 5] = 3
    return q, z


def test_no_future_inputs_and_no_waiver_transfer():
    q, z = setup_pool()
    a = rules["rebalance"](q, z.copy(), 147, 1.0)
    expected = z.copy()
    expected[:, 2] = 1
    expected[:, 4] = 0
    np.testing.assert_array_equal(a, expected)
    q.exp[2] = q.exp[2, ::-1]
    b = rules["rebalance"](q, z.copy(), 147, 1.0)
    np.testing.assert_array_equal(a[:2], b[:2])
    np.testing.assert_array_equal(rules["rebalance"](q, z.copy(), 147, 0.0), z)
    for j in range(3):
        np.testing.assert_array_equal(np.sort(z[j]), np.sort(b[j]))


def test_noise_preserves_eligibility():
    q, _ = setup_pool()
    x = q.exp.copy()
    a = rules["perturb"](q, 11, 20.0)
    np.testing.assert_array_equal(a.exp > 0, q.exp > 0)
    np.testing.assert_array_equal(x, q.exp)
    np.testing.assert_array_equal(a.exp, rules["perturb"](q, 11, 20.0).exp)
