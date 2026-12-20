"""Run offline against public aggregates. No replay or sealed year required."""

import json
from pathlib import Path
import re
import sys

import pandas as pd
import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from confidence import METRICS, average, evaluate, grade, measures, verdict
from confidence_cards import queue, read


def test_error_sign_and_direction():
    assert verdict(10, -11, 100, 1) == "likely market inefficiency"
    assert verdict(10, -11, 100, -1) == "unresolved"
    assert verdict(10, 5, 100, 1) == "unresolved"
    assert verdict(-18, -50, 100, 1) == "unresolved"
    assert verdict(11, 10, 100, -1) == "likely model deficiency"
    assert grade("unresolved", True, True) == "Medium"
    assert grade("likely market inefficiency", True, True) == "High"
    assert grade("likely model deficiency", False, True) == "Low"


def test_trade_price_error_is_the_difference():
    row = measures((250, 200, 300), (200, 150, 180), True)
    assert row["scale"] == 175
    assert row["ours"] == row["theirs"] == -70
    assert row["edge"] == 120
    assert measures((250, 200, 300), (200, 150, 180), False)["ours"] == -50


def test_balance_and_cut():
    d = pd.DataFrame(
        [
            dict(
                year=y,
                focus=p,
                block=p,
                people=[],
                flags=set(),
                **measures((1, 2, paid), (1, 1, 5), False),
            )
            for y, p, paid in [
                (2019, 0, 4),
                (2019, 0, 8),
                (2019, 1, 2),
                (2021, 1, 6),
                (2022, 2, 8000),
            ]
        ]
    )
    assert average(d[d.year <= 2021]).earned == 5
    out = evaluate("1qb", "purchase", "depth", d, -1)
    assert out["earned"] == 5 and out["n"] == 3
    assert out["expanded"]["earned"] > 1000
    assert (
        evaluate("1qb", "purchase", "depth", d[d.year > 2021], -1)["grade"]
        == "Provisional"
    )


@pytest.mark.parametrize("lg,count", [("sf", 34), ("1qb", 32)])
def test_public_audits(lg, count):
    text = (HERE / f"confidence-{lg}.json").read_text()
    assert not re.search(r"\d{13}|00-\d{7}|owner|_id|@|/tmp/|/home/", text)
    allrows = json.loads(text)
    assert len(allrows) == count
    reviews = queue(lg)
    assert set(reviews) == ({"QB"} if lg == "sf" else {"H2", "younger"})
    for r in allrows:
        if not r["n"]:
            assert r["grade"] == "Provisional" and "earned" not in r
            continue
        assert max(r["years"]) <= 2021
        assert r["grade"] == grade(r["verdict"], r["screen"], r["mechanism"])
        assert r["verdict"] == verdict(r["ours"], r["theirs"], r["scale"], r["sign"])
        assert r["ours"] - r["theirs"] == pytest.approx(r["gap"], abs=0.02)
        assert r["cleanN"] <= r["n"] and r["n"] <= r["pairs"]
        for k in METRICS:
            assert sum(v[k] for v in r["annual"].values()) / len(
                r["years"]
            ) == pytest.approx(r[k], abs=0.011)
        if r["group"] == "trade":
            assert not r["drivers"]
        if r["grade"] == "High":
            assert r["id"] == "depth" and lg == "1qb"
            assert r["clean"]["gap"] < 0 and r["weekly"]["gap"] < 0
            assert r["wide"] == "unresolved"
    research = json.loads((HERE / f"research-{lg}.json").read_text())
    assert research["review"] == reviews
    assert set(research["reviewNotes"]) == set(reviews)
    assert all(0 < len(text) <= 420 for text in research["reviewNotes"].values())
    assert json.loads((HERE / f"positional-{lg}.json").read_text())["audit"] == read(
        lg, "position"
    )
    rows = json.loads((HERE / f"trades-{lg}.json").read_text())["types"]
    assert {k: v["audit"] for k, v in rows.items()} == read(lg, "trade")
