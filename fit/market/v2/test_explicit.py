"""Offline aggregate contract and small counterexamples for the Insights export."""

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from directions import orient, stress
from explicit import avg, matches, score
from export_leads import build, explicit


@pytest.mark.parametrize("lg", ["sf", "1qb"])
def test_approved_companion(lg):
    old = build(lg)
    report = explicit(lg, old)
    assert report == json.loads((HERE / f"mature-{lg}.json").read_text())
    assert report["last"] == 2021 and report["first"] == (2019 if lg == "1qb" else 2021)
    for code, g in report["groups"].items():
        assert g["n"] == old["audit"][code]["n"]
        assert g["flips"] <= g["calls"]
        assert 0 < g["directcleanN"] <= g["directcalls"]
        assert 0 < g["players"] <= g["n"]
        assert all(type(x) is int or x is None for x in g.values())
        assert (g["edgeL"] is None) == (lg == "sf")
    for v in report["wr"].values():
        assert all(type(x) is int for x in v.values())


def fixture():
    return pd.DataFrame(
        [
            {
                "id": str(i),
                "pos": p,
                "pr": r,
                "age": 26,
                "exp": 2,
                "month": 8,
                "year": y,
                "price": c,
                "cost": c,
                "price_model": m,
                "paid": paid,
                "half": 10,
                "market": 20,
                "rnd": 0,
            }
            for i, p, r, y, c, m, paid in [
                (1, "WR", 13, 2020, 105, 90, 50),
                (2, "RB", 1, 2020, 100, 110, 100),
                (3, "QB", 1, 2020, 99, 140, 150),
                (4, "TE", 1, 2021, 105, 110, 100),
                (5, "WR", 12, 2020, 105, 92, 125),
                (6, "RB", 2, 2020, 105, 80, 60),
            ]
        ]
    )


def test_peers_and_direction():
    z = fixture()
    # $105 is just within 5% of $100. The TE is a different decision year.
    narrow = matches(z, "veteranVsOthers")
    assert set(narrow.id2) == {"2", "6"}
    book = matches(z, "veteranVsOthers", True, "price_model")
    assert set(book.id2) == {"2", "6"}
    sell = orient(book, True)
    assert list(sell.id2) == ["2"]
    assert score(sell)["dollars"] == 50
    assert orient(book, False).empty
    z.loc[z.id == "2", "paid"] = -3000
    assert list(matches(z, "veteranVsOthers").id2) == list(narrow.id2)
    assert (
        score(orient(matches(z, "veteranVsOthers", True, "price_model"), True))[
            "dollars"
        ]
        == -3050
    )


def test_deletions_remove_assets_across_all_dates_and_both_sides():
    rows = pd.DataFrame(
        [
            (y, a, b, (a + 1) * (b - 3))
            for y in (2019, 2020)
            for a in range(5)
            for b in range(6, 11)
        ],
        columns=["year", "unit", "id2", "gain"],
    )
    # The last asset dominates as a peer across several purchases.
    rows.loc[rows.id2 == 10, "gain"] += 500
    expected = min(
        avg(rows[(rows.unit != a) & (rows.id2 != a)], ["gain"]).gain
        for a in set(rows.unit) | set(rows.id2)
    )
    assert np.isclose(stress(rows)["delete1"], expected)


def test_distinct_markets_and_zero_missing_quotes():
    d = pd.read_csv(HERE / "explicit_current.csv")
    picks = d[d.season.notna()]
    assert len(picks) == 30 and (picks.n == 12).all()
    assert picks.loc[picks.rnd == 5, "mean"].isna().all()
    assert (picks.loc[picks.rnd < 5, "quoted"] == 12).all()
    hist = pd.read_csv(HERE / "explicit_history.csv")
    assert not hist.duplicated(["lg", "key"]).any()
    assert set(hist.lg) == {"1qb", "sf"}
    assert np.allclose(hist.cost - hist.paid, hist.priceBias, atol=0.0002)


def test_full_book_reconstructs_both_previous_settlements():
    # Includes the boundary pair with an exact 210/200 price ratio in 2021.
    current = pd.read_csv(HERE / "explicit_history.csv").set_index(["lg", "key"])
    for lg in ("1qb", "sf"):

        def result(subfolder, lg=lg):
            d = pd.read_csv(HERE / subfolder / "lifetime_results.csv")
            return d[d.lg == lg].set_index("h")

        market, desk = result("."), result("model_close")
        for code in ["depth", "G", "QB", "swap", "TE", "D"]:
            if code not in market.index:
                continue
            group = current.loc[(lg, {"D": "older", "G": "first"}.get(code, code))]
            assert group.allN == market.loc[code, "buyers"]
            assert np.isclose(group.allmarketedge, market.loc[code, "net"], atol=0.0002)
            assert np.isclose(
                group.allhalfedge,
                (desk.loc[code, "net"] + market.loc[code, "net"]) / 2,
                atol=0.0002,
            )


def test_buyer_claims_and_uncertainty():
    # Cohort averages, three deletions on either side and the 95% player
    # resample answer different questions. Never turn the stars into a sale.
    data = explicit("1qb", build("1qb"))
    tiers = [data["wr"][k] for k in ("WR1", "WR13", "WR25", "WR49")]
    assert [x["halfedge"] for x in tiers] == [-265, -260, -117, -95]
    assert all(max(x["trimOne"], x["trim"]) < 0 for x in tiers)
    assert [(x["epL"], x["epH"]) for x in tiers] == [
        (-565, 29), (-438, -70), (-204, -23), (-143, -30)]
    assert [tiers[0][k] for k in ("price_model", "paid", "cost")] == [448, 610, 725]
    for lg in ("sf", "1qb"):
        report = build(lg)
        groups = explicit(lg, report)["groups"]
        for card in report["leads"]:
            g = groups[card["id"]]
            if "$" in card["title"]:
                assert re.findall(r"\$(\d+)", card["title"]) == [str(abs(g["halfedge"]))]
