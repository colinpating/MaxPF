"""Offline checks for the end of a season and the separate opening-week switch."""

import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fit.ktc import nflweek, one_method as method, recal, refresh_summary
from fit.ktc.page.build import render
from fit.ktc.pick_values import pick_rows
from maxpf.schedule import forecast_week
from maxpf.tank import spot_values
from tools.publish import with_ktc


def schedule(year, through, opening=0):
    rows = []
    for y in (year, year + 1):
        for week in range(1, nflweek.counted_week(y) + 2):
            for i in range(16):
                if week == 4 + i // 4:  # each team gets one bye
                    continue
                done = week <= through if y == year else week == 1 and i < opening
                rows.append(
                    dict(
                        season=y,
                        game_type="REG",
                        week=week,
                        home_team=f"H{i}",
                        away_team=f"A{i}",
                        game_id=f"{y}-{week}-{i}",
                        home_score=0 if done else None,
                        away_score=7 if done else None,
                    )
                )
    return pd.DataFrame(rows)


@pytest.mark.parametrize("year,end", [(2020, 16), (2026, 17)])
def test_separate_completion_and_opening(year, end):
    s = schedule(year, end)
    cut = nflweek.from_schedule(s)
    assert cut.week == end and cut.through == year - 1 and not cut.complete
    s = schedule(year, end + 1, 7)
    s.loc[len(s)] = dict(s.iloc[0], season=year + 1, game_type="PRE", home_score=1)
    cut = nflweek.from_schedule(s)
    assert cut.complete and cut.through == year and cut.week == end
    assert cut.years == list(range(year + 1, year + 6))
    assert not nflweek.from_schedule(s.drop(index=17)).complete
    assert nflweek.from_schedule(s.dropna(subset=["home_score"])).season == year
    # Even one unplayed game delays admitting labels.
    last = s.index[(s.season == year) & (s.week == end + 1)][-1]
    s.loc[last, "away_score"] = np.nan
    assert not nflweek.from_schedule(s).complete
    assert not nflweek.from_schedule(s.drop(index=last)).complete
    s = schedule(year, end + 1, 8)
    cut = nflweek.from_schedule(s)
    assert forecast_week(s) == (year + 1, 1)
    assert cut.season == year + 1 and not cut.complete and cut.through == year
    assert cut.years == list(range(year + 2, year + 7))


def test_lagging_player_feed(tmp_path):
    s = schedule(2026, 18)
    cut = nflweek.from_schedule(s)
    s.to_parquet(tmp_path / "sched.parquet")
    d = s[(s.season == 2026) & (s.week <= 17)]
    lines = pd.concat([d.assign(team=d[k], season_type="REG") for k in ("home_team", "away_team")])
    path = tmp_path / "stats_player_week_2026.parquet"
    lines.to_parquet(path)
    nflweek.check_stats(cut, tmp_path)
    lines.iloc[:-1].to_parquet(path)
    with pytest.raises(ValueError, match="Incomplete player stats"):
        nflweek.check_stats(cut, tmp_path)


def test_calendar_premium_and_discount():
    assert method.scoring("sf", 2026) == ["100"] * 5
    assert method.scoring("sf", 2027) == ["100"] * 5
    assert method.scoring("1qb", 2027) == ["50"] * 5
    old = pd.DataFrame({f"t{y}": [1.0] for y in range(2028, 2033)})
    d = recal.discount(old)
    assert d.t2028.item() == 1.0
    assert np.isclose(d.t2032.item(), 1 / 1.08**4)
    assert np.isclose(d.title5.item(), sum(1 / 1.08**j for j in range(5)))


def test_rolled_picks_and_tank(tmp_path):
    spots = np.tile(np.arange(1, 6, dtype=float), (12, 1))
    odds = np.eye(12)
    owners = [dict(season=y, round=1, owner=0, **{"from": 2}) for y in (2028, 2029)]
    league = dict(season=2027, now=dict(probs=odds), next=dict(probs=odds), pick_owners=owners)
    a, b = pick_rows(league, spots, spots * 2)
    assert a["t"] == [1, 2, 3, 4, 5] and b["t"] == [0, 2, 4, 6, 8]
    assert a["owner"] == 0 and b["frm"] == 2 and b["exp"] == 3
    f = tmp_path / "values.json"
    f.write_text(
        json.dumps(
            dict(
                sf=dict(spots_2028=spots.tolist(), spots_2028_now=spots.tolist(), spots_2029=(spots * 2).tolist())
            )
        )
    )
    fmt = {"superflex": True}
    for r in (a, b):
        v = spot_values(f, fmt, r["season"], first=2028)
        np.testing.assert_allclose(v, np.dot(r["t"], recal.weights(range(2028, 2033))))
    assert spot_values(f, fmt, 2029, first=2029) is None


