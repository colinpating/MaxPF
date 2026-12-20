"""Offline regression tests for the August settlement and its public summaries."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def modules(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parent))
    for name in ("T", "D", "C", "S", "MARKETS", "RAW", "REDRAW"):
        monkeypatch.setenv(name, str(tmp_path))
    import trade_lifetime as life
    import trade_lifetime_stats as stats

    return life, stats


def test_keep_original_prediction_separate_from_full_call(modules):
    life, stats = modules
    df = pd.DataFrame(
        {
            "lg": ["sf"] * 3,
            "root": [1, 2, 3],
            "year": [2023, 2024, 2024],
            "date": [1, 2, 3],
            "id": [1, 2, 3],
            "n": [3, 2, 2],
            "types": [{"disagree": 1}, {}, {"disagree": 0}],
            "first": [-1, 2, 1],
            "full": [7, -2, np.nan],
            "market": [5, 1, -1],
            "cash": [-15, 4, 10],
            "check": [-14, 1, 2],
            "dp": [50, 0, np.nan],
            "mv": [-30, 4, np.nan],
        }
    )
    a = life.outcomes(df)
    d = stats.calls(a, "sf", "disagree")
    assert d.id.tolist() == [1, 3]
    assert stats.calls(a, "sf", "full_call").id.tolist() == [2]
    # Missing right stays missing. A zero terminal price is valid. Each mark counts once.
    assert np.isnan(d.iloc[1].market_end)
    assert a.loc[1, "market_end"] == 4
    assert a.loc[0, "half"] == -5
    assert a.loc[0, "redrawn"] == 36
    assert d.loc[0, "cash3"] == -15 and np.isnan(d.loc[1, "cash3"])
    assert (
        dict(stats.transitions(d.iloc[:1], "cash", "market_end"))["model_market"] == 1
    )


def test_weight_seasons_then_leagues_and_preserve_both_sides(modules):
    _, stats = modules
    g = pd.DataFrame(
        {
            "year": [2021, 2022, 2022, 2022],
            "root": [0, 1, 1, 2],
            "sign": [-1, 1, 1, 1],
            "cash": [100, 60, 60, 0],
            "identities": [["a", "b"], ["a", "c"], ["d", "e"], ["f", "g"]],
        }
    )
    r = stats.report(g, "cash", intervals=False)
    assert r["net"] == -35
    assert r["net_raw"] == 5
    assert r["hit"] == 37.5
    assert r["ties"] == 1


def test_august_uses_only_closed_vintage_and_future_round_mean(modules, monkeypatch):
    life, _ = modules

    def fake(f, filters=None):
        if f.name.startswith("week"):
            assert filters == [("t", "=", 2025)] and f.name == "week-17.parquet"
            return pd.DataFrame(
                {
                    "lg": ["sf"] * 79 + ["1qb"] * 79,
                    "w": 17,
                    "closed": True,
                    "entrant": True,
                    "player_id": list(range(79)) * 2,
                    **{v: 1 for v in life.V},
                }
            )
        assert f.name.endswith("-2026.parquet")
        return pd.DataFrame({"slot": range(1, 61), **{v: range(1, 61) for v in life.V}})

    monkeypatch.setattr(life.pd, "read_parquet", fake)
    monkeypatch.setattr(
        life,
        "calendar",
        lambda: (
            {2025: pd.Timestamp("2025-09-01"), 2026: pd.Timestamp("2026-09-01")},
            {(2025, 17): pd.Timestamp("2025-12-31")},
        ),
    )
    m = life.quotes()
    assert np.all(m.quote("sf", life.CLOSE, life.WHEN, 4) == 37)
    assert (
        m.quote("sf", life.CLOSE, life.WHEN, (2027, 1, "")).tolist()
        == [0] + [37 * 6.5] * 4
    )


def test_public_tables_reconcile_and_exclude_identifiers(modules):
    import re

    _, stats = modules
    p = Path(__file__).parent / "trades_lifetime"
    tables = {}
    for path in p.glob("*.csv"):
        assert not re.search(
            r"\d{13,}|00-\d{7}|api\.sleeper|[0-9a-f]{32}", path.read_text()
        )
        df = pd.read_csv(path)
        assert set(df.select_dtypes(exclude=["number", "bool"]).columns) <= {
            "lg",
            "group",
            "sample",
            "start",
            "end",
            "finish",
            "grade",
            "small",
            "sparse",
        }
        assert set(df.group) <= set(stats.TYPES) | {"full_call"}
        tables[path.stem] = df
    f = tables["family"]
    assert len(f) == 72
    for end, group in f.groupby("end"):
        assert set(group.group) == set(stats.TYPES)
        assert (group[group.trades == 0].p == 1).all()
        assert np.allclose(stats.holm(group.p), group.holm, atol=1e-5)
    s = tables["checks"]
    x = tables["flips"]
    for (lg, group, end), q in tables["annual"].groupby(["lg", "group", "end"]):
        z = s[
            (s["sample"] == "influence")
            & (s.lg == lg)
            & (s.group == group)
            & (s.end == end)
        ].iloc[0]
        assert np.isclose(q.hit.mean(), z.hit, atol=1e-5)
        assert np.isclose(q.margin.mean(), z.net, atol=1e-5)
        assert q.trades.sum() == z.trades
        matrix = x[(x.group == group) & (x.lg == lg) & (x.end == end)]
        assert len(matrix) == 3 and (matrix.iloc[:, 5:].sum(axis=1) == z.trades).all()


def test_desk_uses_paired_lifetime_totals():
    import json
    import re
    from pathlib import Path

    folder = Path(__file__).parent
    for lg, sizes in (("sf", (492, 449)), ("1qb", (182, 139))):
        text = (folder / f"trades-{lg}.json").read_text()
        assert not re.search(r"\d{13}|00-\d{7}|owner|_id|@|/tmp/|/home/", text)
        doc = json.loads(text)
        assert doc["close"] == "2026-08-28" and doc["through"] == 2025
        assert doc["basis"] == "model_end" and doc["discount"] == 0.08
        rows = doc["types"]
        assert (rows["full_call"]["n"], rows["disagree"]["n"]) == sizes
        assert rows["full_call"]["market"] < 0 < rows["full_call"]["margin"]
        assert rows["disagree"]["margin"] < 0
        assert len(rows) == (10 if lg == "sf" else 9)
        for k, r in rows.items():
            assert r["grade"] == r["audit"]["grade"] == ("Low" if r["audit"]["n"] else "Provisional")
            table = "checks" if k == "full_call" else "family"
            df = pd.read_csv(folder / f"trades_lifetime/{table}.csv")
            if k == "full_call":
                df = df[df["sample"] == "complete"]
            sub = df[(df.lg == lg) & (df.group == k)].set_index("end")
            expected = sub.loc["model_end"]
            assert r["n"] == expected.trades and r["margin"] == expected.net
            assert r["season95"] == [expected.net_lo, expected.net_hi]
            assert r["market"] == sub.loc["market_end"].net
            for field, total in (
                ("real", "cash"),
                ("left", "margin"),
                ("marketLeft", "market"),
            ):
                amounts = r["sides"][field]
                diff = amounts["sideA"] - amounts["sideB"]
                assert r[total] == pytest.approx(
                    diff + (0 if field == "real" else r["cash"]), abs=0.00002
                )
        assert len(doc["examples"]) == 4
        for x in doc["examples"]:
            for side in ("teamA", "teamB"):
                assert set(x[side]) == {
                    "received",
                    "real",
                    "left",
                    "marketLeft",
                    "opening",
                }
                assert set(x[side]["received"]) <= {"QB", "RB", "WR", "TE", "Pick"}
