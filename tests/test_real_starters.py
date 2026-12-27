"""The schedule file's listed starter is corrected from who threw the ball."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("pyarrow")
spec = importlib.util.spec_from_file_location("nfl_download", Path(__file__).resolve().parents[1] / "fit/download.py")
download = importlib.util.module_from_spec(spec)
spec.loader.exec_module(download)


def test_only_a_starter_who_never_threw_is_replaced(tmp_path):
    games = pd.DataFrame([
        # Mariota never played. Jones threw two passes and got hurt, so he did start.
        ("REG", 1, "WAS", "NYG", 24.0, "mariota", "Marcus Mariota", "jones", "Daniel Jones"),
        # A tight end who started at quarterback stays. Atlanta's stats aren't in yet.
        ("REG", 2, "NO", "ATL", 17.0, "hill", "Taysom Hill", "cousins", "Kirk Cousins"),
        # Not played yet, then a playoff game. Neither is touched.
        ("REG", 3, "WAS", "NO", None, "mariota", "Marcus Mariota", "hill", "Taysom Hill"),
        ("WC", 19, "WAS", "NO", 20.0, "mariota", "Marcus Mariota", "hill", "Taysom Hill"),
    ], columns=["game_type", "week", "home_team", "away_team", "home_score", "home_qb_id", "home_qb_name", "away_qb_id", "away_qb_name"]).assign(season=2024)
    stats = pd.DataFrame([
        ("daniels", "Jayden Daniels", "WAS", 1, "REG", 30), ("runner", "A Back", "WAS", 1, "REG", 1), ("jones", "Daniel Jones", "NYG", 1, "REG", 2),
        ("lock", "Drew Lock", "NYG", 1, "REG", 28), ("hill", "Taysom Hill", "NO", 2, "REG", 9), ("siemian", "Trevor Siemian", "NO", 2, "REG", 15),
        ("daniels", "Jayden Daniels", "WAS", 3, "REG", 30), ("daniels", "Jayden Daniels", "WAS", 19, "POST", 30),
    ], columns=["player_id", "player_display_name", "team", "week", "season_type", "attempts"])
    games.to_parquet(tmp_path / "sched.parquet")
    stats.to_parquet(tmp_path / "stats_player_week_2024.parquet")

    assert download.real_starters(str(tmp_path)) == [(2024, 1, "WAS", "Marcus Mariota", "Jayden Daniels")]
    want = games.copy()
    want.loc[0, ["home_qb_id", "home_qb_name"]] = ["daniels", "Jayden Daniels"]
    pd.testing.assert_frame_equal(pd.read_parquet(tmp_path / "sched.parquet"), want)
    assert download.real_starters(str(tmp_path)) == []                       # a second run finds nothing left to fix
