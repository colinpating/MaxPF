"""Reconcile the actual opening books. Only historical NFL data and aggregate group effects."""

from pathlib import Path
import os, sys, json
import pandas as pd
import numpy as np

HERE = Path(__file__).resolve().parent
V = HERE.parent / "market/v2"
sys.path.insert(0, str(V))
from confidence import metadata, matched, purchases
from panels import markets
from archetype_panel import RUN

B = Path(os.environ["B"])
RAW = Path(os.environ["RAW"])


def context(t, w):
    d = pd.read_parquet(
        RAW / f"stats_player_week_{t}.parquet",
        filters=[("week", "<=", w), ("season_type", "=", "REG")],
    )
    d["rush"] = d.rushing_yards.fillna(0) * 0.1 + 6 * d.rushing_tds.fillna(0)
    d["pts"] = d.fantasy_points_ppr.fillna(0) - 0.5 * d.receptions.fillna(0)
    s = pd.read_parquet(
        RAW / "sched.parquet",
        filters=[("season", "=", t), ("game_type", "=", "REG"), ("week", "<=", w)],
    )
    s = pd.concat(
        [
            s.rename(columns={side + "_qb_id": "player_id"})[["player_id", "week"]]
            for side in ["home", "away"]
        ]
    )
    a = d.merge(s.assign(start=1), how="left", on=["player_id", "week"])
    z = a.groupby("player_id").agg(
        games=("week", "size"),
        rush=("rush", "mean"),
        ppg=("pts", "mean"),
        start=("start", "sum"),
    )
    z["recent"] = s[s.week > w - 5].groupby("player_id").size()
    z["rushstart"] = a[a.start.eq(1)].groupby("player_id").rush.mean()
    return z.fillna(0)


def frame(lg, key):
    lookup = purchases(lg)
    d = matched(lg, key, lookup).dropna(
        subset=["model", "otherModel", "earned", "otherEarned"]
    )
    ids = pd.read_csv(RUN / "ids.csv", low_memory=False)
    aug, may, *_ = markets(RUN, ids, lg)
    pieces = []
    for yr, x in d.groupby("year"):
        a = x.groupby("focus").mean(numeric_only=True)
        a = a.join(metadata()[["display_name", "birth_date", "position", "draft_year"]])
        a["age"] = yr - pd.to_datetime(a.birth_date).dt.year
        a = a.join(context(yr - 1, 16 if yr <= 2021 else 17)).fillna(
            {"start": 0, "recent": 0, "rush": 0}
        )
        a["rank"] = aug[yr].groupby("pos").price.rank(ascending=False)
        a["change"] = aug[yr].price / may[yr].price - 1
        a["flag"] = a.index.map(lambda i: ",".join(lookup[yr, 8, i][1]))
        pieces.append(a.reset_index())
    rows = pd.concat(pieces)
    result = rows[rows.year <= 2021].groupby("year").ours.mean().mean()
    assert abs(result - (-50.34 if lg == "sf" else -30.49)) < 0.01
    rows.to_csv(B / f"{key}.csv", index=False)
    if key == "QB":
        a = rows[rows.year <= 2021]
        print(
            a.sort_values("ours")[
                [
                    "display_name",
                    "rank",
                    "age",
                    "start",
                    "recent",
                    "rush",
                    "model",
                    "price",
                    "earned",
                    "ours",
                    "theirs",
                ]
            ]
            .round(1)
            .to_string(index=False)
        )
    else:
        a = rows[rows.year <= 2021]
        for f in [
            a.position,
            a.change.lt(0),
            a.flag.str.contains("absence"),
            a.flag.str.contains("sparse"),
        ]:
            print(
                a.groupby(f).ours.agg(["size", "mean"]),
                a.groupby(f)[["theirs", "gap", "edge"]].mean().round(1),
            )
        print(
            a.sort_values("ours")
            .head(12)[["display_name", "year", "change", "flag", "ours", "theirs"]]
            .round(2)
        )


if __name__ == "__main__":
    frame("sf", "QB")
    frame("1qb", "H2")
