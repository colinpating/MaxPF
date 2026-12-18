"""Replay only in scratch, calling the source simulator and its estimators."""

import os
import runpy
import sys
from pathlib import Path

import pandas as pd


def run(root, out, config, tag, waivers):
    os.environ.update(
        CL_WAIVERS=waivers,
        CL_WAIVER_RANK="QB:5,RB:7,WR:6,TE:8"
        if "1qb" in config.name
        else "QB:4,RB:8,WR:5,TE:12",
        CL_SEASONS=",".join(map(str, range(2015, 2026))),
    )
    sys.argv = [
        "calibrate_levels",
        os.environ["RAW"],
        str(out),
        str(config),
        str(out / tag),
        "150",
        "40",
    ]
    ns = runpy.run_path(str(root / "fit/calibrate_levels.py"))
    # Optional provenance replay only. The archived player-season export places
    # Justin Shorter at TE instead of WR. He had zero points, fewer than four
    # games each year and no impact on the position means. Keep raw data intact.
    years = ns["SEASONS"]
    if tag.endswith("_archive"):
        idx = ns["S_IDX"]
        years = [2024, 2025]
        for t in years:
            key = ("00-0038590", t)
            assert idx.at[key, "g"] < 4 and idx.at[key, "ppg"] == 0
            idx.at[key, "position"] = "TE"
    frames = []
    for t in years:
        f = ns["run_season"](t)
        frames.append(f)
    d = pd.concat(frames, ignore_index=True)
    d.to_csv(out / (tag + ".csv"), index=False)
    print(tag, ns["fit_points"](d, "d_started"), ns["fit_title"](d, False), flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), *sys.argv[4:])
