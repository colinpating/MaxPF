"""Observed slates and opportunity at cut. No future schedules as evidence."""

import os
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from fit.inseason.all_clock import om, sources

S = Path(os.environ.get("SM", "/tmp/slates"))
CUTS = (0, 1, 3, 4, 7, 10, 14, 17)
KEY = ["player_id", "t", "w"]


def slates(sched, roster):
    final = sched[sched.game_type.eq("REG") & sched.home_score.notna()]
    played = pd.concat(
        [
            final[["season", "week", k + "_team"]].rename(columns={k + "_team": "team"})
            for k in ("away", "home")
        ]
    )
    r = roster[roster.game_type.eq("REG")].dropna(subset=["gsis_id"])
    d = r.merge(played, on=["season", "team", "week"]).drop_duplicates(
        ["season", "week", "gsis_id"]
    )
    return (
        d.groupby(["gsis_id", "season", "week"])
        .size()
        .unstack(fill_value=0)
        .sort_index(axis=1)
        .cumsum(axis=1)
    )


def generate(weeks=range(19)):
    S.mkdir(exist_ok=True, parents=True)
    cur, names, board = sources()
    members = pd.concat(
        [
            pd.read_parquet(
                f"{om.RAW}/roster_weekly_{t}.parquet",
                columns=["season", "week", "team", "game_type", "gsis_id"],
            )
            for t in range(2010, 2027)
        ]
    )
    played = slates(pd.read_parquet(f"{om.RAW}/sched.parquet"), members)
    games = om.weekly()
    games = games[(games.season < 2026) | (games.week <= 14)]
    games = pd.concat(
        [games, games.iloc[:1].assign(player_id="sentinel", season=2026, week=18)]
    )
    om.seasons(games[games.season < 2026]).reset_index().to_parquet(S / "truth.parquet")
    for w in weeks:
        with patch.object(om, "weekly", lambda: games):
            b, _ = om.panel(w, cur, expanded=True, prospects=board)
            with patch.object(om, "NOW", 2025):
                y, _ = om.panel(min(w, 17), cur.iloc[:0], expanded=True)
        z = pd.concat([b[b.h == 1], y[(y.t == 2025) & (y.h == 1)]], ignore_index=True)
        if w > 14:
            z = z[z.t < 2026].copy()
        z = z.drop(columns=["games", "total125", "total50", "total100", "h"]).copy()
        z["avail"] = z.avail.fillna(0)
        z["w"] = w
        z["slates"] = (
            0
            if w == 0
            else played[w]
            .reindex(pd.MultiIndex.from_frame(z[["player_id", "t"]]))
            .fillna(0)
            .values
        )
        z["slates"] = np.maximum(z.slates, z.g)
        z["name"] = z.player_id.map(names)
        z.to_parquet(S / f"panel{w}.parquet", index=False)
        print(w, len(z), z.slates.max(), flush=True)


if __name__ == "__main__":
    generate()
