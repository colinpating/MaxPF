"""Synthetic release and dating checks. No cache or private data required."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archetypes as arch
from export_leads import HERE, build, read
from lead_dollars import marked


def test_weights_one_band_and_equal_calendar():
    d = pd.DataFrame(
        {
            "weight": [1.0, 1.0, 1.0, 0.25, 0.25, 0.25, 0.25, 1.0],
            "month": [4, 4, 11, 11, 11, 11, 11, 4],
            "year": [1] * 7 + [2],
        }
    )
    w = arch.wts(d)
    np.testing.assert_allclose(
        [w[:2].sum(), w[2], w[3:7].sum(), w[7]], [0.25, 0.125, 0.125, 0.5]
    )


def test_block_contains_all_openings():
    d = pd.DataFrame(
        {
            "year": np.repeat(np.arange(2019, 2025), 6),
            "month": [4, 4, 8, 8, 11, 11] * 6,
            "weight": 1.0,
            "age": 25,
            "exp": 2,
            "pos": "RB",
            "rnd": 0,
            "slot": 5,
            "rank0": [30, 70] * 18,
            "net": np.arange(36.0),
        }
    )
    before, _ = arch.predict(d, "sf", "winning")
    test = d.year.eq(2022)
    d.loc[test, "net"] += 1000
    after, _ = arch.predict(d, "sf", "winning")
    np.testing.assert_allclose(
        before.loc[test, ["base", "fitted"]], after.loc[test, ["base", "fitted"]]
    )
    assert not np.allclose(before.fitted, after.fitted)


def test_concession_and_missing_bounds():
    d = pd.DataFrame(
        {
            "id": list("ABC"),
            "buy": [True, False, False],
            "rnd": 0,
            "weight": 1.0,
            "year": 2023,
            "pay": [40, 0, 0],
            "redraw": [40, 0, 0],
            "cost": 10.0,
            "mark": [0.015, 0.01, np.nan],
            "q": 0.01,
            "ceiling": 0.02,
            "price": 100,
            "fitted": 10.0,
        }
    )
    r = arch.year_result(arch.targets(d, "market"), "market")
    assert np.isclose(r["effect"], 47 - 25)
    assert np.isclose(r["worst"], 47 - 150 / 3)
    assert np.isclose(r["best"], 47 + 50 / 3)
    r = arch.year_result(arch.targets(d, "winning"), "winning")
    assert np.isclose(r["effect"], 29.7 - 10 / 3)
    assert np.isclose(r["matched"], 39.7)
    free = arch.year_result(arch.targets(d, "market", 0), "market")
    assert np.isclose(free["worst"], 50 - 150 / 3)
    assert np.isclose(free["best"], 50 + 50 / 3)
    np.testing.assert_allclose(arch.targets(d, "winning", 0).net, [30, -10, -10])


def test_gates_and_zero_cost_export():
    rec = pd.Series(
        {
            "h": "A",
            "years": 7,
            "ids": 50,
            "sparse": 0,
            "claim": "market",
            "miss_a": 0.01,
            "miss_b": 0.01,
            "worst": 1,
            "zero": 3,
            "effect": 4,
            "absolute": 2,
            "fit": 2,
            "gain": 3,
            "holm": 0.02,
            "lo": 0.5,
            "plo": 0.5,
            "omit_lo": 0.5,
            "tight_hi": 1,
            "pay_hi": 1,
            "hi": 6,
            "phi": 7,
        }
    )
    assert arch.classify(rec) == ("Medium", False)
    for field, value in [
        ("pay_hi", -1),
        ("holm", 0.051),
        ("gain", -1),
        ("absolute", -1),
        ("worst", -1),
        ("h", "G"),
    ]:
        modified = rec.copy()
        modified[field] = value
        assert arch.classify(modified)[0] != "Medium"


def test_paired_cards_are_faithful_to_published_estimates():
    for key in ("sf", "1qb"):
        payload = build(key)
        assert json.loads((HERE / f"research-{key}.json").read_text()) == payload
        rows = read("archetype_effects.csv", key) | read("results.csv", key)
        cards = payload["leads"]
        assert payload["tradingCost"] == 0
        assert len({x["id"] for x in cards}) == len(cards)
        codes = ["H3"] + (["H1"] if key == "1qb" else []) + ["A", "B", "G", "F"]
        lines = [line for x in cards for line in x["lines"]]
        assert [line["id"] for line in lines] == codes
        assert len(cards[-1]["lines"]) == 2
        assert lines[0]["net"] == pytest.approx(
            13.17 if key == "sf" else -0.46, abs=0.005
        )
        for line in lines:
            h = line["id"]
            for kind, k in (("winning", "payout"), ("market", "market")):
                x = rows[h, kind]
                d = line[k]
                assert d["grade"] == x["grade"]
                assert d["n"] == int(x["n"])
                assert d["value"] == float(x.get("effect", x.get("estimate")))
                assert d["seasons"] == [float(x[t]) for t in ("lo", "hi")]
                assert d["players"] == [
                    float(x[t])
                    for t in (
                        ("players_lo", "players_hi")
                        if h.startswith("H")
                        else ("plo", "phi")
                    )
                ]
                assert d["sides"][0] - d["sides"][1] == pytest.approx(
                    d["value"], abs=1e-4
                )
            assert line["net"] == pytest.approx(
                line["payout"]["value"] + line["resale"], abs=1e-7
            )
            assert line["common"] <= min(line["payout"]["n"], line["market"]["n"])


def test_convert_before_averaging_and_preserve_missing_quotes():
    # Equal and opposite percentages still lose $5 on average at these prices.
    d = pd.DataFrame(
        {
            "cost": [100.0, 200.0, 50.0],
            "q": [0.1, 0.2, 0.05],
            "mark": [0.11, 0.18, np.nan],
        }
    )
    np.testing.assert_allclose(marked(d), [10.0, -20.0, np.nan])
    assert marked(d).mean() == pytest.approx(-5.0)
    # Proportional moves in opening dollar rates apply equally to the whole board.
    np.testing.assert_allclose(
        marked(d.assign(cost=d.cost * 1.5)), [15.0, -30.0, np.nan]
    )
    with pytest.raises(AssertionError):
        marked(d.assign(cost=[100.0, 250.0, 50.0]))
