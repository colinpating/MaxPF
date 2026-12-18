"""Deterministic accounting and date checks, no external inputs."""

from pathlib import Path
import sys
import pandas as pd
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "opportunity")]
from benchmark import split, neutral
from roles import BASE, NEWS, roles
from light import design, om


def test_edge_is_symmetric_and_reconciles():
    y = np.array([10.0, 11.0, 12.0])
    g = np.array([2.0, 3.0, 4.0])
    r = np.array([2.0, 0.5, 1.0])
    a = split(y, g, r, 4.0, 2 * r)
    b = split(y, r, g, 2 * r, 4.0)
    assert np.isclose(a["games"], b["level"])
    assert np.isclose(a["games"] + a["level"], a["net"])
    assert split(y, g, r, g, r)["net"] == 0


def test_neutral_rank_is_not_replenished_after_join():
    d = pd.DataFrame(
        dict(
            league="sf",
            pos="RB",
            player_id=np.arange(12),
            prior=np.arange(12),
            live=np.arange(12)[::-1],
            t=2023,
        )
    )
    a = neutral(d)
    x = a[a.player_id < 10]
    assert x.prior_top.sum() == 8 and x.live_top.sum() == 10


def test_role_label_does_not_feed_own_prediction():
    rng = np.random.default_rng(401)
    d = pd.DataFrame(rng.normal(size=(120, len(BASE + NEWS))), columns=BASE + NEWS)
    d["actual_role"] = rng.uniform(size=len(d))
    d["t"] = np.repeat(np.arange(2012, 2016), 30)
    d["player_id"] = ["id" + str(i % 30) for i in range(len(d))]
    d["h"] = 1

    def fit():
        return roles(d[d.t < 2015], d[d.t == 2015], True)

    x, z = fit()
    d.loc[d.t == 2015, "actual_role"] = 0.0
    a, b = fit()
    np.testing.assert_allclose(x, a)
    np.testing.assert_allclose(z, b)
    d.loc[d.player_id == "id0", "actual_role"] = 0.0
    c, _ = fit()
    np.testing.assert_allclose(x[::30], c[::30])


def test_aging_columns_remain_last():
    x = np.arange(40).reshape(2, 20)
    out = design(x, np.ones(2))
    k = len(om.KNOTS)
    assert np.array_equal(x[:, -k:], out[:, -k:])
