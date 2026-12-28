"""Build the shared NFL player list from stat lines and biographies alone.

The league fits add draft prospects with no recent stat line separately.
Run once before both fits with python3 -I player_metadata.py OUTPUT.csv [WEEK].
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

COLUMNS = ["player_id", "name", "pos", "g", "g_prev", "age", "pick", "exp"]
STATS = ["season", "week", "season_type", "player_id", "player_display_name", "position"]


def build(raw, season, week):
    """The most recent two seasons set eligibility, longer history sets primary position."""
    if not 1 <= week <= 18:
        raise ValueError("Invalid NFL evidence week")
    raw = Path(raw)
    history = []
    for year in range(2012, season + 1):
        data = pd.read_parquet(raw / f"stats_player_week_{year}.parquet", columns=STATS)
        # Keep the same historical position vote as the original player list.
        # Only the fully settled current season may include Week 18 evidence.
        end = week if year == season else 17
        history.append(data[
            data.season.eq(year) & data.season_type.eq("REG") & data.week.between(1, end)
            & data.position.isin(["QB", "RB", "WR", "TE"])
        ])
    stats = pd.concat(history, ignore_index=True).sort_values(["season", "week"])
    if stats.player_id.isna().any() or stats.duplicated(["player_id", "season", "week"]).any():
        raise ValueError("Ambiguous weekly player stats")
    recent = stats[stats.season >= season - 1]
    if recent[recent.season.eq(season)].week.max() != week:
        raise ValueError("Player stats behind the evidence week")

    games = recent.groupby(["player_id", "season"]).size().unstack(fill_value=0)
    bio = pd.read_parquet(raw / "players.parquet", columns=["gsis_id", "birth_date", "draft_pick", "rookie_season"])
    bio = bio.drop_duplicates("gsis_id").set_index("gsis_id").reindex(games.index)
    rows = pd.DataFrame(index=games.index)
    votes = stats[stats.player_id.isin(games.index)].groupby("player_id")
    rows["name"] = votes.player_display_name.last()
    rows["pos"] = votes.position.agg(lambda s: s.value_counts().index[0])
    rows["g"] = games[season]
    rows["g_prev"] = games.get(season - 1, 0)
    birth = pd.to_datetime(bio.birth_date, errors="coerce")
    rows["age"] = (((pd.Timestamp(season, 9, 1) - birth).dt.days / 365.25) + .25).round(1)
    rows["pick"] = bio.draft_pick.fillna(300)
    rows["exp"] = season - bio.rookie_season
    return rows.dropna(subset=["age"]).reset_index()[COLUMNS]


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import nflweek
    from one_method import NOW, RAW

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("week", type=int, nargs="?")
    args = parser.parse_args()
    week = args.week if args.week is not None else nflweek.evidence_week(RAW, NOW)
    players = build(RAW, NOW, week)
    players.to_csv(args.output, index=False)
    print(f"Week {week}, {len(players)} players with recent stat lines")


if __name__ == "__main__":
    main()
