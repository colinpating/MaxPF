"""Post-confirmation checks for the injury interpretation. No recipe selection."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from features import choices, history, inputs, om
from report import paired


def reserve():
    frames = []
    for t in range(2016, 2025):
        a = pd.read_parquet(
            f"{om.RAW}/roster_weekly_{t}.parquet",
            columns=["season", "gsis_id", "game_type", "status", "week"],
        )
        frames.append(
            a[(a.game_type == "REG") & a.week.between(1, 14) & (a.status == "RES")]
        )
    return pd.concat(frames).groupby(["gsis_id", "season"]).week.nunique()


def diagnose(folder):
    winner = json.loads((folder / "selected.json").read_text())[0]
    cfg = next(c for c in choices() if c.label == winner)
    whole = om.seasons(om.weekly())
    missed = reserve()
    players = (
        pd.read_parquet(
            f"{om.RAW}/players.parquet", columns=["gsis_id", "display_name"]
        )
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
        .display_name
    )
    for lg in om.RULE:
        a = history(pd.read_parquet(folder / f"detail_{lg}.parquet"), whole)
        a["new"] = a[winner]
        a["eligible"] = False
        for pos, g in a.groupby("pos"):
            a.loc[g.index, "eligible"] = inputs(g, om.RULE[lg][0], pos, cfg)[2]
        a["name"] = a.player_id.map(players)
        a["loss"] = (a.new - a.v) ** 2 - (a.live - a.v) ** 2
        res = (
            missed.reindex(pd.MultiIndex.from_arrays([a.player_id, a.t]))
            .fillna(0)
            .values
            >= 2
        )
        broad = (a.Injury | res) & (a.g < 9)
        print(
            lg,
            "excess squared error by position",
            a.groupby("pos").loss.sum().round(1).to_dict(),
        )
        for tag, f in [
            ("eligible", a.eligible),
            ("fallback", ~a.eligible),
            ("Out or reserve", broad),
            ("Out or reserve with play", broad & (a.g > 0)),
            ("Down RB short", a["Down RB"] & (a.g < 9)),
            ("Down RB longer", a["Down RB"] & (a.g >= 9)),
            ("Down RB Out or reserve", a["Down RB"] & broad),
            ("Star RB 1–4 eligible", a["Star RB 1–4"] & a.eligible),
            ("Star RB 1–4 fallback", a["Star RB 1–4"] & ~a.eligible),
            ("Star RB 1–4 recent", a["Star RB 1–4"] & (a.t >= 2021)),
        ]:
            d = a[f]
            if d.empty:
                continue
            s = paired(d, "new", range(2016, 2025))
            print(
                tag,
                len(d),
                "direct",
                int(d.eligible.sum()),
                np.round([s[k] for k in ["old", "new", "lo", "hi", "b0", "b1"]], 4),
            )
        for label in ("All", "Down RB", "Star RB 1–4", "Injury", "Older"):
            d = a[a[label]]
            errors = d.groupby("player_id").loss.sum()
            print(
                label,
                "leave one career out SSE delta min/max",
                np.round([errors.sum() - errors.max(), errors.sum() - errors.min()], 1),
            )
        d = a[a["Star RB 1–4"]]
        best = d.groupby("name").loss.sum().nsmallest(2)
        print("two biggest reductions", best.round(2).to_dict())
        rest = d[~d.name.isin(best.index)]
        print(
            "without both",
            len(rest),
            np.round(
                [np.mean((rest[c] - rest.v) ** 2) ** 0.5 for c in ["live", "new"]], 4
            ),
        )


if __name__ == "__main__":
    diagnose(Path(sys.argv[1]))
