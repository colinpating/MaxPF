"""Clock cliffs stay visible. Xfails here have no effect on Wednesday publication."""

import gzip
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fit.ktc import moves, nflweek

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "fit/inseason/clock_guard.csv"


def record(w, price, method="A", name="player"):
    one = {"method": "one", "annual": dict(enumerate([price / 37, 0, 0, 0, 0], 2027))}
    return {
        "week": w,
        "as_of": f"2026-12-{w:02}T00:00:00Z",
        "season": 2026,
        "model_hash": method,
        "input_sha256": {"raw": str(w)},
        "roster_sha256": "owners",
        "board_version": "p1",
        "players": {lg: {name: one} for lg in moves.FORMATS},
        "picks": {lg: {} for lg in moves.FORMATS},
    }


def bridge(old, new, *prices):
    return {
        "previous": old["as_of"],
        "model_hash": old["model_hash"],
        "inputs": moves.identity(new),
        "quotes": {
            lg: [dict.fromkeys(new["players"][lg], p) for p in prices]
            for lg in moves.FORMATS
        },
    }


def test_actual_news_is_allowed_and_release_is_separate():
    old, new = record(13, 500), record(14, 100)
    b = moves.make_bridge(
        old,
        new,
        None,
        lambda path, evidence, clock: {
            lg: {"player": [100 / 37, 0, 0, 0, 0]} for lg in moves.FORMATS
        },
        new["picks"],
    )
    r = moves.check(old, new, b, [])[0]
    assert (
        r["news"] == pytest.approx(-400)
        and abs(r["calendar"]) < 1e-8
        and not r.get("blocked")
    )
    with pytest.raises(ValueError, match="Release attributed"):
        moves.check(old, new, bridge(old, new, 510, 505), [])
    new["model_hash"] = "B"
    r = moves.check(old, new, bridge(old, new, 510, 505), [])[0]
    assert [r[k] for k in ("news", "calendar", "release")] == pytest.approx(
        [10, -5, -405]
    )
    assert not r.get("blocked")


def test_pure_knot_needs_exact_reviews_for_both_formats():
    old, new = record(13, 500), record(14, 100)
    b = bridge(old, new, 500, 100)
    rows = moves.check(old, new, b, [])
    assert [r["calendar"] for r in rows] == [-400, -400]
    notes = [
        dict(r["blocked"][0], reason="Reviewed migration", reviewer="maintainer")
        for r in rows
    ]
    assert all(r["reviews"] for r in moves.check(old, new, b, notes))
    for change in [
        {"id": "other"},
        {"reviewer": ""},
        {"reason": None},
        {"after": 101},
        {"model_hash": "B"},
        {"previous": "stale"},
    ]:
        a, c = moves.check(old, new, b, [dict(notes[0], **change), notes[1]])
        assert "blocked" in a and "reviews" in c
    assert "blocked" in moves.check(old, new, b, notes + notes)[0]


@pytest.mark.parametrize(
    "v,w,blocked",
    [(500, 450, False), (500, 449.99, True), (5, 30, False), (5, 30.01, True)],
)
def test_limit_uses_pre_clock_price_even_when_news_masks_it(v, w, blocked):
    old, new = record(13, w), record(14, w)
    r = moves.check(old, new, bridge(old, new, v, w), [])[0]
    assert bool(r.get("blocked")) == blocked


def test_missing_or_unrelated_replay_cannot_sneak_through():
    old, new = record(12, 100), record(14, 100, "B")
    for b in (
        bridge(old, new, 100, 100),
        bridge(old, new, 100, np.nan, 100),
        dict(bridge(old, new, 100, 100, 100), inputs=None),
    ):
        with pytest.raises(ValueError):
            moves.check(old, new, b, [])
    b = bridge(old, new, 100, 100, 100)
    del b["quotes"]["1qb"][1]["player"]
    with pytest.raises(ValueError):
        moves.check(old, new, b, [])
    r = moves.check(old, new, bridge(old, new, 100, 200, 100), [])[0]
    assert r["calendar"] == 0 and len(r["blocked"]) == 2
    r = moves.check(old, new, bridge(old, new, 100, 115, 130), [])[0]
    assert len(r["blocked"]) == 1 and r["blocked"][0]["end"] == 14


def test_first_quote_not_treated_as_change_from_zero():
    old, new = record(13, 500), record(14, 430, name="other")
    r, s = moves.check(old, new, bridge(old, new, 400, 430), [])[:2]
    assert r["status"] == "new" and r["news"] is None and r["calendar"] == 30
    assert s["status"] == "unpriced" and "calendar" not in s


