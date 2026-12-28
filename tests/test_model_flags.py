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
            retained=[12.0, 2.0, 7.0, 3.0],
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
                k=5000 - 20 * i if i < 26 else 1500 - 10 * i,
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
    assert all(x["type"] == OK for x in first["flags"])
    assert first == build(league, roster, meta, inputs, {}, first)
    assert dict(side="above", tag="WR", count=25) in first["patterns"]
    approved = dict(
        id="n0",
        league="sf",
        premium=first["flags"][0]["premium"],
        side="above",
        evidence="Full routes and a steady role.",
        **meta,
    )
    reviewed = build(league, roster, meta, inputs, {}, first, [approved])
    assert reviewed["flags"][0]["type"] == OK
    with pytest.raises(ValueError):
        build(league, roster, meta, inputs, {}, first, [dict(approved, premium=101)])
    # Simulate a later injury and recovery. A warning follows a missing player,
    # but evidence of recovery clears it even within a concentrated position.
    inputs[3].update([1, 2, 3, 4])
    reviewed = build(league, roster, meta, inputs, {}, reviewed)
    inputs[3].remove(2)
    league["players"].reverse()
    league["players"].pop()
    league["players"] = league["players"][-3:]
    second = build(league, roster, meta, inputs, {}, reviewed)
    assert {x["id"]: x["type"] for x in second["flags"]} == {
        "n1": INFO,
        "n2": OK,
        "n3": INFO,
    }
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
        roster = json.loads((desk.parent / "roster_titles.json").read_text())
        (league,) = [l for l in roster["leagues"] if l["key"] == lg]
        players = league["players"]
        screened = a["passed"] + [[r["asset"], r["id"]] for r in a["flags"]]
        assert sorted(i for i, _ in screened) == [
            i for i, p in enumerate(players) if p["p"] != "PICK"
        ]
        assert len(screened) == len({uid for _, uid in screened})
        names = {f["name"] for f in blocked}
        assert not names.intersection(n for n, _ in cards["qbs"])
        for group in read("needs")["needs"].values():
            assert not names.intersection(n for n, _ in group["depth"])
            for fit in group["incoming"] + group["outgoing"]:
                assert fit["name"] not in names
            for swap in group["targets"] + group["reverse"]:
                assert not names.intersection([swap["send"], swap["receive"]])
        allowed = {players[i]["n"] for i in cards["ir"]}
        for i in cards["ir"]:
            assert players[i]["s"] == "IR" and i not in cards["provisional"]
            assert players[i]["n"] not in cards["rbFlags"]
            if str(i) in cards["checks"]:
                flag, = (f for f in blocked if f["asset"] == i)
                assert flag["type"] == INFO and "IR only" in flag["tags"]
                assert "thin evidence" not in flag["tags"] and "change at QB" not in flag["tags"]
        for pair in read("trades")["comparisons"]:
            for name, status in zip([pair["send"], pair["receive"]], pair["status"], strict=True):
                assert name not in names or (status == "IR" and name in allowed)


def test_soft_notes_cannot_block_healthy_disagreements():
    from fit.ktc.disagreement import classify

    for pos in ["RB", "WR", "TE", "QB"]:
        active = dict(
            games=13, meaningful=4, shift=4, moved=True, touches=46, targets=42
        )
        inputs = ({"p": active}, pd.DataFrame(index=["p"]), {"p"}, set(), {})
        player = dict(p=pos, age=33, s="Questionable", weight=0.52)

        def decision():
            return classify(player, {"gsis": "p"}, inputs, None, 2026)

        kind, _, tags = decision()
        assert kind == OK and "workload shift" not in tags
        if pos != "QB":
            active["meaningful"] = 3
            assert decision()[0] == INFO
        else:
            active["handoff"] = True
            assert decision()[0] == INFO
        player["s"] = "IR"
        assert decision()[0] == INFO and "IR only" not in decision()[2]
        active.update(meaningful=4, handoff=False)
        assert "reserve" in decision()[1] and "IR only" in decision()[2]
        assert classify(player, {"gsis": "unknown"}, inputs, None, 2026)[1].startswith("NFL identity")
        if pos == "TE":
            assert classify(player, {"gsis": "p"}, inputs, None, 2026, 100)[0] == FLAW


