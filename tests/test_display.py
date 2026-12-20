from pathlib import Path
import json

import pandas as pd
import pytest

from fit.ktc.display import caution, rookie_games, LV, RULE, above_market


def test_study_scope_and_cutoffs():
    level = LV[RULE["sf"][0]]["RB"]
    for year in (2025, 2026):
        for rnd in (1, 2, 3):
            assert caution(year, 2026, rnd, 0, 0, level) == "low"
        for rnd in (4, 7, None):
            assert caution(year, 2026, rnd, 7, 90, level) is None
            assert caution(year, 2026, rnd, 8, 8 * level, level) is None
            assert caution(year, 2026, rnd, 8, 8 * level + 0.01, level) == "high"
    for year in (2024, 2027):
        assert caution(year, 2026, 1, 8, 120, level) is None
        assert caution(year, 2026, None, 8, 120, level) is None


def test_weekly_floor_and_week_14():
    weekly = pd.DataFrame(
        dict(
            player_id=["p"] * 5,
            position=["RB"] * 4 + ["WR"],
            week=[1, 14, 15, 2, 3],
            season_type=["REG"] * 3 + ["POST", "REG"],
            fantasy_points_ppr=[-4, 10, 100, 100, 100],
            receptions=[0, 4, 0, 0, 0],
        )
    )
    assert rookie_games(weekly, 17) == {"p": {"size": 2, "sum": 8}}
    assert rookie_games(weekly, 8) == {"p": {"size": 1, "sum": 0}}
    with pytest.raises(ValueError):
        rookie_games(pd.concat([weekly, weekly]), 14)


def test_public_reports_follow_fits():
    folder = Path(__file__).resolve().parents[1] / "fit/ktc/current"
    for lg, suffix in (("sf", ""), ("1qb", "_1qb")):
        report = json.loads((folder / f"desk/needs-{lg}.json").read_text())
        assert report["levels"] == LV[RULE[lg][0]]
        assert report["rbFlags"] == json.loads((folder / f"desk/trades-{lg}.json").read_text())["rbFlags"]
        df = pd.read_csv(folder / f"dynasty_title{suffix}.csv")
        prior = pd.read_csv(folder / "prospect_recent.csv").set_index("player_id")
        active = df[df.prior_weight.notna()]
        assert len(active) == len(report["blends"])
        rosters = json.loads((folder / "roster_titles.json").read_text())
        (league,) = [l for l in rosters["leagues"] if l["key"] == lg]
        for p in league["players"]:
            if p.get("src") == "blend":
                assert report["blends"][f"{p['cls']}-{p['pick']}"] == round(sum(p["t"]), 2)
        for player in active.itertuples():
            year = prior.loc[player.player_id, "draft_class"]
            value = sum(
                round(getattr(player, f"t{y}") / (1 + league["disc"]) ** i, 2) for i, y in enumerate(league["years"])
            )
            assert report["blends"][f"{int(year)}-{int(player.pick)}"] == round(value, 2)


def test_already_above_market():
    assert above_market(5000, -1000)
    assert not above_market(5000, -999)
    assert not above_market(5000, 1000)
    assert not above_market(5000, None)
    assert not above_market(None, None)
    folder = Path(__file__).resolve().parents[1] / "fit/ktc/current"
    for league in json.loads((folder / "roster_titles.json").read_text())["leagues"]:
        report = json.loads((folder / f"desk/needs-{league['key']}.json").read_text())
        for p in league["players"]:
            if p["p"] == "RB" and above_market(p.get("k"), p.get("gap")):
                assert report["rbFlags"].get(p["n"]) != "low"
