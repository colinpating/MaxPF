"""Separate confirmed slates with no roster from the player's team bye."""

import numpy as np
import pandas as pd

from fit.inseason.smooth.train import CUTS, S, levels, om, read, train


def complete(z):
    # Recent nflverse files omit entire teams on bye. Infer no absence on
    # any such slate, including when the player's team is unknown.
    return z[
        (z.groupby("week").team.transform("nunique") == 32)
        & (z.groupby("week").gsis_id.transform("size") >= 1000)
    ]


def prepare(weeks=range(19)):
    parts = []
    for t in range(2010, 2027):
        z = pd.read_parquet(
            f"{om.RAW}/roster_weekly_{t}.parquet",
            columns=["gsis_id", "week", "game_type", "team"],
        )
        z = z[z.game_type.eq("REG") & z.week.le(14 if t == 2026 else 18)]
        # Never infer individual absences from an absent weekly file.
        z = complete(z)
        r = z.drop_duplicates(["gsis_id", "week"]).assign(t=t)
        parts.append(r)
    roster = pd.concat(parts)
    for w in weeks:
        d = read(w)
        v = roster[roster.week <= w]
        n = d.t.map(v.groupby("t").week.nunique()).fillna(0).values
        seen = (
            v.groupby(["gsis_id", "t"])
            .week.nunique()
            .reindex(pd.MultiIndex.from_frame(d[["player_id", "t"]]))
            .fillna(0)
            .values
        )
        d["off"] = np.minimum(n - seen, w - d.slates).clip(lower=0)
        d[["player_id", "t", "off"]].to_parquet(S / f"off{w}.parquet", index=False)


def with_off(d):
    z = pd.concat(
        [pd.read_parquet(S / f"off{w}.parquet").assign(w=w) for w in d.w.unique()]
    )
    return d.merge(z, on=["player_id", "t", "w"], how="left", validate="1:1")


if __name__ == "__main__":
    prepare()
    train(
        with_off(levels(pd.concat([read(w) for w in CUTS], ignore_index=True))),
        "roster",
        [0, 2, 5],
        "roster",
    )