def test_early_blocking_tight_end_is_held_back_only_when_we_price_him_higher(tmp_path):
    from fit.ktc.disagreement import classify, light_receivers

    pd.DataFrame(
        dict(
            player_id=["early", "productive", "late", "convert"],
            pick=[56, 56, 146, 95],
            college_share=[0.59, 2.3, 0.88, None],
            college_yards=[198, 900, 290, None],
        )
    ).to_csv(tmp_path / "prospect_recent.csv", index=False)
    light = light_receivers(tmp_path)
    assert light == {"early": 198}
    active = {"early": dict(games=14, meaningful=2, targets=12)}
    inputs = (active, pd.DataFrame(index=["early"]), set(), set(), {})
    player = dict(p="TE", age=25, s="", cls=2026)
    decide = lambda role: classify(player, {"gsis": "early"}, inputs, None, 2026, role)
    kind, reason, tags = decide(light["early"])
    assert kind == FLAW and "198 yards" in reason and "light college receiving" in tags
    assert decide(None)[0] == INFO  # without it he only lacks targets
    player["s"] = "Out"
    assert "Reported out" in decide(light["early"])[1]  # an injury comes first

    league = dict(key="sf", me=0, players=[])
    roster = dict(season=2026, rosters=[])
    for i, (k, t) in enumerate([(1500, 3.0), (9000, 0.2), *[(6000 - 200 * j, 5.0 - j / 8) for j in range(20)]]):
        league["players"].append(dict(n=str(i), p="TE" if i < 2 else "WR", o=1, k=k, t=[t] * 5, t5=5 * t, s="", cls=2026, age=24))
        roster["rosters"].append(dict(owner=1, pos=league["players"][-1]["p"], name=str(i), pid=i, gsis=f"g{i}"))
    ids = [f"g{i}" for i in range(22)]
    inputs = ({i: dict(games=14, meaningful=9, targets=60) for i in ids}, pd.DataFrame(index=ids), set(), set(), {})
    out = build(league, roster, dict(run="a", market="b", week=1), inputs, {}, {}, light={"g0": 198, "g1": 198})
    kinds = {x["name"]: (x["side"], x["type"]) for x in out["flags"]}
    assert kinds["0"] == ("below", FLAW)
    assert kinds.get("1", ("above", OK)) == ("above", OK)  # KTC is higher, so there is no buy to hold back


def test_survival_curve_preserves_busts_and_recent_transitions():
    from fit.young_qb.starter import retention

    g = np.array([10.0, 6.0, 6.0, 6.0, 6.0, 12.0])
    x = retention(
        g,
        10.0,
        np.array([0.9, 0.9, 0.9, 0.9, 0.1, 0.9]),
        np.array([15, 15, 4, 15, 15, 15]),
        np.array([4, 4, 3, 2, 4, 4]),
    )
    np.testing.assert_allclose(
        x, [10, 6 + 4 * 0.9**3, 6 + 4 * 0.9**3 / 3, 6, 6.004, 12]
    )


def test_te_units_and_calendar_exclude_future_games(tmp_path):
    from fit.ktc.te_evidence import evidence, fade

    pd.DataFrame(dict(gsis_id=["a", "b"], pfr_id=["A", "B"])).to_parquet(
        tmp_path / "players.parquet"
    )
    for y in [2025, 2026]:
        pd.DataFrame(
            dict(
                player_id=list("abba"),
                season_type=["REG", "REG", "REG", "POST"],
                week=[2, 3, 15, 4],
                targets=[9, 4, 17, 17],
                carries=[1, 0, 0, 3],
            )
        ).to_parquet(tmp_path / f"stats_player_week_{y}.parquet")
        pd.DataFrame(
            dict(
                pfr_player_id=["A", "A", "A"],
                game_type=["REG", "REG", "POST"],
                week=[2, 15, 4],
                offense_snaps=[70, 100, 500],
            )
        ).to_parquet(tmp_path / f"snap_counts_{y}.parquet")
    units = evidence(tmp_path, pd.Series(["a", "b"]), np.array([2026, 2026]), 2026, 14)
    np.testing.assert_allclose(units, [0.1, 0.05])
    old = np.array([0.35, 0.35])
    np.testing.assert_allclose(fade(old, [100, 100], np.zeros(2), 14), old)
    np.testing.assert_allclose(
        fade(old, [100, 100], units, 1, exp=1), fade(old, [100, 100], units, 14)
    )
    np.testing.assert_allclose(fade(old, [100, 100], units, 0), old)
    np.testing.assert_allclose(
        fade(old, [100, 100], units, 14), 0.5 * (old + 1 / (1 + 128 * units))
    )
    assert np.all(np.diff(fade(0.35, 100, np.arange(1000) / 700, 14)) <= 0)


def test_second_guard_review_and_joint_decision():
    root = HERE / "fit/young_qb"
    for src, group in [("directional", "A"), ("te_zero", "TE")]:
        d = pd.read_csv(
            root / ("te_zero.csv" if group == "TE" else src + "_guards.csv")
        )
        for lg in ["sf", "1qb"]:
            z = d[
                (d.lg == lg)
                & (d.prior == group)
                & (d.rule == ("capped" if group == "TE" else "rule"))
            ]
            main = z[z.h == "primary"].set_index("metric")
            assert main.loc["decision", "change"] >= 0
            assert main.loc["spearman", "class_hi"] >= 0
            assert main.loc[["rmse", "abs_bias", "slope_error"], "class_lo"].max() <= 0
            tier = z[z.h.str.startswith("tier") & (z.metric == "abs_bias")]
            assert len(tier) == 3 and tier.class_lo.max() <= 0
            trade = z[
                (z.metric == "decision") & z.h.isin(["vet", "other", "five", "newest"])
            ]
            assert len(trade) == 4 and trade.class_hi.min() >= 0
    joint = pd.read_csv(root / "joint.csv")
    assert len(joint) == 30 and joint.class_hi.min() >= 0
    assert (joint[joint.h == "primary"].change >= 0).all()


