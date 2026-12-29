"""The two signs that a player's own team has moved on from him."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "fit/ktc"), str(ROOT)]
ts = pytest.importorskip("team_signs")
WEEKS = range(18)


def league():
    """Old Al has been in Ohio since 2021. The team drafted Bo early in 2024 and Cy late in 2025, and picked up Di, whom Texas drafted."""
    p = pd.DataFrame([("al", "RB", 2021, 2021, 40), ("bo", "RB", 2024, 2024, 50), ("cy", "RB", 2025, 2025, 120), ("di", "RB", 2025, 2025, 10),
                      ("ed", "WR", 2025, 2025, 5)], columns=["id", "position", "rookie_season", "draft_year", "draft_pick"]).set_index("id")
    first = dict(al="OHI", bo="OHI", cy="OHI", di="TEX", ed="OHI")
    return p, first


def rival(p, now, first, season=2026, who="al", pos="RB", deals={}):
    return ts.rivals([who], [pos], [p.rookie_season[who]], now, first, p, season, (season, 0), deals).iloc[0]


def test_a_rival_is_an_early_pick_his_own_team_made_after_he_arrived():
    p, first = league()
    now = dict(first, di="OHI")
    r = rival(p, now, first)
    assert (r.rival, r.drafted) == ("bo", 2024)                              # not the late pick, the castoff or the receiver
    assert rival(p, now, first, who="bo").rival is None                      # and never someone who came before him
    assert rival(p, dict(now, bo="TEX"), first).rival is None                # gone when the team lets him go
    assert rival(p, now, first, season=2023).rival is None                   # and not before the draft
    assert rival(p, dict(now, al="TEX"), first).rival is None
    newer = pd.concat([p, pd.DataFrame(dict(position="RB", rookie_season=2027, draft_year=2027, draft_pick=20), index=["flo"])])
    assert rival(newer, dict(now, flo="OHI"), dict(first, flo="OHI"), season=2027).rival == "flo"


def test_the_pick_that_costs_him_most_counts_and_only_at_back_and_quarterback():
    p, first = league()
    p.loc["cy", "draft_pick"] = 90                                          # newer than Bo, and worth less than what's left of him
    r = rival(p, first, first)
    assert r.rival == "bo" and r.left == pytest.approx((96 - 50) / 64)
    p.loc["cy", "draft_pick"] = 20
    assert rival(p, first, first).rival == "cy"
    for pos in ("WR", "TE"):
        assert rival(p.assign(position=pos), first, first, pos=pos).rival is None


def test_an_extension_cancels_only_the_picks_before_it():
    p, first = league()
    p.loc["cy", "draft_pick"] = 20
    signed = lambda team, year: rival(p, first, first, deals=dict(al=[(team, year)]))
    r = signed("OHI", 2024)
    assert r.rival == "cy" and r.extended                                    # Bo's pick is cancelled, Cy came later
    r = signed("OHI", 2025)
    assert r.rival is None and r.left == 0 and r.extended
    for team, year in (("TEX", 2025), ("OHI", 2023), ("OHI", 2027)):
        assert rival(p, first, first, deals=dict(al=[(team, year)])).rival == "cy" and not signed(team, year).extended


def deals(tmp_path, **by):
    """A contracts file: for each player, (team, type, year, total) in order."""
    rows = [(i, [dict(team=team, contract_type=kind, year_signed=year, total=total) for team, kind, year, total in x]) for i, x in by.items()]
    pd.DataFrame(rows, columns=["gsis_id", "contract_history"]).to_parquet(tmp_path / "contracts.parquet")


def test_reading_extensions(tmp_path):
    deals(tmp_path, al=[("Steelers", "Drafted", 2021.0, 9.0), ("Steelers", "Extension", 2025.0, 80.0), ("Cowboys", "Extension", 2025.0, 80.0)],
          bo=[("Cowboys", "Extension", 2027.0, 40.0)], cy=[("Cowboys", "UFA", 2026.0, 40.0), ("Cowboys", "Other", 2027.0, 50.0)], old=[("Redskins", "Extension", 2012.0, 9.0)])
    d = ts.extensions(tmp_path)
    assert d == dict(al=[("PIT", 2025)], bo=[("DAL", 2027)], old=[("WAS", 2012)])          # a trade doesn't make it Dallas's extension


def test_reading_the_files_in_season_and_after_the_draft(tmp_path):
    who = lambda t, w, **teams: [dict(season=t, week=w, game_type="REG", gsis_id=i, team=team, status="ACT") for i, team in teams.items()]
    for t in range(2008, 2027):
        rows = who(t, 1, vet="OAK") + (who(t, 1, al="PIT") if t == 2025 else who(t, 1, al="PIT") + who(t, 9, al="DAL") if t == 2026 else [])
        pd.DataFrame(rows).to_parquet(tmp_path / f"roster_weekly_{t}.parquet")
    columns = ["gsis_id", "display_name", "position", "rookie_season", "draft_year", "draft_pick", "draft_team", "latest_team", "status", "last_season"]
    players = [("vet", "Vet", "WR", 2005, 2005, 100, "OAK", "LV", "ACT", 2026), ("al", "Al", "RB", 2025, 2025, 90, "PIT", "DAL", "ACT", 2026),
               ("out", "Out", "RB", 2026, 2026, 9, "DAL", "DAL", "CUT", 2026)]                          # an early pick Dallas has already cut
    pd.DataFrame(players, columns=columns).to_parquet(tmp_path / "players.parquet")
    deals(tmp_path, al=[("Cowboys", "Extension", 2026.0, 30.0)])                                              # the year before the pick below
    d = ts.read(tmp_path, ["vet", "al"], ["WR", "RB"], 2026, 15)
    assert d.moved.tolist() == [False, True] and d.rival.isna().all()              # a franchise that moved cities isn't a new team
    # Next spring the draft is in and there are no weekly rosters yet. The rookie's draft team counts from day one.
    players += [("flo", "Flo", "FB", 2027, 2027, 30, "DAL", "DAL", "ACT", 2027)]
    pd.DataFrame(players, columns=columns).to_parquet(tmp_path / "players.parquet")
    for season, week in ((2026, 17), (2027, 0)):
        d = ts.read(tmp_path, ["vet", "al", "flo"], ["WR", "RB", "RB"], season, week)
        assert d.moved.tolist() == [False, True, False]
        assert d.rival.fillna("").tolist() == ["", "Flo", ""] and d.left.tolist() == [0, 1, 0] and not d.extended.any()
    # Dallas extends him that summer, and the pick no longer counts.
    deals(tmp_path, al=[("Cowboys", "Extension", 2027.0, 60.0)])
    d = ts.read(tmp_path, ["vet", "al", "flo"], ["WR", "RB", "RB"], 2027, 0)
    assert d.rival.isna().all() and (d.left == 0).all() and d.extended.tolist() == [False, True, False] and d.moved.tolist() == [False, True, False]
    # Two years later he's out of the league, whatever his old status still says.
    pd.DataFrame(who(2028, 1, al="DAL", vet="LV")).to_parquet(tmp_path / "roster_weekly_2027.parquet")
    pd.DataFrame(who(2028, 1, al="DAL", vet="LV")).to_parquet(tmp_path / "roster_weekly_2028.parquet")
    pd.DataFrame([(*r[:-1], 2028) if r[0] != "flo" else r for r in players], columns=columns).to_parquet(tmp_path / "players.parquet")
    assert ts.read(tmp_path, ["al"], ["RB"], 2028, 5).rival.isna().all()


def test_the_second_sign_fades_without_a_jump():
    path = np.array([ts.left([2024], [10], t, w)[0] for t in range(2023, 2029) for w in (WEEKS if t > 2023 else [17])])
    assert path[0] == 1 and path[-1] == 0                                    # full once he's drafted, still before the season
    assert (np.diff(path) <= 0).all() and np.diff(path).min() > -.03         # a week never takes more than a sliver
    assert ts.left([2024], [10], 2026, 17) == ts.left([2024], [10], 2027, 0)           # and the new season starts where the old one ended
    assert ts.left([np.nan, 2026], [5, np.nan], 2026, 5).tolist() == [0, 0]
    picks = ts.left(np.full(262, 2026), np.arange(1, 263), 2026, 0)          # and no pick is much worse than the one after it
    assert (picks[:32] == 1).all() and picks[63] == .5 and (picks[95:] == 0).all() and np.diff(picks).min() > -.02


def test_what_he_keeps():
    signs = pd.DataFrame(dict(moved=[False, True, False, True], left=[0, 0, 1, .5]))
    for lg, k in ts.KEEP.items():
        none, moved, new, both = ts.keep(signs, lg)
        assert (none == 1).all()
        assert moved.tolist() == [k["moved"][0]] + [k["moved"][1]] * 4
        np.testing.assert_allclose(new, [k["rival"][0]] + [k["rival"][1]] * 4)
        np.testing.assert_allclose(both, moved * (1 + new) / 2)
        assert ((0 < both) & (both <= 1)).all()


def test_the_cuts_are_the_ones_the_study_fitted():
    study = json.loads((ROOT / "fit/versus_ktc/own_team.json").read_text())
    assert {lg: {s: list(v) for s, v in k.items()} for lg, k in ts.KEEP.items()} == {lg: study[lg]["factors"] for lg in ts.KEEP}


def test_the_summary_names_who_is_new():
    old = pd.DataFrame(dict(player_id=list("abcdegh"), team=["PIT", "NYJ", "SF", "LV", "PIT", "NO", "MIN"], rival=[None, None, "Old Pick", None, None, "Rookie", None],
                            extended=[False] * 6 + [True]))
    new = pd.DataFrame(dict(player_id=list("abcdefgh"), name=["Al", "Bo", "Cy", "Di", "Ed", "Flo", "Gus", "Hal"], first_team=["PIT", "NYJ", "CAR", "KC", "PIT", "SF", "NO", "MIN"],
                            team=["DAL", "NYJ", "SF", "KC", "DAL", "SF", "NO", "MIN"], moved=[True, False, True, False, True, False, False, False],
                            rival=[None, "New Pick", *[None] * 6], extended=[False] * 6 + [True] * 2, usd=[90, 90, 90, 90, 5, 90, 90, 90]))
    text = ts.changes(new, old, lambda d: d.usd.to_numpy())
    # Cy's rival left, Ed is too cheap, Flo is new and Hal's extension is old news.
    assert text == ["Al (PIT → DAL)", "Bo (NYJ drafted New Pick)", "Di (back with KC)", "Gus (NO extended him)"]