def test_gate_stops_before_publication_and_preserves_breakdown(tmp_path, monkeypatch):
    old, new = record(13, 500), record(14, 100)
    monkeypatch.setattr(moves, "previous", lambda *args: old)
    pending = tmp_path / "pending"
    pending.mkdir()
    (pending / "dynasty_title.csv").write_text("player_id,name\nplayer,Example\n")
    current = tmp_path / "current"
    current.mkdir()

    def prior(d, e, w):
        assert (d, e, w) == (pending, 14, 13)
        return {lg: {"player": [500 / 37, 0, 0, 0, 0]} for lg in moves.FORMATS}

    with pytest.raises(ValueError, match="Calendar cliff"):
        moves.audit(new, None, pending, current, prior)
    assert not list(current.iterdir())
    assert "Example" in (pending / "summary.txt").read_text()
    assert all(
        r["blocked"]
        for r in json.loads((pending / "calendar.json").read_text())["changes"]
    )
    monkeypatch.delenv("REDUX_BRIDGE", raising=False)
    with pytest.raises(ValueError, match="Changed model"):
        moves.audit(dict(new, model_hash="release2"), None, pending, current, prior)


def test_pointer_fails_closed(tmp_path, monkeypatch):
    old, new = record(13, 500), record(14, 100)
    monkeypatch.setattr(moves, "published", lambda *args: old)
    root = tmp_path / "archive"
    root.mkdir()
    (tmp_path / "calendar.json").write_text(json.dumps({"as_of": old["as_of"]}))
    with pytest.raises(ValueError, match="Restore"):
        moves.previous(root, tmp_path, new)
    path = root / (old["as_of"].replace(":", "-") + ".json.gz")
    path.write_bytes(gzip.compress(json.dumps(old).encode()))
    assert moves.previous(root, tmp_path, new)["week"] == 13
    path.write_bytes(gzip.compress(json.dumps(record(13, 100)).encode()))
    with pytest.raises(ValueError, match="disagree"):
        moves.previous(root, tmp_path, new)


def test_slot_and_ownership_independent_calendar():
    published = moves.published(ROOT / "fit/ktc/current", 2026)
    for lg in moves.FORMATS:
        assert len(published["picks"][lg]) == 180
        assert len(moves.totals(published, lg)) >= 180 + 400
    assert moves.dollars(
        dict(enumerate([0, 0, 10, 0, 0, 0, 1], 2027)), 2026
    ) == pytest.approx(37 * (10 / 1.08**2 + 1 / 1.08**6))
    with pytest.raises(ValueError):
        moves.dollars({2028: 1}, 2026)


def test_slate_threshold_and_fantasy_close(tmp_path):
    def week(finals):
        rows = [
            (2026, "REG", w, f"H{i}", f"A{i}", 0 if i < n else None)
            for w, n in finals
            for i in range(16)
        ]
        pd.DataFrame(
            rows,
            columns=[
                "season",
                "game_type",
                "week",
                "home_team",
                "away_team",
                "home_score",
            ],
        ).to_parquet(tmp_path / "sched.parquet")
        return nflweek.week_now(tmp_path)[0]

    assert week([(13, 16), (14, 7)]) == 13
    assert week([(13, 16), (14, 8)]) == 14
    assert week([(17, 16), (18, 16)]) == 17


def known(test):
    return pytest.param(
        test,
        marks=pytest.mark.xfail(
            strict=True,
            raises=AssertionError,
            reason="incumbent exceeds calendar limit",
        ),
    )


@pytest.mark.parametrize(
    "test",
    [
        known("all steps"),
        known("NFL fit and exposure"),
        known("QB gate"),
        known("TE ramp"),
        known("rookie blend"),
        known("blend W01"),
        known("blend W04"),
        known("blend W08"),
        "blend W14",
        "later blend",
        "RB total W14+",
        "W17",
    ],
)
def test_calendar_dollar_limit(test):
    # Independent of the signed direction. Require every row to pass, including
    # the smallest quotes. The ordinary regression check below still runs.
    if test == "all steps" and os.environ.get("SWEEP"):
        from fit.inseason.guard_report import transitions

        failures = []
        for adjacent in (True, False):
            d = transitions(adjacent)
            excess = (d.price - d.old).abs() - d.old.map(moves.limit)
            failures.append(
                (int((excess > 1e-8).sum()), d.loc[excess.idxmax(), "name"])
            )
        assert not any(count for count, _ in failures), failures
        return
    d = pd.read_csv(RESULTS)
    rows = d[d.test.eq(test)]
    assert rows.excess.max() <= 0, rows.loc[rows.excess.idxmax()].to_dict()


