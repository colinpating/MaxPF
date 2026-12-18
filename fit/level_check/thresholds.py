"""Apply the actual historical Redux tables without changing any production file."""

import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

FIT = Path(__file__).resolve().parents[1]
K = FIT / "ktc"
sys.path[:0] = [str(K), str(FIT)]
import one_method as om


def table(sf, qb, te):
    first = dict(zip(om.POS, sf, strict=True))
    later = dict(first, TE=(2 * first["TE"] + te) / 3)
    return {"125": first, "100": later, "50": dict(first, QB=qb, TE=te)}


SETS = {
    "live": {
        "125": {
            "QB": 13.43019132,
            "RB": 7.92814717,
            "WR": 8.35968605,
            "TE": 8.00361247,
        },
        "100": {
            "QB": 13.43071621,
            "RB": 7.84349131,
            "WR": 8.28816864,
            "TE": 7.73679126,
        },
        "50": {"QB": 17.71895119, "RB": 8.53862916, "WR": 9.05269957, "TE": 7.47759043},
    },
    "nov": table([14.79725, 9.018, 9.7785, 9.09225], 18.01575, 7.77475),
    "dec": table([15.47375, 9.5895, 10.164, 9.66075], 18.59025, 8.42325),
}


def replace(name):
    return patch.object(om, "LV", SETS[name])


def league_levels():
    def raw(lg):
        cfg = json.loads((FIT / "leagues" / (lg + "_levels.json")).read_text())
        assert cfg["runs"]["waivers"]
        return {p: cfg["title_linear"][p]["est"] for p in om.POS}

    sf, one = raw("superflex"), raw("1qb")
    later = sf
    return {"125": sf, "100": later, "50": one}


# Research scripts only. Preserve the previous three-table study by default.
if os.environ.get("LEVEL_STUDY") in ("own", "own-aligned"):
    del SETS["nov"]
    SETS["raw"] = league_levels()
    if os.environ["LEVEL_STUDY"] == "own-aligned":
        SETS = {k: SETS[k] for k in ("dec", "live", "raw")}

# Reuse this experiment's folds and scoring on a new payout yardstick.
PAYOUT = Path(os.environ["PAYOUT_OUT"]) if os.environ.get("PAYOUT_OUT") else None
if PAYOUT:

    def payout_levels(lg):
        row = json.loads((PAYOUT / f"{lg}.json").read_text())
        return {pos: row[pos] for pos in om.POS}

    sf, one = payout_levels("sf"), payout_levels("1qb")
    SETS = {
        "live": SETS["live"],
        "raw": league_levels(),
        "pay": {
            "125": sf,
            "100": sf,
            "50": one,
        },
    }

    if os.environ.get("OLD_PAYOUT"):
        # Hold the new payout outcome fixed, include the prior payout table.
        prior = Path(os.environ["OLD_PAYOUT"])
        old = {
            key: {
                p: v
                for p, v in json.loads((prior / f"{lg}.json").read_text()).items()
                if p in om.POS
            }
            for key, lg in [("125", "sf"), ("50", "1qb")]
        }
        old["100"] = old["125"]
        SETS["clean"] = SETS["pay"]
        SETS["pay"] = old