def test_tank_window_rejects_stale_first_draft(tmp_path):
    f = tmp_path / "roster.json"
    g = dict(
        name="league",
        me=0,
        years=[2028, 2029, 2030, 2031, 2032],
        players=[dict(n="A", p="TE", o=0, t=[1, 2, 3, 4, 5], t5=15)],
    )
    f.write_text(json.dumps(dict(built="2027-09-15", leagues=[g])))

    def join(season, first):
        tank = dict(season=season, rows=[dict(player="A", pos="TE")], ladder=[dict(add="A")])
        return with_ktc(tank, "league", 0, f, first=first)

    assert join(2029, 2028)["ladder"][0]["later_sold"] == 14
    assert join(2028, 2028)["rows"][0]["later"] == 15
    assert "ktc_asof" not in join(2029, 2029)


def test_rollover_summary_does_not_compare_nonmatching_windows(tmp_path, monkeypatch, capsys):
    old = dict(key="sf", name="A", years=list(range(2027, 2032)))
    p = tmp_path / "old.json"
    q = tmp_path / "new.json"
    d = dict(week=1, built="2027-09-15", ktc_asof="2027-09-14", asof="2027-09-14", leagues=[old])
    p.write_text(json.dumps(d))
    old["years"] = list(range(2028, 2033))
    q.write_text(json.dumps(dict(d, season=2027, complete=False, trained_through=2026)))
    monkeypatch.setattr(sys, "argv", ["summary", str(p), str(q)])
    monkeypatch.setattr(refresh_summary, "check", lambda d: [])
    refresh_summary.main()
    output = capsys.readouterr().out
    assert "Skipping comparisons" in output and "2028-2032" in output and "moves" not in output


def test_page_uses_window_and_retains_historical_dates():
    d = dict(
        season=2027,
        trained_through=2026,
        week=1,
        complete=False,
        built="2027-09-15",
        asof="2027-09-14",
        ktc_asof="2027-09-13",
        historical_first=True,
        leagues=[dict(years=list(range(2028, 2033)))],
    )
    page = render(d)
    for text in (
        "2028–32",
        "2028 or 2029",
        "first four NFL seasons",
        "December 17, 2026",
        "2027 Week 1",
        "1.00 point per tight end catch in every projected season",
        "Sep 14, 2027",
        "Both drafts use historical",
    ):
        assert text in page
    for text in ("2027–31", "2025–26", "2027 or 2028", "@@"):
        assert text not in page
    d["leagues"].append(dict(years=list(range(2027, 2032))))
    with pytest.raises(ValueError, match="windows"):
        render(d)


def test_snapshot_must_match_the_nfl_and_have_both_drafts():
    cut = nflweek.Cut(2026, 17, 16, True)
    league = dict(
        season=2026,
        last_scored=17,
        updated="2027-01-12",
        pick_owners=[{"season": 2027}, {"season": 2028}],
        next=dict(rows=[1], probs=[1]),
    )
    snap = dict(generated="2027-01-12", leagues=[league, dict(league)])
    nflweek.check_snapshot(snap, cut)
    for change in [
        dict(season=2027),
        dict(last_scored=16),
        dict(updated="2026-12-16"),
        dict(next=dict(error="failed")),
        dict(pick_owners=[{"season": 2027}]),
    ]:
        with pytest.raises(ValueError):
            nflweek.check_snapshot(dict(snap, leagues=[league, dict(league, **change)]), cut)


def test_era_finale_and_postseason_are_excluded(monkeypatch):
    def lines(path, columns):
        y = int(path.split("_")[-1].split(".")[0])
        return pd.DataFrame(
            dict(
                season=y,
                week=[16, 17, 18, 1],
                player_id="A",
                position="RB",
                season_type=["REG", "REG", "REG", "POST"],
                fantasy_points_ppr=10,
                receptions=0,
                rushing_yards=100,
            )
        )

    monkeypatch.setattr(pd, "read_parquet", lines)
    a = method.weekly(2026)
    assert a.groupby("season").week.max().to_dict() == {y: 16 if y <= 2020 else 17 for y in range(2008, 2027)}


