import json
import pytest

from tools import desk


def test_no_discovery():
    desk.validate_config(dict(username='cpdodger', leagues=list(desk.LEAGUES)))
    for ids in ([], ['other', *desk.LEAGUES], [next(iter(desk.LEAGUES))] * 2):
        with pytest.raises(ValueError):
            desk.validate_config(dict(username='cpdodger', leagues=ids))


def test_quarantine_and_failure(tmp_path):
    reports = [dict(id=i, error='sensitive detail', updated='last good') for i in desk.LEAGUES]
    data = dict(generated='today', username='cpdodger', leagues=reports)
    with pytest.raises(ValueError):
        desk.public_run(data, {'other': []}, tmp_path)
    reports[0]['teams'] = ['1' * 19]
    with pytest.raises(ValueError):
        desk.public_run(data, {}, tmp_path)
    assert not list(tmp_path.iterdir())
    del reports[0]['teams']
    desk.public_run(data, {}, tmp_path)
    assert 'sensitive' not in (tmp_path / 'latest.json').read_text()
    for key in desk.LEAGUES.values():
        result = json.loads((tmp_path / f'desk-{key}.json').read_text())
        assert result['failed'] and result['run'] == 'last good'
        assert 'picks' not in result


def test_reject_private_labels_even_when_retrying_previous_data(tmp_path):
    a, b = desk.LEAGUES
    history = {a: [{"at": "past", "now": {"Previous label": []}}]}
    data = dict(generated="today", username="cpdodger", leagues=[
        dict(id=a, error="failed"), dict(id=b, error="failed")])
    (tmp_path / "history.json").write_text(json.dumps(history))
    with pytest.raises(ValueError, match="Unknown manager"):
        desk.public_run(data, history, tmp_path)
    history[a][0]["now"] = {}
    desk.public_run(data, history, tmp_path)
    data["leagues"][0]["teams"] = ["Current label"]
    with pytest.raises(ValueError, match="public team"):
        desk.public_run(data, history, tmp_path)


def test_only_approved_leagues_show_sleeper_names():
    from maxpf.desk_names import labels, rename_history
    rosters = [{"owner_id": str(i), "roster_id": i+1} for i in range(12)]
    users = [{"user_id": str(i), "display_name": f"Manager{i}"} for i in range(12)]
    users[1]["display_name"] = "cpdodger"
    users[2]["metadata"] = {"team_name": " Bell cows "}
    lid = next(iter(desk.LEAGUES))
    with pytest.raises(ValueError):
        labels("unapproved", rosters, users, "1")
    names = labels(lid, rosters, users[::-1], "1")
    assert names[:3] == ["Manager0", "cpdodger", "Bell cows (Manager2)"]
    history = [{"now": {names[2]: [1]}, "next": {names[0]: [2]}}]
    users[2]["metadata"]["team_name"] = "New name"
    rename_history(history, names, labels(lid, rosters, users, "1"))
    assert history == [{"now": {"New name (Manager2)": [1]}, "next": {"Manager0": [2]}}]
    users[2]["metadata"]["team_name"] = "</script>"
    with pytest.raises(ValueError):
        labels(lid, rosters, users, "1")


def test_roster_matches_use_full_market_and_not_own_players(tmp_path, monkeypatch):
    from tools import desk_values
    monkeypatch.setattr(desk_values, "HISTORY", tmp_path / "history")
    (tmp_path / "current").mkdir()
    # The full board includes unrostered WRs.
    quotes = [("WR", 110-i) for i in range(20)] + [("QB", 105), ("TE", 100)]
    quotes += [("RB", 70)] * 160
    (tmp_path / "current/ktc.csv").write_text("pos,sf,oneqb,scraped\n" +
        "".join(f"{pos},{k},{k},2026-12-18T12:00Z\n" for pos, k in quotes))
    lg = dict(key="sf", me=0, players=[
        dict(p="WR", o=0, k=99, t=[10]),  # WR12
        dict(p="WR", o=0, k=98, t=[2]),   # WR13
        dict(p="QB", o=0, k=105, t=[5], age=29.9),
        dict(p="TE", o=1, k=100, t=[3]),
        dict(p="WR", o=1, k=96, t=[9]),   # Same group, excluded
        dict(p="QB", o=0, k=105, t=[8], age=30),
    ])
    result = desk_values.roster_comparisons(lg, "2026-12-18")
    assert result["depth"] == [dict(asset=1, rank=13, eligible=True,
                                     comparison=dict(peers=[3], gap=-37))]
    assert result["D"][0]["asset"] == 5
    with pytest.raises(ValueError):
        desk_values.roster_comparisons(lg, "2026-12-19")


def test_history_keeps_pick_chart_and_distinguishes_missing_title():
    from tools.publish import snapshot
    row = dict(team="cpdodger", exp_pick=6, top3=0, p1=0, proj=1921.5, playoffs=0)
    d = dict(season=2026, last_scored=14, now=dict(rows=[row]), next=dict(error="failed"))
    result = snapshot("today", d)
    assert result["now"]["cpdodger"] == [6, 0, 0, 1921.5, 0, None]
    assert result["season"] == 2026 and "next" not in result
    d["next"] = dict(rows=[dict(row, playoffs=.01, title=0)])
    assert snapshot("today", d)["next"]["cpdodger"][4:] == [.01, 0]


def test_after_kickoff_only_the_old_team_gets_the_final_score():
    from maxpf.league import live_lineups
    from maxpf.sim import Player

    db = {"moved": dict(team="AAA", position="WR"), "later": dict(team="BBB", position="WR")}
    players = [Player(pid, pid, "WR", row["team"], 1, 10., 0., 1) for pid, row in db.items()]
    games = [dict(roster_id=1, players=["moved"], starters=["moved"], players_points={"moved": 13.5}),
             dict(roster_id=2, players=["later"], starters=["later"])]
    scores, waiting = live_lineups(players, games, {"AAA": 1, "BBB": 2}, {"AAA"}, 13,
                                   {1: 0, 2: 1}, db, {"WR": 10})[13]
    assert scores.tolist() == [13.5, 0]
    assert [a.tolist() for a in waiting] == [[], [1]]
    assert {p.owner: p.fixed for p in players if p.pid == "moved"} == {0: {13: 13.5}, 1: {13: 0.0}}
