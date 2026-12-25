"""Public contracts and synthetic boundary checks. No private inputs needed."""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent


@pytest.fixture
def mod(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(HERE))
    for name in ("T", "R", "D", "C", "S", "MARKETS", "RAW", "REDRAW"):
        monkeypatch.setenv(name, str(tmp_path))
    import pos_boards
    import positional

    return pos_boards, positional


def test_draft_cut_and_slots(mod):
    b, _ = mod
    d = pd.DataFrame(
        [
            ("a", "a", 2025, "RB", 1, False),
            ("b", "b", 2026, "QB", 2, False),
            ("2026 Early 1st", None, None, None, 10, True),
            ("2026 Mid 1st", None, None, None, 7, True),
            ("2026 Late 1st", None, None, None, 4, True),
            ("2026 Pick 1.02", None, None, None, 9, True),
            ("2027 1st", None, None, None, 5, True),
        ],
        columns=["id", "name", "entry", "pos", "price", "pick"],
    )
    d["name"] = d.id
    assert list(b.player_book(d, 2026).index) == ["a"]
    assert list(b.player_book(d, 2027).index) == ["b", "a"]
    assert list(b.slots(d, 2026)[:12]) == [10, 9, 10, 10, 7, 7, 7, 7, 4, 4, 4, 4]
    assert list(b.slots(d, 2027)[:12]) == [5] * 12


def test_first_season_discount_and_seal(mod, monkeypatch):
    b, p = mod
    d = pd.DataFrame({"pos": ["WR"] + ["PICK"] * 48, "price": 1}, index=["x", *b.PICKS])
    v = pd.DataFrame(np.ones((49, 5)), index=d.index, columns=p.V)
    monkeypatch.setattr(p, "vintage", lambda *args: v)
    r = {"month": "2023-08", "base": 2022, "week": 17, "first": 2023, "draft": 2024}
    a, cov = p.price_vector(d, r, 50, "1qb")
    np.testing.assert_allclose(a[0], 37 * 1.08 ** -np.arange(5))
    np.testing.assert_allclose(a[1], 37 * 1.08 ** -np.arange(1, 6))
    assert cov == 100


def test_full_replay_and_terminal_once(mod, monkeypatch):
    b, p = mod
    from lifetime import discount, CLOSE

    ids = ["x", *b.PICKS]
    d = pd.DataFrame({"pos": ["WR"] + ["PICK"] * 48, "price": 1}, index=ids)
    rookies = [f"r{i}" for i in range(48)]
    aug = pd.DataFrame(0.0, index=[*ids, *rookies], columns=p.V)
    aug.v0 = 1
    aug.loc["x", "v1"] = 1.08
    monkeypatch.setattr(p, "vintage", lambda *args: aug)
    cash = pd.Series(
        [-10, 108, 9999, 50, 99, 9999],
        index=pd.MultiIndex.from_tuples(
            [
                ("x", 2019),
                ("x", 2025),
                ("x", 2026),
                ("r0", 2020),
                ("r0", 2025),
                ("r0", 2019),
            ]
        ),
    )
    order = pd.DataFrame({"id": rookies, "season": 2020, "slot": range(1, 49)})
    monkeypatch.setattr(p, "outcomes", lambda _: (cash, order))
    r = {"month": "2019-08", "first": 2019, "draft": 2020}
    price = p.settlement(d, r, 50, "1qb")
    rate = lambda date: discount("2019-08-31", date)
    assert price["WR"] == pytest.approx(
        [-10 * rate("2019-12-31") + 108 * rate("2025-12-31"), 74 * rate(CLOSE)],
        abs=0.005,
    )
    assert price["PICK"] == pytest.approx(
        [50 * rate("2020-12-31") + 99 * rate("2025-12-31"), 48 * 37 * rate(CLOSE)],
        abs=0.005,
    )
    r.update(month="2026-08", first=2026, draft=2027)
    assert p.settlement(d, r, 50, "1qb")["PICK"] == pytest.approx(
        [0, 48 * 37 / 1.08], abs=0.005
    )
    r.update(month="2026-09", first=2027)
    assert p.settlement(d, r, 50, "1qb") is None


def test_percentile_bridge_preserves_real_quotes(mod):
    b, _ = mod
    a = pd.DataFrame(
        {"price": np.arange(1, 101), "pos": "TE"}, index=list(map(str, range(100)))
    )
    d = a.copy()
    d.price *= 10
    raw = d.drop("80")
    p = pd.Series(np.arange(1, 49), index=b.PICKS)
    combined = b.basket(raw, p, 100, a, p)
    assert not combined.loc["80", "direct"] and combined.loc["80", "price"] == 810
    np.testing.assert_array_equal(combined.loc[raw.index, "price"], raw.price)
    np.testing.assert_array_equal(combined.loc[p.index, "price"], p)


