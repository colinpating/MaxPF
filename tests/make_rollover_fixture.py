"""Make a synthetic 2026 cut from the Week 14 nflverse cache in a NEW directory.

python tests/make_rollover_fixture.py RAW LATEST_JSON WEEK NEW_DIRECTORY

The copied Week 12 lines merely exercise the pipeline. Never use these fixtures
to measure forecast accuracy or for publication.
"""

import argparse
import json
from pathlib import Path
import shutil

import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("latest", type=Path)
    parser.add_argument("week", type=int, choices=range(15, 19))
    parser.add_argument("out", type=Path)
    a = parser.parse_args()
    a.out.mkdir()
    for f in a.raw.glob("*.parquet"):
        shutil.copyfile(f, a.out / f.name)
    games = pd.read_parquet(a.raw / "sched.parquet")
    games = games[games.season <= 2026].copy()
    reg = (games.season == 2026) & (games.game_type == "REG")
    scores = ["home_score", "away_score"]
    games.loc[reg & (games.week > a.week), scores] = None
    games.loc[reg & games.week.between(15, a.week), scores] = [21.0, 14.0]
    games.to_parquet(a.out / "sched.parquet")
    for source, team in [("stats_player_week", "team"), ("ep_weekly", "posteam"), ("snap_counts", "team")]:
        name = f"{source}_2026.parquet"
        lines = pd.read_parquet(a.raw / name)
        parts = [lines[lines.week <= 14]]
        for week in range(15, a.week + 1):
            sample = lines[lines.week == 12].copy()
            schedule = games[reg & (games.week == week)].set_index("game_id")
            ids = {v: k for side in ("home_team", "away_team") for k, v in schedule[side].items()}
            assert len(ids) == 32
            sample["game_id"] = sample[team].map(ids)
            sample["week"] = week
            parts.append(sample)
        pd.concat(parts, ignore_index=True).to_parquet(a.out / name)
    snapshot = json.loads(a.latest.read_text())
    for league in snapshot["leagues"]:
        assert league["season"] == 2026
        league["last_scored"] = a.week
    (a.out / "latest.json").write_text(json.dumps(snapshot))


if __name__ == "__main__":
    main()
