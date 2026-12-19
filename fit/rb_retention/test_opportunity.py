"""Invariants using synthetic inputs and aggregate research outputs."""

import json

import numpy as np
import pandas as pd

from opportunity import HOME, UNIT, attach, fit, weight


def test_order_and_time():
    for pos in UNIT:
        for kind in "ABC":
            params = [-2, 1, 0, 0] if kind == "A" else [-2, 1, 0.3, 0.7]
            x = np.linspace(0, 300, 3001)
            w = weight(pos, kind, params, x, x, 0, 40)
            assert w.min() >= 0 and w.max() <= 1 and (np.diff(w) <= 0).all()
            assert (np.diff(weight(pos, kind, params, 20, 8, 0, x)) <= 0).all()
            path = [
                weight(pos, kind, params, 30, 6, 0, 15, t)
                for t in np.linspace(0, 18, 1801)
            ]
            assert path[0] == 1 and np.all(np.diff(path) <= 1e-12)
            assert np.max(np.abs(np.diff(path))) <= 0.01 / 7 + 1e-10
            assert weight(pos, kind, params, 30, 6, 0, 15, 17) == weight(
                pos, kind, params, 30, 6, 1, 15, 0
            )


def test_no_future_opportunities():
    d = pd.DataFrame({"player_id": ["a", "b", "a"], "t": [2021, 2021, 2022]})
    w = pd.DataFrame(
        {
            "t": [2020, 2021, 2021, 2022, 2022],
            "player_id": "a",
            "week": [5, 14, 15, 3, 16],
            "opp": [8, 2, 3, 4, 100],
        }
    )
    v = attach(d, w)
    assert v.current.tolist() == [2, 0, 4]
    assert v.opps.tolist() == [10, 0, 17]


def test_fit_and_missing_tail():
    rng = np.random.default_rng(12)
    n = 120
    d = pd.DataFrame(
        {
            "pos": "TE",
            "entry": np.repeat([2009, 2010, 2011], 40),
            "lg": "sf",
            "player_id": np.arange(n),
            "career": 9,
            "opps": rng.integers(1, 90, n),
            "exp": 0,
            "year": 1,
            "pick": rng.integers(1, 260, n),
            "weight": 0.3,
        }
    )
    d["t"] = d.entry
    params = [1.2, 0.3, 0.25, 0.5]
    expected = weight("TE", "B", params, d.opps, 9, 0, d.pick)
    for j in range(5):
        d[f"n{j}"] = 0.0
        d[f"diff{j}"] = 1.0
        d[f"cash{j}"] = expected if j < 2 else np.nan
    result = list(fit(d, ("B", 2)))
    np.testing.assert_allclose(result[3], params, atol=1e-5)
    assert (np.array(result)[:, 2:] >= 0).all()


def test_holdout_accounting():
    lock = json.loads((HOME / "frozen3.json").read_text())
    assert lock["winner"] == "A" and not lock["eligible"]
    g = pd.read_csv(HOME / "guard3.csv")
    assert g[g.segment == "wrqb"].flips.sum() == 0
    a = pd.read_csv(HOME / "checks3.csv")
    primary = a[
        (a.prior == "p")
        & (a["sample"] == "primary")
        & (a.metric == "decision")
        & (a.group == "both")
    ]
    assert primary.classes.eq(8).all() and len(primary) == 8
    assert (primary[primary.rule.eq("A")].class_hi < 0).all()
    trace = pd.read_csv(HOME / "trace3.csv").groupby(["lg", "rule"]).contribution.sum()
    expected = primary.set_index(["lg", "rule"]).change.sort_index()
    np.testing.assert_allclose(trace, expected, atol=1e-7)
    assert (
        primary[["class_lo", "class_hi", "player_lo", "player_hi"]].notna().all().all()
    )