def test_coverage_and_no_more_cliffs():
    d = pd.read_csv(RESULTS)
    budgets = {
        ("adjacent", "2015-25"): (1644, 1355),
        ("fixed", "2015-25"): (2574, 2145),
        ("adjacent", "2026"): (119, 87),
        ("fixed", "2026"): (221, 174),
    }
    for (mode, years), budget in budgets.items():
        for lg, cap in zip(moves.FORMATS, budget):
            g = d[(d["mode"] == mode) & (d.years == years) & (d.lg == lg)].set_index(
                "test"
            )
            assert g.index.is_unique and g["n"].min() > 0
            end = 14 if mode == "adjacent" and years == "2026" else 17
            weeks = g.loc[[f"W{i:02}" for i in range(1, end + 1)]]
            assert weeks.n.sum() == g.loc["all steps", "n"]
            assert weeks.blocked.sum() == g.loc["all steps", "blocked"] <= cap
            if years == "2026":
                assert g.loc["W14", "n"] == 709


@pytest.mark.skipif(
    not os.environ.get("SWEEP"), reason="External historical calendar panels"
)
def test_replay_all_quotes():
    from fit.inseason.guard_report import rights, table

    assert sorted(rights()) == [("1qb", 180), ("sf", 180)]
    pd.testing.assert_frame_equal(table(), pd.read_csv(RESULTS), atol=1e-5, rtol=0)


@pytest.mark.skipif(
    not os.environ.get("REDUX_CALENDAR"), reason="Refit both clocks for each NFL week"
)
def test_three_week_attribution():
    from fit.inseason.guard_report import transitions
    from fit.ktc.reprice import prices

    d = transitions(True)
    for week in (12, 13, 14):
        for w in (week - 1, week):
            # Frozen December 20 study used the pre-efficiency board and raw files.
            directory = Path(os.getenv("REDUX_CALENDAR_INPUTS", ROOT / "fit/ktc/current"))
            prices_at_clock = prices(directory, week, w, previous=True)
            for lg in moves.FORMATS:
                q = d[(d.t == 2026) & (d.w == week) & (d.lg == lg)].set_index(
                    "player_id"
                )
                expected = q["price" if week == w else "old"]
                actual = moves.vectors(prices_at_clock[lg], 2026)
                assert set(actual) == set(q.index)
                np.testing.assert_allclose(
                    [actual[i] for i in q.index], expected.values, atol=1e-7, rtol=0
                )


def test_pick_source_mismatch_must_not_look_like_a_release():
    old, new = record(13, 75), record(14, 75, "B")
    for r in [old, new]:
        r["pick_model_hash"] = "P"
        r["picks"] = {
            lg: {"pick-2029-1-0": dict(enumerate([0, 0, 1, 2, 3, 4, 5], 2027))}
            for lg in moves.FORMATS
        }
    b = bridge(old, new, 75, 75)
    for lg in moves.FORMATS:
        for step in b["quotes"][lg]:
            step["pick-2029-1-0"] = 320
    with pytest.raises(ValueError, match="pick method"):
        moves.check(old, new, b, [])
    new["pick_model_hash"] = "Q"
    picks = [r for r in moves.check(old, new, b, []) if r["id"].startswith("pick-")]
    assert len(picks) == 2 and all(
        r["release"] != 0 and r["calendar"] == 0 for r in picks
    )


@pytest.mark.skipif(
    not os.environ.get("SWEEP"), reason="External weekly reconstruction"
)
def test_calendar_gate_on_weekly_reconstruction():
    from fit.inseason.guard_report import transitions

    q = transitions(True)
    q = q[q.t == 2026]
    for week, expected in [(12, [6, 6]), (13, [1, 1]), (14, [6, 1])]:
        old, new = record(week - 1, 0), record(week, 0)
        b = bridge(old, new)
        for lg in moves.FORMATS:
            frame = q[q.lg.eq(lg)]
            for stamp in (old, new):
                slice_ = frame[frame.w.eq(stamp["week"])]
                stamp["players"][lg] = {
                    r.player_id: record(stamp["week"], r.price)["players"][lg]["player"]
                    for r in slice_.itertuples()
                }
            cur = frame[frame.w == week].set_index("player_id")
            b["quotes"][lg] = [cur.old.to_dict(), cur.price.to_dict()]
        results = moves.check(old, new, b, [])
        assert [
            sum("blocked" in r for r in results if r["lg"] == lg)
            for lg in moves.FORMATS
        ] == expected
        for r in results:
            if r["status"] == "matched":
                assert r["price"] - r["old"] == pytest.approx(
                    r["news"] + r["calendar"] + r["release"]
                )
