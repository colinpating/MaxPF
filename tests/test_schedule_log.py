"""Guard the research archive and its compact, display-only Desk rows."""
import csv
import json

import pytest

from fit.ktc import schedule_log as log



def fixture(tmp_path, league="sf"):
    f = tmp_path / log.FILES[league]
    live = [float(v) for v in (100, 90, 80, 70, 60)]
    years = list(range(2027, 2032))
    with f.open("w") as dest:
        w = csv.writer(dest)
        w.writerow(["player_id", "method", "name", "pos", *[f"t{y}" for y in years]])
        for pid in ["1", "2"]:
            w.writerow([pid, "one", "Player", "QB", *[v/37 for v in live]])
    rows = {i: dict(live=live, schedule=[v+d for v in live], games=[13]*5,
                    schedule_games=[13.4]*5, par=[20]*5, schedule_par=[21]*5)
            for i, d in [("1", 2), ("2", -2)]}
    doc = dict(schema=1, league=league, season=2026, week=15, years=years, players=rows)
    path = tmp_path / f"schedule-{league}.json"
    path.write_text(json.dumps(doc))
    return doc, path


def test_anchor_pool_and_metadata(tmp_path):
    doc, path = fixture(tmp_path)
    pair = log.paired(tmp_path, tmp_path, "sf", 15)
    row = log.preview(pair["1"])
    assert row == [13, 13.4, round(sum(2/1.08**j for j in range(5)), 2)]
    with pytest.raises(ValueError, match="Wrong schedule"):
        log.paired(tmp_path, tmp_path, "sf", 14)
    for key, bad in [("live", 99), ("schedule", 101), ("games", -1), ("schedule_par", float("nan"))]:
        doc, path = fixture(tmp_path)
        doc["players"]["1"][key][0] = bad
        path.write_text(json.dumps(doc))
        with pytest.raises(ValueError):
            log.paired(tmp_path, tmp_path, "sf", 15)
    doc, path = fixture(tmp_path)
    del doc["players"]["1"]
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="Unmatched"):
        log.paired(tmp_path, tmp_path, "sf", 15)


def test_same_qb_cut_for_both_prices(tmp_path, monkeypatch):
    import pandas as pd
    from fit.ktc import next_starters
    fixture(tmp_path)
    jobs = pd.DataFrame([dict(player_id="1", name="Player", week1="no")])
    monkeypatch.setattr(next_starters, "read", lambda: jobs)
    path = tmp_path / log.FILES["sf"]
    df = pd.read_csv(path, dtype={"player_id":str})
    for k in next_starters.YEARS:
        df["before_"+k] = df[k]
    df[next_starters.YEARS] = next_starters.cut(df, "sf", jobs)
    df.to_csv(path, index=False)
    rows = log.paired(tmp_path, tmp_path, "sf", 15)
    assert rows["1"]["live"][:2] == [30, 34.2]
    assert rows["1"]["schedule"][:2] == [30.6, 34.96]
    assert rows["2"]["schedule"][0] == 98
    assert rows["1"]["games"][0] == 13


def test_grade_requires_settled_labels_and_counts_one_per_week():
    p = {"live":[30], "schedule":[10]}
    r = dict(season=2026, week=15, as_of="x", family=log.FAMILY,
             players={"sf":{str(i):p for i in range(100)}})
    held = {2027:{str(i):12 for i in range(100)}}
    assert "1 pending" in log.grade([r], "sf", held, 2026)
    assert "1 pending" in log.grade([r], "sf", {}, 2027)
    text = log.grade([r,dict(r,as_of="later")], "sf", held, 2027)
    assert text.count("2026 W15") == 1 and "18.00 vs 2.00" in text


def test_asof_match_and_no_retroactive_comparison(tmp_path):
    for key in log.FILES:
        fixture(tmp_path, key)
    (tmp_path / 'roster_titles.json').write_text('{"week":15}')
    pointer = tmp_path / 'calendar.json'
    original = dict(as_of="2026-12-27T17:00:00Z",model_hash="test")
    pointer.write_text(json.dumps(original))
    folder = tmp_path / "schedule"
    doc = log.capture(tmp_path, tmp_path, folder)
    assert log.capture(tmp_path, tmp_path, folder) == doc
    assert log.for_desk(tmp_path, 15, 2026) == doc["players"]
    with pytest.raises(ValueError):
        log.for_desk(tmp_path, 16, 2026)
    with (tmp_path / log.FILES['sf']).open('a') as f:
        f.write('\n')
    with pytest.raises(ValueError, match="does not match"):
        log.for_desk(tmp_path, 15, 2026)
    with pytest.raises(FileExistsError):
        log.capture(tmp_path, tmp_path, folder)
    pointer.write_text(json.dumps(dict(original,as_of="2026-12-28T17:00:00Z")))
    assert log.for_desk(tmp_path, 15, 2026) == {}


def test_published_schedule_matches_the_price_files():
    # Interim pricing-only releases may have no experiment yet. The weekly
    # build always pairs both formats, and old weeks stay in the archive.
    from pathlib import Path

    current = Path(__file__).resolve().parents[1] / "fit/ktc/current"
    path = current / "schedule"
    assert list(path.glob("*.json.gz"))
    week = json.loads((current / "roster_titles.json").read_text())["week"]
    stamp = json.loads((current / "calendar.json").read_text())["as_of"]
    from fit.ktc.one_method import NOW
    rows = log.for_desk(current, week, NOW)
    assert bool(rows) == (path / log.filename(stamp)).exists()
    for key, pool in rows.items():
        with (current / log.FILES[key]).open() as f:
            live = {r["player_id"]:r for r in csv.DictReader(f) if r["method"] == "one"}
        assert set(pool) == set(live)
        for pid, row in pool.items():
            for j in range(5):
                assert abs(row["live"][j] - 37 * float(live[pid][f"t{NOW+1+j}"])) < .000006
                assert row["schedule"][j] >= 0
