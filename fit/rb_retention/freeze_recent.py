"""Fit once. January consumes the JSON directly and must never run this file."""

import hashlib
import json

import numpy as np
import pandas as pd

from continuous import apply, fitted, prices, training
from study import HOME, LG, W, aggregate, arr, load

CLASSES = tuple(range(2016, 2024))
SPECS = [
    ["A", 1, "flat", 0, k, f] for k in [200, 50, 10, 1] for f in [0.25, 0.5, 0.75, 1.0]
]
SPECS.insert(0, ["A", 1, "flat", 0, 200, 0.0])


def validation(d, lg):
    # Form A only. No production interaction or fitted era boundary.
    q = training(d, 2026, lg)
    assert set(q.entry) == set(CLASSES) and q.target.max() == 2025
    cv = np.empty((len(d), len(SPECS)))
    for c in CLASSES:
        fit = q[q.entry.ne(c)]
        test = d[d.entry.eq(c)]
        assert not set(fit.player_id) & set(test.player_id)
        w = prices(test, 3 - test.year)
        outcome = np.nan_to_num(arr(test, "cash"))
        assert np.isfinite(arr(test, "cash")[w > 0]).all()
        for j, spec in enumerate(SPECS):
            a = apply(test, fitted(fit, spec))
            cv[test.index, j] = ((a - outcome) * w).sum(1) * 37
    assert np.isfinite(cv).all()
    return aggregate(d, cv**2), q


def current(lg, model):
    filename = "dynasty_title" + ("_1qb" if lg == "1qb" else "") + ".csv"
    file = HOME.parent / "ktc/current" / filename
    a = pd.read_csv(file)
    a = a[a.pos.eq("RB") & a.exp.isin([0, 1]) & a.method.eq("one")].copy()
    a["year"] = a.exp.astype(int) + 1
    a["prod"] = 0.0
    for j in range(5):
        a[f"base{j}"] = a[f"t{2027 + j}"]
    base = arr(a, "base")
    new = apply(a, model)
    assert (new >= 0).all()
    mask = a.year.values[:, None] + np.arange(1, 6) > 5
    np.testing.assert_array_equal(base[mask], new[mask])
    before, after = base @ W, new @ W
    a["old"] = before
    a["new"] = after
    a["change"] = after - before
    matched = pd.read_csv(file.with_name("ktc_vs_" + filename))
    m = a.merge(matched[["player_id", "title5"]], on="player_id")
    np.testing.assert_allclose(m.old, m.title5_y, atol=0.00001)
    output = a[["name", "year", "pick", "old", "new", "change"]].sort_values(
        "old", ascending=False
    )
    return {
        "source_sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        "players": output.round(6).to_dict("records"),
    }


def run():
    d, _ = load("later")
    d = d[d.entry.isin(CLASSES)].copy()
    d["prod"] = 0.0
    fits = {}
    for lg in LG:
        fits[lg] = validation(d[d.lg.eq(lg)].reset_index(drop=True), lg)
    mse = np.mean([x for x, q in fits.values()], axis=0)
    best = int(np.argmin(mse))
    result = {
        "frozen": "2026-12-19",
        "test_season": 2026,
        "class_range": [2016, 2023],
        "max_training_season": 2025,
        "spec": SPECS[best],
        "cv": [],
        "formats": {},
    }
    for j, spec in enumerate(SPECS):
        result["cv"].append(
            {
                "ridge": spec[4],
                "fraction": spec[5],
                "pooled_rmse": float(np.sqrt(mse[j])),
                **{lg: float(np.sqrt(fits[lg][0][j])) for lg in LG},
            }
        )
    for lg, (scores, q) in fits.items():
        model = fitted(q, SPECS[best])
        result["formats"][lg] = {
            "model": model,
            "effective_slope": model["beta"][0] * SPECS[best][-1],
            "n": q.player_id.nunique(),
            **current(lg, model),
        }
    (HOME / "frozen_recent.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    print(result["cv"][0], result["cv"][best])
    for lg, data in result["formats"].items():
        a = pd.DataFrame(data["players"])
        print(lg, data["n"], data["model"], data["effective_slope"], len(a))
        print(a.iloc[[a.change.idxmax(), a.change.idxmin()]].to_string(index=False))


if __name__ == "__main__":
    run()
