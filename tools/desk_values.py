"""Project active Redux rows only. Preserve price inputs and annual precision."""

import csv
from pathlib import Path

HISTORY = Path(__file__).resolve().parents[1] / "fit/ktc/history"


def values(league, needs):
    key = league["key"]
    expected = ["cpdodger" if i == league["me"] else f"Team {i + 1}" for i in range(12)]
    if expected != league["teams"]:
        raise ValueError("Use the anonymised MaxPF snapshot to build Redux")
    prices = {}
    field = "sf" if key == "sf" else "oneqb"
    for path in sorted(HISTORY.glob("ktc_????-??-??.csv"))[-4:]:
        if path.stem[4:] >= needs["market"]:
            continue
        with path.open() as f:
            prices[path.stem[4:]] = {
                (r["name"], r["pos"]): int(float(r[field] or 0)) or None for r in csv.DictReader(f)
            }
    rows = []
    for player in league["players"]:
        row = {
            k: player[k]
            for k in (
                "n",
                "p",
                "o",
                "nfl",
                "age",
                "s",
                "t",
                "k",
                "gap",
                "season",
                "rd",
                "frm",
                "x",
                "lo",
                "hi",
            )
            if k in player
        }
        if row["p"] != "PICK":
            row["history"] = [h.get((row["n"], row["p"])) for h in prices.values()]
        rows.append(row)
    return dict(
        schema=1,
        league=key,
        run=needs["run"],
        assets=rows,
        teams=expected,
        me=league["me"],
        lineup=league["lineup"],
        history=list(prices),
        roles={y: r["roles"] for y, r in needs["needs"].items()},
    )
