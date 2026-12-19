"""No row-level archives needed for these tests."""

import json

import numpy as np
import pandas as pd

from ordered import HOME, annual, apply_rule, gate
from study import arr


def sample():
    d = pd.DataFrame(
        {
            "player_id": list("abcdefgh"),
            "pos": ["RB"] * 6 + ["WR", "QB"],
            "year": [1] * 3 + [2] * 3 + [1, 1],
            "tier": [1, 2, 4, 1, 2, 4, 1, 2],
            "pick": [9, 46, 300, 9, 46, 300, 9, 46],
            "age": 22,
            "rpar": 1.3,
            "rtouch": 90,
            "ropp": 100,
            "rshare": 0.45,
            "rgames": 10,
        }
    )
    for j in range(5):
        d[f"base{j}"] = 1.7
        d[f"cash{j}"] = 8.0
    return d


def test_frozen_scope_and_order():
    d = sample()
    base = arr(d, "base")
    paid = d.copy()
    paid[[f"cash{j}" for j in range(5)]] = -1e8
    frozen = json.loads((HOME / "winner2.json").read_text())
    for league in frozen["models"].values():
        for name, model in league.items():
            a = apply_rule(d, model)
            assert np.all(np.array(model["beta"]) >= 0)
            assert np.all(a >= 0)
            assert np.all(np.abs(a - base) <= 0.5 * base + 0.25 + 1e-12)
            assert np.all(np.diff(a[:3], axis=0) <= 0)
            assert np.all(np.diff(a[3:6], axis=0) <= 0)
            np.testing.assert_array_equal(a[6:], base[6:])
            np.testing.assert_array_equal(a[:, 4], base[:, 4])
            np.testing.assert_array_equal(a[3:6, 3:], base[3:6, 3:])
            np.testing.assert_array_equal(a, apply_rule(paid, model))
            np.testing.assert_array_equal(apply_rule(d, model, week=0)[:3], base[:3])
            if name in ("modern", "down", "pooled"):
                np.testing.assert_array_equal(a, base)
            else:
                assert np.any(a != base)


def test_unique_target_mass_and_training_cutoff():
    d = sample().iloc[[0, 3]].copy()
    d["player_id"] = "a"
    d["t"] = [2012, 2013]
    full = pd.DataFrame(
        {"value": [1.0, 2.0, 3.0, 1e9]},
        index=pd.MultiIndex.from_product([["a"], range(2013, 2017)]),
    )
    q = annual(d, full)
    assert q.target.max() == 2015
    assert q.groupby("target").mass.sum().tolist() == [1, 1, 1]
    assert (q.mass * q.par).sum() == 6


def test_gate_and_benchmarks():
    early = pd.read_csv(HOME / "grid2.csv")
    eras = pd.read_csv(HOME / "era2_train.csv")
    choices, selected = gate(early, eras)
    assert selected == "modern"
    assert choices == {"modern": 0, "pooled": 304, "down": 96}
    assert not early[early.safe].active.any()
    a = pd.read_csv(HOME / "checks2.csv")
    g = pd.read_csv(HOME / "guard2.csv")
    assert g[g.segment == "wrqb"].flips.sum() == 0
    main = a[(a.prior == "p") & (a["sample"] == "primary") & (a.metric == "decision")]
    assert main.classes.eq(8).all() and len(main) == 10
    assert (main[main.rule.isin(choices)].flips == 0).all()
    assert (main[main.lg.eq("sf") & ~main.rule.isin(choices)].change < 0).all()
    assert main[["class_lo", "class_hi", "player_lo", "player_hi"]].notna().all().all()
    assert a[a.rule.isin(choices)].change.abs().max() < 1e-10


def test_full_pooling_needs_overlap_and_error_and_down_needs_mechanism():
    scores = pd.read_csv(HOME / "grid2.csv")
    eras = pd.read_csv(HOME / "era2_train.csv")
    scores.loc[scores.old.eq(1), ["sf_gain", "1qb_gain"]] += 10
    assert gate(scores, eras)[1] == "pooled"
    more_error = scores.copy()
    more_error.loc[more_error.old.eq(1), "sf_mse"] += 1
    assert gate(more_error, eras)[1] == "modern"
    eras.loc[eras.start.eq(1999), "lo"] = 200
    scores.loc[scores.old.eq(0.1), ["sf_gain", "1qb_gain"]] += 5
    assert gate(scores, eras)[1] == "down"
    eras.loc[eras.metric.eq("retention"), "gap"] = -1
    assert gate(scores, eras)[1] == "modern"
