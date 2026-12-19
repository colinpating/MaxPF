"""Descriptive Week 14 usage cross-checks and current market sensitivities."""

import os
from pathlib import Path

import pandas as pd


def nfl():
    rows = []
    for year in range(2019, 2027):
        d = pd.read_parquet(
            Path(os.environ["RAW"]) / f"stats_player_week_{year}.parquet",
            columns=[
                "player_id",
                "team",
                "week",
                "season_type",
                "position",
                "rushing_yards",
                "rushing_tds",
                "carries",
                "fantasy_points_ppr",
                "receptions",
            ],
        )
        d = d[d.season_type.eq("REG") & d.week.between(1, 14)].fillna(0).copy()
        assert d.week.max() == 14
        d["base"] = d.fantasy_points_ppr - 0.5 * d.receptions
        d["rush"] = d.rushing_yards / 10 + d.rushing_tds * 6
        s = d.groupby(["position", "player_id"])[["base", "rush", "receptions"]].sum()
        q = s.loc["QB"].nlargest(12, "base")
        a = (
            d[d.position == "RB"]
            .groupby(["team", "player_id"])
            .carries.sum()
            .groupby(level=0)
        )
        assert len(a) == 32
        t = s.loc["TE"]
        gap = []
        for rule in [0.5, 1.0, 1.25, 1.5]:
            v = (t.base + (rule - 0.5) * t.receptions).nlargest(12)
            gap.append(round(float(v.iloc[:3].mean() - v.iloc[11]), 1))
        rows.append(
            {
                "year": year,
                "qbRushPct": round(100 * q.rush.sum() / q.base.sum(), 1),
                "topBackPct": round(100 * (a.max() / a.sum()).mean(), 1),
                "teGap": dict(zip(["50", "100", "125", "150"], gap)),
            }
        )
    return rows


if __name__ == "__main__":
    for entry in nfl():
        print(entry)
