"""Synthetic date, settlement, scoring, and privacy checks. No external cache required."""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent


@pytest.fixture
def modules(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(HERE))
    for name in ("T", "D", "C", "S", "MARKETS", "RAW", "REDRAW"):
        monkeypatch.setenv(name, str(tmp_path))
    import trade_boards as boards
    import trade_book as book
    import trade_results as result

    return book, boards, result


def test_clock_and_round_prices(modules):
    _, b, _ = modules
    starts = {2023: 10, 2024: 100}
    closes = {(2023, 17): 90, (2024, 1): 120}
    assert b.checkpoint(99, starts, closes) == (2024, 2023, 17, 0)
    assert b.checkpoint(100, starts, closes) == (2025, 2023, 17, 1)
    assert b.checkpoint(120, starts, closes) == (2025, 2024, 1, 0)
    assert b.before([2, 6, 9], 6) == 2
    p = b.Prices.__new__(b.Prices)
    p.pick = {("sf", 2024): np.arange(1, 61)[:, None] * np.ones((1, 5))}
    p.entrants = {(2023, "new")}
    p.values = {("sf", 2023, 17): {"new": np.arange(5)}}
    dt = pd.Timestamp("2024-03-10")
    when = (2024, 2023, 17, 0)
    assert p.quote("sf", dt, when, "new") is None
    assert (
        p.quote("sf", pd.Timestamp("2024-09-05"), (2025, 2023, 17, 1), "new")[0] == 37
    )
    assert p.quote("sf", dt, when, (2025, 2, "")).tolist() == [0] + [18.5 * 37] * 4
    assert p.quote("sf", dt, when, (2024, 2, 1))[0] == 13 * 37


def test_right_moves_twice_and_never_prices_from_eventual_pick(monkeypatch, modules):
    m, _, _ = modules
    info = {
        "settings": {"rounds": 4},
        "season": "2023",
        "start_time": 100,
        "last_picked": 500,
    }
    pick = {"season": "2023", "roster_id": 5, "owner_id": 3, "round": 2}
    selection = {"roster_id": 6, "player_id": "chosen"}
    draft = (info, {2: 3, 4: 5, 6: 6}, {(2, 4): [selection]})
    monkeypatch.setattr(m, "drafts", lambda _: [draft])
    assert m.resolve("a", pick, 50, {("a", 2023): "future"}) == (
        4,
        selection,
        None,
        False,
    )
    assert m.resolve("a", pick, 200, {("a", 2023): "future"}) == (
        4,
        selection,
        4,
        False,
    )
    monkeypatch.setattr(m, "drafts", lambda _: [draft, draft])
    assert m.resolve("a", pick, 200, {("a", 2023): "future"})[1] is None


def test_cash_and_nonparticipant(modules):
    book, _, _ = modules
    replay = book.Replay.__new__(book.Replay)
    cash = pd.Series({"a": -10.0})
    replay.pay = {2025: (cash, cash, {"a", "active"})}
    assert replay.dollars("a", 2025, None)[0] == -10
    assert replay.dollars("out", 2025, None)[0] == 0
    assert replay.dollars(None, 2025, 2026)[0] == 0
    assert np.isnan(replay.dollars("active", 2025, None)[0])
    assert np.isnan(replay.dollars(None, 2025, 2024)[0])
    v = book.summarize(
        [
            {
                "market": 4,
                "model": np.array([1, 108, 0, 0, 0]),
                "cash": np.array([[1, 1], [108, 108]]),
            }
        ],
        2,
    )
    assert v["real"] == 1
    assert v["matched"] == v["allcash"] == pytest.approx(101)


def test_direction_and_eligibility(modules):
    b, _, _ = modules
    deal = [
        [{"pos": "RB", "age": 22, "drop": True, "market": 3}],
        [
            {"pos": "WR", "age": 26, "drop": False, "market": 2},
            {"pos": "WR", "age": 25, "drop": False, "market": 2},
        ],
    ]
    totals = [{"market": 3, "first": 10}, {"market": 4, "first": 1}]
    tags = b.classify(deal, totals, [-1, 1], "1qb", 0)
    assert tags == {
        "rb": 0,
        "disagree": 0,
        "drop": 0,
        "younger": 0,
        "consolidation": 0,
        "contender": 1,
    }
    assert b.classify(deal[::-1], totals[::-1], [1, -1], "sf", 0.5) == {
        k: 1 - v for k, v in tags.items()
    }


def test_clusters_are_global_and_seasons_rebalanced(modules):
    _, _, r = modules
    a = pd.DataFrame(
        {
            "net": [5.0, 5.0, 5.0, -5.0],
            "year": [1, 1, 1, 2],
            "root": [1, 1, 2, 2],
            "identities": [["a", "b", "c"], ["c", "x"], ["a", "x"], ["c", "x"]],
        }
    )
    assert r.mu(a, a.net) == 0
    for mode in [True, False]:
        bounds, missing = r.clustered(a, mode, 1000)
        assert list(bounds) == [0.0, 0.0]
        assert missing > 0.01
    a["first0"] = [1, 2, 3, 4]
    a["first1"] = [2, 3, 4, 5]
    a["real0"] = [1, 1, 1, 0]
    a["real1"] = [1, 1, 1, 5]
    assert r.rates(a)["winPct"] == 75.0


def test_public_release():
    for label in ("sf", "1qb"):
        text = (HERE / "first_season" / f"trades-{label}.json").read_text()
        assert not re.search(
            r"\d{13}|00-\d{7}|owner_id|user_id|league_id|transaction_id|@", text
        )
        d = json.loads(text)
        assert len(d["types"]) == 9
        for row in d["types"].values():
            if row["n"]:
                assert sum(row["horizons"].values()) == row["n"]
                a = row["sides"]["real"]
                assert a["sideA"] - a["sideB"] == pytest.approx(row["margin"], abs=2e-7)
        for example in d["examples"]:
            for side in ("teamA", "teamB"):
                assert set(example[side]["received"]) <= {
                    "QB",
                    "RB",
                    "WR",
                    "TE",
                    "Pick",
                }


def test_multiple_drafts_require_unique_transfer(monkeypatch, modules):
    book, _, _ = modules
    info = {
        "settings": {"rounds": 4},
        "season": "2023",
        "start_time": 100,
        "last_picked": 500,
    }
    pick = {
        "season": "2023",
        "roster_id": 5,
        "owner_id": 3,
        "previous_owner_id": 6,
        "round": 2,
    }
    selection = {"roster_id": 3, "player_id": "chosen"}
    one = (dict(info, draft_id="first"), {4: 5}, {(2, 4): [selection]})
    two = (dict(info, draft_id="last"), {2: 5}, {(2, 2): [{"player_id": "other"}]})
    monkeypatch.setattr(book, "drafts", lambda _: [one, two])
    monkeypatch.setattr(book, "cached", lambda path: [pick] if "first" in path else [])
    assert book.resolve("a", pick, 50, {("a", 2023): "future"}) == (
        4,
        selection,
        None,
        False,
    )
    monkeypatch.setattr(book, "cached", lambda path: [pick])
    assert book.resolve("a", pick, 50, {("a", 2023): "future"})[1] is None
