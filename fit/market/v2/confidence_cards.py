"""Public projection of the reviewed bias audit. No fitting in the site build."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def card(row, detail):
    keys = ["grade", "verdict", "n", "screen", "mechanism", "sign"]
    if row["n"]:
        keys += ["ours", "theirs", "gap", "cleanN"]
    c = {key: row[key] for key in keys}
    if row.get("clean"):
        c["after"] = row["clean"]["gap"]
    if row.get("rankingVintage"):
        c["rankingBias"] = row["rankingVintage"]["ours"]
    if row["n"]:
        c["band"] = round(0.1 * row["scale"], 2)
        c["sensitive"] = (
            row["wide"] != row["verdict"] or row["strict"] != row["verdict"]
        )
    c["why"] = row["why"].split(". ")[0].rstrip(".") + "."
    if detail:
        c["why"] = row["why"]
        if row["n"]:
            c.update(
                {
                    k: row[k]
                    for k in (
                        "years",
                        "price",
                        "model",
                        "earned",
                        "edge",
                        "heldDrivers",
                    )
                }
            )
            if row["cluster"]:
                c["range"] = [row["cluster"][k] for k in ("ours", "theirs")]
            if row["cleanN"]:
                c["controlled"] = [row["clean"][k] for k in ("ours", "theirs")]
    if row.get("expanded") and not row["n"]:
        c["short"] = [row["expanded"][k] for k in ("n", "ours", "theirs")]
    return c


def read(lg, group, detail=None):
    data = json.loads((HERE / f"confidence-{lg}.json").read_text())
    return {
        r["id"]: card(r, detail is None or r["id"] in detail)
        for r in data
        if r["group"] == group
    }


def queue(lg):
    data = json.loads((HERE / f"confidence-{lg}.json").read_text())
    return {
        r["id"]: [r["ours"], r["theirs"], r["n"]]
        for r in data
        if r["verdict"] == "likely model deficiency"
    }
