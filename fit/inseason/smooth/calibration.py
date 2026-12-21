"""Retrieve the earlier-only Week 14 calibration already used in the decision book."""

import os
import pickle
from functools import lru_cache
from pathlib import Path

import numpy as np

from fit.inseason.prices import book
from fit.inseason.smooth.choose import om, predict


@lru_cache
def vintage(lg):
    with (Path(os.environ["Y"]) / "later.pkl").open("rb") as f:
        hist = pickle.load(f)
    out = {}
    b = book(lg)
    for t, d in b[b.kind != "pick"].groupby("t"):
        if t < 2020:
            continue
        k, beta, cfg = hist[lg, t][2:]
        # Invert the deterministic small-season transformation, not realized outcomes.
        raw = predict(d.assign(w=14), lg, "live")
        v = k * raw[:, :, 0] * (1 + 16 * raw[:, :, 1]) * raw[:, :, 2] * raw[:, :, 3]
        issued = d[[f"n{i}" for i in range(5)]].values / d.factor.values[:, None]
        coefficients = {}
        for pos, ix in d.groupby("pos").indices.items():
            a = v[ix]
            x = a * np.maximum(0, 1 - a / 2)
            c = np.sum(x * (issued[ix] - a)) / np.sum(x * x)
            coefficients[pos] = float(c)
            np.testing.assert_allclose(a + x * c, issued[ix], atol=1e-5)
        assert abs(coefficients["QB"] - beta) < 1e-5
        out[t] = k, coefficients, cfg
    return out


if __name__ == "__main__":
    for lg in om.RULE:
        for t, v in vintage(lg).items():
            print(lg, t, v[:2])
