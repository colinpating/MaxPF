"""Create an isolated 2027 Week 1 smoke test from make_rollover_fixture.py Week 18.

Use a new private directory. No real prices or outcomes can be inferred from it.
Keep the source run's timestamp, teams and simulations for paired export checks.
"""

import argparse
from datetime import date
import json
from pathlib import Path
import shutil

import pandas as pd


def make(completed, prospects, out):
    out.mkdir(mode=0o700)
    repo = Path(__file__).resolve().parents[1]
    for name in ["data", "maxpf", "fit", "tools"]:
        shutil.copytree(repo / name, out / "maxpf" / name, ignore=shutil.ignore_patterns("__pycache__"))
    raw = out / "raw"
    shutil.copytree(completed, raw)
    schedule = pd.read_parquet(raw / "sched.parquet")
    year = schedule[(schedule.season == 2026) & (schedule.game_type == "REG")].copy()
    assert year.home_score.notna().all() and year.away_score.notna().all()
    year["season"] = 2027
    year["gameday"] = (pd.to_datetime(year.gameday) + pd.Timedelta(days=364)).dt.strftime("%Y-%m-%d")
    year["game_id"] = year.game_id.str.replace("2026_", "2027_")
    year.loc[year.week > 1, ["home_score", "away_score"]] = None
    pd.concat([schedule[schedule.season <= 2026], year], ignore_index=True).to_parquet(raw / "sched.parquet")
    for prefix in ("stats_player_week", "ep_weekly", "snap_counts", "roster_weekly"):
        old = pd.read_parquet(raw / f"{prefix}_2026.parquet")
        part = old[old.week == 1].copy()
        part["season"] = 2027
        if "game_id" in part:
            part["game_id"] = part.game_id.str.replace("2026_", "2027_")
        part.to_parquet(raw / f"{prefix}_2027.parquet")

    saved = json.loads((raw / "latest.json").read_text())
    for league in saved["leagues"]:
        league.update(season=2027, last_scored=1)
        for right in league["pick_owners"]:
            right["season"] += 1
        for tab in ("now", "next"):
            if league[tab].get("tank"):
                league[tab]["tank"]["season"] += 1
    (raw / "latest.json").write_text(json.dumps(saved))

    # Dummy slots have unique IDs and no NFL games. The public board still
    # belongs to 2027 and cannot be reused for 2028.
    dest = out / "nfl-prospect-model"
    (dest / "outputs").mkdir(parents=True)
    (dest / "data").symlink_to(prospects.resolve() / "data")
    info = pd.read_parquet(raw / "players.parquet")
    dob = date(2005, 1, 1) if info.birth_date.dtype == object else "2005-01-01"
    entries = []
    for pos in ["qb", "wr", "rb", "te"]:
        file = Path("outputs") / f"{pos}_players.json"
        doc = json.loads((prospects / file).read_text())
        for r in doc["rows"]:
            if r["draft_class"] == 2027 and r.get("title_superflex") is not None:
                i = len(entries) + 1
                r.update(pick=i, player=f"Synthetic {pos}{i}")
                entries.append(dict(gsis_id=f"fake-{i:04}", position=pos.upper(), draft_year=2027,
                                    draft_pick=i, birth_date=dob, rookie_season=2027))
        (dest / file).write_text(json.dumps(doc))
    pd.concat([info, pd.DataFrame(entries)], ignore_index=True).to_parquet(raw / "players.parquet")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ["completed", "prospects", "out"]:
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    make(args.completed, args.prospects, args.out)