@pytest.mark.parametrize("lg,n", [("sf", 300), ("1qb", 288)])
def test_exports(lg, n):
    text = (HERE / f"positional-{lg}.json").read_text()
    assert not re.search(r"00-\d{7}|\d{16}|@|/home/|/tmp/|player_id|NaN|Infinity", text)
    data = json.loads(text)
    assert data["players"] == n and data["slots"] == 48 and data["week"] == 14
    assert len(data["months"]) == 95
    assert "generic" in data["basis"]
    assert data["ktcPower"] == 1.9
    assert set(data["published"]["live"]["perTeam"]) == {"QB", "RB", "WR", "TE", "PICK"}
    assert (
        data["published"]["live"]["total"] != data["today"][f"ktc-{n}"]["live"]["total"]
    )
    for row in data["months"]:
        assert row["first"] == row["base"] + 1
        if row["base"] == 2026:
            assert row["week"] <= 14
        for market in ["ktc", "dp"]:
            q = row[market]
            if q is None:
                continue
            assert row[market + "Date"][:7] <= row["month"]
            if lg == "sf" and market == "dp":
                assert row["dpDate"] >= "2020-10-16"
            assert q["coverage"] >= 97
            if lg == "1qb":
                assert q["live"] == q["current"]
            assert (q["then"] is None) == (
                row["month"] < ("2025" if lg == "sf" else "2023")
            )
            for k, v in q.items():
                if isinstance(v, dict) and k in {"live", "current", "share", "then"}:
                    assert abs(sum(v.values()) - 100) < 0.005
            assert not any("paid" in k.lower() for k in q)
            for name, model in [("lifetime", "live"), ("premiumLifetime", "current")]:
                if name == "premiumLifetime" and lg == "1qb":
                    continue
                result = q[name]
                assert (result is not None) == (row["month"] <= "2026-08")
                if not result:
                    continue
                assert set(result) == set(q[model])
                amounts = np.array(list(result.values()))
                assert amounts.shape == (5, 2) and np.isfinite(amounts).all()
                if row["first"] == 2026:
                    assert not amounts[:, 0].any()
                if row["month"] == "2026-08":
                    for role, value in result.items():
                        assert sum(value) * 100 / amounts.sum() == pytest.approx(
                            q[model][role], abs=0.001
                        )
    last = data["months"][-1]
    assert last["ktc"]["direct"] == n and last["ktc"]["pickDirect"] == 48
    assert set(data["today"]) == {f"ktc-{n}"}
    for rule, z in data["today"][f"ktc-{n}"].items():
        assert abs(sum(z["perTeam"].values())) < 0.31
        if rule != "transition":
            assert z["share"] == last["ktc"][rule]
        for p, gap in z["perTeam"].items():
            expected = (z["share"][p] - last["ktc"]["share"][p]) / 100 * z["total"] / 12
            assert gap == pytest.approx(expected, abs=0.06)


@pytest.mark.parametrize("lg,column,n", [("sf", "sf", 300), ("1qb", "oneqb", 288)])
def test_latest_share_matches_the_full_ktc_list(lg, column, n):
    k = pd.read_csv(HERE.parents[1] / "ktc/history/sources/ktc_2026-12-18.csv")
    k[column + "_base"] = k[column]
    if lg == "sf":  # KTC's TE+ setting
        te = k.pos == "TE"
        k["sf"] = k.sf.where(~te, (1.1 * k.sf + k.sf_rank / 500 * 250 + 50).clip(upper=9998))
    last = json.loads((HERE / f"positional-{lg}.json").read_text())["months"][-1]
    assert k.scraped.iloc[0].startswith(last["ktcDate"])
    p = k[k.pos != "PICK"].nlargest(n, column + "_base")[["pos", column]]
    tiers = k[k.name.str.match(rf"{last['draft']} (Early|Mid|Late) ")][["pos", column]]
    x = pd.concat([p, *[tiers] * 4])
    s = (x[column] ** 1.9).groupby(x.pos).sum()
    for role, share in last["ktc"]["share"].items():
        assert share == pytest.approx(100 * s[role] / s.sum(), abs=0.01)


def test_flat_dp_prices_never_overwrite_observed_ktc():
    for lg in ("sf", "1qb"):
        rows = json.loads((HERE / f"positional-{lg}.json").read_text())["months"]
        flags = [r for r in rows if r.get("pickBridgeDate")]
        assert [r["month"] for r in flags] == ["2022-02", "2023-02"]
        for r in flags:
            assert r["flatDP"] and r["ktc"]["pickDirect"] == 0
            assert r["pickBridgeDate"] < r["dpDate"]
            assert r["unadjustedKTC"]["PICK"] > r["ktc"]["share"]["PICK"]


def test_no_last_month_splice(mod, monkeypatch):
    b, p = mod
    d = pd.DataFrame({"pos": "PICK", "price": 1}, index=b.PICKS)
    z = pd.DataFrame(1.0, index=d.index, columns=p.V)
    monkeypatch.setattr(p, "vintage", lambda *args: z)
    monkeypatch.setattr(p, "closing", lambda *args: 3 * z)
    r = {"month": p.TODAY, "base": 2026, "week": 14, "draft": 2027, "first": 2027}
    for lg, rule in [("sf", 100), ("sf", 125), ("1qb", 50)]:
        series = p.price_vector(d, r, rule, lg)[0]
        np.testing.assert_allclose(series[:, 0], 37)
        np.testing.assert_allclose(p.price_vector(d, r, rule, lg, True)[0], 3 * series)


def test_attribution_reconciles_to_adjacent_quotes():
    a = pd.read_csv(HERE / "position_audit.csv")
    assert len(a) == 36 * 3 * 2
    for (lg, rule, pos), d in a.groupby(["league", "rule", "pos"]):
        q = json.loads((HERE / f"positional-{lg}.json").read_text())
        marks = {
            r["month"]: r["ktc"]["current" if rule == 125 else "live"][pos]
            for r in q["months"]
            if r["ktc"]
        }
        np.testing.assert_allclose(d.share, d.month.map(marks), atol=0.0006)
        moves = d.filter(regex="_pp$").sum(axis=1)
        previous = d.share.shift(fill_value=marks["2023-12"])
        np.testing.assert_allclose(d.share - previous, moves, atol=0.001)
        np.testing.assert_allclose(
            d.dollars,
            d[["nfl", "low", "tail", "entrants", "blend"]].sum(axis=1),
            atol=0.0005,
        )
        assert d.loc[~d.month.str.endswith("-09"), "roll_pp"].eq(0).all()