def test_without_out_report_reserves_keep_incumbent_games(tmp_path, monkeypatch):
    # No injury report. A healthy scratch and a practice player are not injured.
    statuses = ["RES", "PUP", "RSR", "RSN", "INA", "DEV", "SUS", "ACT"]
    pd.DataFrame(dict(week=14, gsis_id=statuses, status=statuses)).to_parquet(
        tmp_path / "roster_weekly_2025.parquet"
    )
    from fit.young_qb import starter

    monkeypatch.setattr(starter, "features", lambda *args, **kwargs: (None, None))
    mock = pd.DataFrame(
        dict(
            player_id=statuses,
            h=1,
            direct2=2.0,
            opener2=0.2,
            starts=2,
            recent_n=0,
            recent=0.0,
            startcount=2,
        )
    )
    monkeypatch.setattr(starter, "predict", lambda *args, **kwargs: mock)
    jobs = forecast(tmp_path, 2025, 14)
    rows = mock.assign(exp=1)
    p, g = apply(rows, np.full(len(rows), 0.8), np.full(len(rows), 0.4), jobs, [])
    np.testing.assert_allclose(p * (1 + 16 * g), [5.92] * 4 + [2.0] * 4)


def test_screen_beyond_watchlist_including_neutral_and_unquoted():
    players = [
        dict(n=str(i), p="WR", o=1, k=3000 - 10 * i, t=[2.0]) for i in range(30)
    ]
    # A pick we price far above KTC keeps every player on the expensive side.
    pick = dict(n="Pick", p="PICK", o=1, k=1, t=[2000.0])
    players[26]["s"] = "Out"
    players[27].update(k=0, s="IR")
    players[28].update(k=None, s="PUP")
    league = dict(key="sf", me=0, players=[*players, pick])
    roster = dict(
        season=2026,
        rosters=[
            dict(name=str(i), owner=1, pos="WR", pid=i, gsis=i) for i in range(30)
        ],
    )
    active = {i: dict(games=10, meaningful=5, targets=45) for i in range(30)}
    active[29]["meaningful"] = 1
    inputs = (active, pd.DataFrame(index=range(30)), set(), set(), {})
    meta = dict(market="2026-12-18", week=14)
    result = build(league, roster, meta, inputs, {}, {})
    assert {r["asset"] for r in result["flags"] if r["type"] != OK} == {26, 27, 28, 29}
    assert sum(bool(r["rank"]) for r in result["flags"]) == 25
    assert result["passed"] == [[25, "n25"]]
    assert result == build(league, roster, meta, inputs, {}, result)


@pytest.mark.parametrize("week, has_job", [(13, False), (14, False), (14, True)])
@pytest.mark.parametrize(
    "experience, starts, expected",
    [(0, 0, INFO), (2, 3, INFO), (2, 4, OK), (3, 0, OK)],
)
def test_young_qb_start_floor_is_independent_of_job_forecast(
    week, has_job, experience, starts, expected
):
    # A healthy QB can play in relief without earning a start. Some undrafted
    # players have roster experience but no draft class on the price board.
    player = dict(n="Backup", p="QB", o=1, k=2000, t=[2.0])
    pick = dict(n="Pick", p="PICK", o=1, k=2000, t=[1.0])
    member = dict(name="Backup", pos="QB", owner=1, pid=1, gsis="q")
    if experience == 0:
        player["cls"] = 2026
    else:
        member["yexp"] = experience
    active = {"q": dict(games=8, meaningful=starts)}
    inputs = (active, pd.DataFrame(index=["q"]), set(), set(), {})
    jobs = {}
    if has_job and experience <= 2:
        # Starts in prior seasons count toward the floor too.
        jobs["q"] = dict(starts=0, recent=0, opener=0.2, g1=3, g5=2)
    result = build(
        dict(key="sf", me=0, players=[player, pick]),
        dict(season=2026, rosters=[member]),
        dict(market="2026-12-18", week=week),
        inputs,
        jobs,
        {},
    )
    (row,) = result["flags"]
    assert row["type"] == expected
    assert ("thin evidence" in row["tags"]) == (expected == INFO)


def test_every_page_and_report_uses_one_ktc_price():
    import re

    from fit.ktc.market_price import POWER, premiums

    page = (Path(__file__).parents[1] / "fit/ktc/page/lineup.cjs").read_text()
    assert float(re.search(r"KTC_PRICE_POWER = ([\d.]+);", page)[1]) == POWER
    rows = [dict(t=[4.0], k=8000), dict(t=[1.0], k=4000), dict(t=None, k=100)]
    gaps = premiums(rows)
    assert set(gaps) == {0, 1}
    assert sum(gaps.values()) == pytest.approx(0, abs=0.02)
    assert (gaps[0] + 148) / (gaps[1] + 37) == pytest.approx(2**POWER, abs=0.01)
