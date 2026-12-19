"""Portable checks on the current coefficients and the matched historical aggregates."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
K = HERE.parent / "ktc"
sys.path.insert(0, str(K))
import career_model as c


@pytest.mark.parametrize("lg", ["sf", "1qb"])
def test_backward_forward_equivalence(lg):
    cfg = json.loads((K / "adjacent.json").read_text())[lg]
    for pos in cfg["positions"]:
        model = c.Fitted(cfg["positions"][pos])
        t = model.transitions(*cfg["survival"])
        assert (t >= 0).all() and (t.sum(2) <= 1 + 1e-12).all()
        initial = c.state(
            np.array([0.4, 0.9]),
            np.array([6.0, 15.0]),
            np.array([0.3, 0.6]),
            np.array([1.0, 8.0]),
            model.lv,
            model.typ,
        )
        np.testing.assert_allclose(initial @ c.VALUE, [0.72, 64.8])
        age = np.array([22, 38])
        y, p = c.roll(initial, age + 4, t)
        assert (np.diff(p, axis=1) <= 1e-12).all()
        adj = c.future_par(t)[age - c.AGES[0]]
        np.testing.assert_allclose(y, np.einsum("ij,ijh->ih", initial, adj))
        assert (y[:, 1:] >= 0).all()


def test_decline_limit():
    n = len(c.AGES)
    y = np.broadcast_to(np.r_[1.6, 0.95, 1.4, np.ones(n - 3)], (n, n))
    out = c.bounded(y, c.AGES)
    assert (out <= y[0] + 1e-12).all()
    assert (np.diff(out) <= 1e-12).all()
    assert (out[1:] >= 0.95 * out[:-1] - 1e-12).all()
    for a in [0, 0.5, 0.999]:
        np.testing.assert_allclose(
            c.bounded(y, c.AGES + a)[:-1], out[:-1] ** (1 - a) * out[1:] ** a
        )


def test_zero_state():
    cfg = json.loads((K / "adjacent.json").read_text())["sf"]
    g = pd.DataFrame(
        dict(pos=["WR"], age=[22], live=[0.0], par=[0.0], k=[0.1], beta=[-0.3])
    )
    multiplier, tail = c.extend(g, cfg)
    assert multiplier.item() == 1 and tail.item() == 0
    with pytest.raises(ValueError):
        c.extend(g.assign(age=np.nan), cfg)


def test_registered_multiplier_replicated():
    d = pd.read_csv(HERE / "multipliers.csv")
    original = json.loads((K / "career.json").read_text())
    for r in d.query('source=="all"').itertuples():
        assert (
            abs(r.multiplier - original[r.league]["live"][r.position][str(r.age)])
            < 1e-7
        )
    assert not d.hybrid_increase.any()
    assert not d.hybrid_jump.any()
