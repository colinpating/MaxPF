"""Run MaxPF's real-week bank check on every season. Keep only error counts and spreads."""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from maxpf.league import rebuild_check
from maxpf.lineup import parse_slots

S = Path(os.environ["S"])


def check(path, db):
    key = path.name.split("_")[0]
    config = json.loads(path.read_text())
    slots = parse_slots(config["roster_positions"])

    def load(s):
        return json.loads((path.parent / (key + "_" + s + ".json")).read_text())

    rows = sorted(load("rosters"), key=lambda r: r["id"])
    r = [{"settings": x["stats"]} for x in rows]
    mups = {w: load(f"matchups_{w}") for w in range(1, 15)}
    lookup = {x["id"]: i for i, x in enumerate(rows)}
    report, _ = rebuild_check(r, list(range(12)), mups, db, slots, 14, lookup)
    mp = report["Sleeper Max PF"]
    gap = report.Gap
    # The public Sleeper players endpoint lists DB/WR and FB/RB eligibility.
    eligible = dict(db)
    eligible.update({"12530": {"position": "WR"}, "11510": {"position": "RB"}})
    corrected, _ = rebuild_check(r, list(range(12)), mups, eligible, slots, 14, lookup)
    return {
        "with_eligibility": int((corrected.Gap == 0).sum()),
        "remaining": corrected.Gap.abs().max(),
        "lg": key[:-4],
        "year": int(key[-4:]),
        "mean": mp.mean(),
        "sd": mp.std(ddof=0),
        "exact": int((gap == 0).sum()),
        "mae": gap.abs().mean(),
        "max": gap.abs().max(),
        "bias": np.mean(gap),
    }


if __name__ == "__main__":
    players = pd.read_csv(S / "sleeper_players.csv.gz", dtype=str).fillna("")
    db = (
        players.drop_duplicates("player_id")
        .set_index("player_id")
        .to_dict(orient="index")
    )
    a = pd.DataFrame([check(p, db) for p in sorted((S / "api").glob("*config.json"))])
    print(a.round(3).to_string(index=False))
    a.to_csv(S / "banked.csv", index=False)
