"""Extend the engine's season replays back before the Sleeper era without touching any live files."""

import json
import os
import sys
from pathlib import Path

F = Path(__file__).resolve().parents[1]


def run(dst, league, years):
    name = "superflex" if league == "sf" else "1qb"
    cfg = F / "leagues" / name
    opts = json.loads(Path(str(cfg) + "_levels.json").read_text())["runs"]
    os.environ.update(
        CL_WAIVERS="1",
        CL_WAIVER_RANK=",".join(f"{k}:{v}" for k, v in opts["waiver_rank"].items()),
        CL_SEASONS=",".join(map(str, years)),
    )
    sys.argv = [
        "calibrate_levels",
        str(dst / "raw"),
        "",
        str(cfg) + ".json",
        "",
        str(opts["drafts"]),
        str(opts["schedules"]),
    ]
    file = F / "calibrate_levels.py"
    src = (
        file.read_text()
        .split("if __name__ ==")[0]
        .replace("weekly(DATA, 2012,", "weekly(DATA, min(SEASONS)-3,")
        .replace("SPROJ, TAGGED = sleeper_projections()", "SPROJ, TAGGED = {}, set()")
    )
    assert max(years) < 2020
    ns = {"__file__": str(file), "__name__": "replay"}
    exec(compile(src, file, "exec"), ns)  # noqa: S102 - archived MaxPF code from a fixed commit
    for y in years:
        path = dst / f"{league}_{y}.csv"
        if not path.exists():
            out = ns["run_season"](y)
            out.to_csv(path, index=False)


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2], list(map(int, sys.argv[3:])))