def test_only_completed_outcomes_are_admitted(tmp_path, monkeypatch):
    info = pd.DataFrame([dict(gsis_id="A", draft_year=2010, draft_pick=30, birth_date="1989-07-01")])
    info.to_parquet(tmp_path / "players.parquet")
    monkeypatch.setattr(method, "RAW", str(tmp_path))
    d = pd.DataFrame(
        [
            dict(player_id="A", position="RB", week=w, season=y, rec=1.0, **{r: float(w) for r in method.LV})
            for y in range(2010, 2027)
            for w in range(1, nflweek.counted_week(y) + 1)
        ]
    )
    monkeypatch.setattr(method, "weekly", lambda base: d)
    cur = pd.DataFrame([dict(player_id="A", pos="RB", exp=16, pick=30)])
    for week, complete in [(14, False), (17, False), (17, True)]:
        b, _ = method.panel(week, cur, base=2026, complete=complete)
        train = b[b.t != 2026]
        assert (train.t + train.h).max() == 2025 + complete
        forecast = b[b.t == 2026]
        assert len(forecast) == 5 and forecast.games.isna().all()
        assert set(forecast.g) == {week}
        if complete:
            assert (train.t + train.h == 2026).sum() == 5
            assert set(train[train.t + train.h == 2026].total125) == {sum(range(1, 18))}
    with pytest.raises(ValueError, match="final counted"):
        method.panel(14, cur, base=2026, complete=True)


def test_payout_conversion_requires_actual_replay_years(tmp_path, monkeypatch):
    pd.DataFrame([dict(pid="X", season=2025, cash=370.)]).to_csv(
        tmp_path / "replay_payout_sf.csv", index=False
    )
    monkeypatch.setattr(method, "K", str(tmp_path))
    whole = pd.DataFrame(
        {
            "player_id": ["X", "X"],
            "season": [2025, 2026],
            "pos": "TE",
            "g": 1,
            "125": [20.0, 90.0],
            "100": [17.0, 80.0],
        }
    ).set_index(["player_id", "season"])
    expected = 10 / (17 - method.LV["100"]["TE"])
    assert method.rate(whole, "sf", base=2027) == pytest.approx(expected)


@pytest.mark.parametrize("year,week", [(2020, 16), (2026, 17), (2027, 17)])
def test_completed_tank_join_obeys_the_window(tmp_path, year, week):
    from tools.refresh_tank_values import refresh

    first = year + 1
    date = f"{first}-01-12"
    odds = [dict(i=0, title=0.12)]
    data = dict(name="A", teams=["me"], me=0)
    roster = [dict(n="X", p="RB", o=0, t=[5, 4, 3, 2, 1], t5=15)]
    source = dict(
        data, players=roster, years=list(range(first, first + 5)), maxpf_next=dict(season=first, rows=odds)
    )
    path = tmp_path / "values.json"
    path.write_text(
        json.dumps(dict(built=date, asof=date, season=year, complete=True, week=week, leagues=[source]))
    )
    tank = dict(season=first + 1, rows=[dict(player="X", pos="RB", later=999)], ladder=[dict(add="X")])
    league = dict(data, season=year, last_scored=week + 1, updated=date, now={}, next=dict(rows=odds, tank=tank))
    snapshot = dict(generated=date, leagues=[league])
    refresh(snapshot, path)
    assert tank["rows"][0]["later"] == 10
    assert tank["ladder"][0]["later_sold"] == 10
    tank["season"] += 1
    with pytest.raises(ValueError, match="Tank draft"):
        refresh(snapshot, path)
    league["season"] += 1
    with pytest.raises(ValueError, match="different seasons"):
        refresh(snapshot, path)


def test_opener_keeps_annual_forecasts_for_the_new_recent_classes(tmp_path, monkeypatch):
    """Exercise the annual handoff after the 2027 Week 1 switch with synthetic draft slots."""
    import subprocess
    from fit.ktc.prospect_years import fields, future

    monkeypatch.setenv("RAW", str(tmp_path))
    schedule(2026, 18, opening=8).to_parquet(tmp_path / "sched.parquet")
    src = tmp_path / "outputs"
    src.mkdir()
    prices = np.arange(1, 6)
    total = float(prices @ (1.08 ** -np.arange(5))) / 100
    for slot, pos in enumerate(("qb", "rb", "wr", "te"), 1):
        rows = []
        for year in range(2024, 2029):
            r = dict(player=f"Test {year}", draft_class=year, pick=slot, title_superflex=total,
                     title_tep_superflex=total, title_1qb=total)
            for fmt in ("sf", "1qb"):
                r.update(zip(fields(fmt), prices.tolist()))
            rows.append(r)
        (src / f"{pos}_players.json").write_text(json.dumps(dict(rows=rows,price_basis="career-adjacent-2025",meta=[{"label":"Payout value"}])))
    pd.DataFrame([dict(draft_year=y, draft_pick=i, gsis_id=f"test-{y}-{i}")
                  for y in range(2024, 2028) for i in range(1, 5)]).to_parquet(tmp_path / "players.parquet")
    out = tmp_path / "recent.csv"
    script = Path(nflweek.__file__).with_name("prospect_recent.py")
    subprocess.run([sys.executable, str(script), str(tmp_path), str(out)], check=True)
    data = pd.read_csv(out)
    assert data.draft_class.value_counts().to_dict() == {year: 4 for year in range(2024, 2028)}
    for fmt in ("sf", "1qb"):
        for _, r in data.iterrows():
            assert future(r, fmt, 2028, [0] * 7) == 2029 - r.draft_class


