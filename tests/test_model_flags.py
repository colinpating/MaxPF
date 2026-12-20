"""Contract tests for the weekly screen and provisional young-QB pricing."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fit.ktc.disagreement import FLAW, INFO, OK, build
from fit.young_qb.medical import unavailable
from fit.young_qb.starter import apply, forecast

HERE = Path(__file__).resolve().parents[1]


def test_job_rule_limited_to_young_qbs_and_available_information():
    assert forecast(None, 2026, 8) is None
    ids = list("abcde")
    test = pd.DataFrame(
        dict(player_id=ids, h=1, exp=[0, 1, 2, 3, 0]), index=range(10, 15)
    )
    roles = pd.DataFrame(
        dict(
            player_id=ids[:4],
            h=1,
            medical=[False, True, False, False],
            direct2=[12.0, 2.0, 7.0, 3.0],
            opener2=0.7,
            recent=1.0,
            startcount=12,
        )
    ).set_index(["player_id", "h"])
    notes = []
    first = np.full(5, 0.8)
    count = np.full(5, 0.4)
    play, games = apply(test, first, count, roles, notes)
    np.testing.assert_allclose(play * (1 + 16 * games), [12, 5.92, 7, 5.92, 5.92])
    assert notes[0].provisional.tolist() == [True, False, True, False]
    assert notes[0].index.tolist() == [10, 11, 12, 14]
    np.testing.assert_array_equal(first, np.full(5, 0.8))


def test_medical_cut_uses_latest_team_game_even_after_bye(tmp_path):
    pd.DataFrame(dict(week=[13, 14, 15], gsis_id=list("abc"), status="RES")).to_parquet(
        tmp_path / "roster_weekly_2025.parquet"
    )
    pd.DataFrame(
        dict(
            week=[13, 14, 15],
            season=2025,
            home_score=[24, 20, None],
            game_type="REG",
            home_team=["A", "B", "A"],
            away_team="C",
        )
    ).to_parquet(tmp_path / "sched.parquet")
    pd.DataFrame(
        dict(
            week=[13, 13, 14, 15],
            team=["A", "B", "C", "A"],
            gsis_id=list("defg"),
            report_status=["Out", "Out", "Questionable", "Out"],
            report_primary_injury="Foot",
        )
    ).to_parquet(tmp_path / "injuries_2025.parquet")
    assert unavailable(tmp_path, 2025, 14) == ({"b"}, {"d": "Foot"})


def test_review_follows_player_identity_across_reorders():
    league = dict(
        key="sf",
        me=0,
        players=[
            dict(
                n=str(i),
                p="WR" if i < 26 else "RB",
                o=int(i >= 26),
                gap=100 - i if i < 26 else -i,
                k=2000,
                t=[2.0],
                age=25,
            )
            for i in range(52)
        ],
    )
    roster = dict(
        season=2026,
        rosters=[
            dict(name=p["n"], pos=p["p"], owner=p["o"], pid=i, gsis=i)
            for i, p in enumerate(league["players"])
        ],
    )
    inputs = (
        {i: dict(games=10, targets=45, touches=80) for i in range(52)},
        pd.DataFrame(index=range(52)),
        set(),
        set(),
        {},
    )
    meta = dict(market="2026-12-18", week=14)
    first = build(league, roster, meta, inputs, {}, {})
    assert len([x for x in first["flags"] if x["rank"]]) == 50
    assert all(x["type"] == FLAW for x in first["flags"])
    assert first == build(league, roster, meta, inputs, {}, first)
    assert dict(side="above", tag="WR", count=25) in first["patterns"]
    approved = dict(
        id="n0",
        league="sf",
        gap=100,
        side="above",
        evidence="Full routes and a steady role.",
        **meta,
    )
    reviewed = build(league, roster, meta, inputs, {}, first, [approved])
    assert reviewed["flags"][0]["type"] == OK
    with pytest.raises(ValueError):
        build(league, roster, meta, inputs, {}, first, [dict(approved, gap=101)])
    league["players"].reverse()
    league["players"].pop()
    league["players"] = league["players"][-3:]
    second = build(league, roster, meta, inputs, {}, reviewed)
    assert all(x["type"] == INFO for x in second["flags"])
    assert second["flags"][0]["asset"] == 2
    assert "n4" in second["pending"]
    assert "n0" not in second["pending"]


def test_replayed_guard_table():
    f = pd.read_csv(HERE / "fit/young_qb/guard_review.csv")
    assert set(f.rule) == {"B", "protected"}
    for _, g in f.groupby(["lg", "rule"]):
        assert len(g) == 16 and len(g.drop_duplicates(["sample", "metric"])) == 16
        assert (
            g[["player_lo", "player_hi", "class_lo", "class_hi"]].notna().all(axis=None)
        )
        d = g.query("metric=='decision'").set_index("sample")
        assert set(d.index) == {"lifetime", "newest", "redraw", "vet", "short", "five"}
        assert d.loc["lifetime", "change"] >= 0 and (d.class_hi >= 0).all()
        assert g.query("metric=='spearman'").class_hi.item() >= 0
        assert (
            g.query("metric in ['abs_bias','rmse','slope_error']").class_lo <= 0
        ).all()
    assert (f.query("sample=='newest'").groupby("rule").change.max() >= 0).all()


def test_published_watchlist_and_swaps_are_screened():
    desk = HERE / "fit/ktc/current/desk"
    for lg in ["sf", "1qb"]:

        def read(k, lg=lg):
            return json.loads((desk / f"{k}-{lg}.json").read_text())

        a = read("flags")
        cards = read("insights")
        blocked = [f for f in a["flags"] if f["type"] != OK]
        assert cards["checks"] == {str(f["asset"]): f["reason"] for f in blocked}
        assert not set(map(int, cards["checks"])).intersection(cards["cleared"])
        for job in a["jobs"].values():
            assert not (job["medical"] and job["provisional"])
        names = {f["name"] for f in blocked}
        for pair in read("trades")["comparisons"]:
            assert not names.intersection([pair["send"], pair["receive"]])
