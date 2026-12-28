"""The weekly player list needs no fitted prices, projected points or league settings."""

import pandas as pd
import pytest

from fit.ktc.player_metadata import build


@pytest.fixture
def raw(tmp_path):
    # Include a position switch, a veteran missing this season and a player
    # who first appears after the fantasy scoring window closes.
    stats = pd.DataFrame([
        (2024, 1, "REG", "a", "Earlier", "WR"),
        (2024, 2, "REG", "a", "Earlier", "WR"),
        (2024, 3, "REG", "d", "Inactive", "TE"),
        (2025, 1, "REG", "b", "Veteran", "QB"),
        (2025, 17, "REG", "b", "Veteran", "QB"),
        (2025, 18, "REG", "b", "Veteran", "QB"),
        (2026, 1, "REG", "a", "Current", "RB"),
        (2026, 1, "PRE", "b", "Preseason", "QB"),
        (2026, 1, "REG", "b", "Defense", "CB"),
        (2026, 2, "REG", "a", "Later", "WR"),
        (2026, 18, "REG", "c", "Finale", "TE"),
    ], columns=["season", "week", "season_type", "player_id", "player_display_name", "position"])
    for year in range(2012, 2027):
        stats[stats.season == year].to_parquet(tmp_path / f"stats_player_week_{year}.parquet", index=False)
    pd.DataFrame({
        "gsis_id": list("abcd"),
        "birth_date": ["2000-09-01"] * 4,
        "draft_pick": [80, None, 1, 29],
        "rookie_season": [2024, 2018, 2026, 2024],
    }).to_parquet(tmp_path / "players.parquet", index=False)
    return tmp_path


def test_player_inputs_cover_only_recent_regular_season_evidence(raw):
    table = build(raw, 2026, 1)
    assert list(table) == ["player_id", "name", "pos", "g", "g_prev", "age", "pick", "exp"]
    assert table.values.tolist() == [
        ["a", "Current", "WR", 1, 0, 26.2, 80, 2],
        ["b", "Veteran", "QB", 0, 2, 26.2, 300, 8],
    ]
    final = build(raw, 2026, 18).set_index("player_id")
    assert final.loc["a", ["name", "g"]].tolist() == ["Later", 2]
    assert final.at["b", "g_prev"] == 2
    assert final.at["c", "g"] == 1


def test_metadata_rejects_stale_or_ambiguous_evidence(raw):
    with pytest.raises(ValueError, match="behind"):
        build(raw, 2026, 3)
    path = raw / "stats_player_week_2026.parquet"
    stats = pd.read_parquet(path)
    pd.concat([stats, stats.iloc[:1]]).to_parquet(path, index=False)
    with pytest.raises(ValueError, match="Ambiguous"):
        build(raw, 2026, 1)