def test_pinned_desk_leagues_switch_on_nfl_time():
    from tools.desk import check_season

    old = dict(leagues=[dict(season=2026), dict(season=2026)])
    new = dict(leagues=[dict(season=2027), dict(season=2027)])
    for finals, valid, stale in [(7, old, new), (8, new, old)]:
        base, _ = forecast_week(schedule(2026, 18, opening=finals))
        check_season(valid, base)
        with pytest.raises(ValueError, match="Review rollover"):
            check_season(stale, base)


def test_stale_spots_defer_the_opener_simulation(tmp_path):
    from types import SimpleNamespace
    from maxpf.tank import sell_list

    path = tmp_path / "pick_values.json"
    path.write_text(json.dumps({"sf": {"spots_2027": [[1]*5], "spots_2028": [[1]*5]}}))
    league = SimpleNamespace(season=2027, format={"superflex": True})
    for draft in (2028, 2029):
        assert sell_list(league, [], 0, lambda _: pytest.fail("used stale prices"), draft, path) == {}


def test_wednesday_copy_rejects_an_old_price_window(tmp_path, monkeypatch):
    from tools import copy_redux

    # In-memory report with matching dates and a stale year. No private inputs.
    ids = list(copy_redux.LEAGUES)
    source = tmp_path / "fit/ktc/current"
    latest = tmp_path / "maxpf/data/latest.json"
    (source / "desk").mkdir(parents=True)
    latest.parent.mkdir(parents=True)
    latest.write_text(json.dumps({"leagues": [{"id": i} for i in ids], "generated": "date"}))
    page = dict(leagues=[dict(key=k, years=list(range(2028, 2033))) for k in copy_redux.LEAGUES.values()],
                week=1, built="date", ktc_asof="date", asof="date")
    (source / "roster_titles.json").write_text(json.dumps(page))
    (source / "index.html").write_text('<script id="data">' + json.dumps(page) + '</script>')
    for key in copy_redux.LEAGUES.values():
        (source / "desk" / f"needs-{key}.json").write_text(json.dumps(
            dict(years=list(range(2027, 2032)), week=1, run="date", league=key,
                 market="date", built="date", rosters="date")
        ))
    monkeypatch.setattr(copy_redux, "ROOT", tmp_path)
    monkeypatch.setattr(copy_redux, "refresh", lambda snapshot: snapshot)
    with pytest.raises(ValueError, match="Refresh Redux"):
        copy_redux.copy(tmp_path)
    assert not (tmp_path / "ktc-redux").exists()


@pytest.mark.parametrize("opening,base", [(7, 2026), (8, 2027)])
def test_scheduled_download_refreshes_both_years(monkeypatch, tmp_path, opening, base):
    from fit import download

    recent = []
    def local_get(url, name, fresh):
        if name.endswith("sched.parquet"):
            schedule(2026, 18, opening=opening).to_parquet(name)
        if fresh and "stats_player_week_" in name:
            recent.append(int(Path(name).stem.split("_")[-1]))

    monkeypatch.setattr(download, "get", local_get)
    monkeypatch.setattr(sys, "argv", ["download", str(tmp_path), "2024", "--scheduled", "--fresh"])
    download.main()
    assert recent == [base - 1, base]


def test_desk_labels_missing_board_only_when_omitted(tmp_path):
    from tools import desk

    teams = ["cpdodger"] + [f"Test {i}" for i in range(1, 12)]
    league = dict(season=2027, last_scored=1, sims=100, me=0, teams=teams,
                  reg_end=14, fifth_winner_first=True, pick_owners=[],
                  now={"mine": {"picks": []}}, updated="date")
    leagues = [dict(league, id=lid, slots=["superflex"] if key == "sf" else [],
                    next={"board": None if key == "sf" else "2028 consensus"})
               for lid, key in desk.LEAGUES.items()]
    desk.export(dict(generated="date", leagues=leagues), tmp_path)
    assert json.loads((tmp_path / "desk-sf.json").read_text())["noRookieBoard"]
    assert "noRookieBoard" not in json.loads((tmp_path / "desk-1qb.json").read_text())
