"""Pair tested outcomes by subject. No raw archive is needed to refresh the copy."""

import argparse
import csv
import json
from math import isclose
from pathlib import Path
from statistics import fmean

from inference import whole

HERE = Path(__file__).resolve().parent


def read(name, league):
    with (HERE / "no_cost" / name).open() as stream:
        return {
            (r["h"], r["claim"]): r for r in csv.DictReader(stream) if r["lg"] == league
        }


def evidence(row):
    pair = row["h"].startswith("H")
    prefix = "players_" if pair else "p"
    return {
        "grade": row["grade"],
        "n": int(row["n"]),
        "positive": int(row["positive"]),
        "years": int(row["years"]),
        "value": float(row["estimate" if pair else "effect"]),
        "seasons": [float(row["lo"]), float(row["hi"])],
        "players": [float(row[prefix + "lo"]), float(row[prefix + "hi"])],
        "sides": [
            float(row[k])
            for k in (("buy", "give") if pair else ("absolute", "average"))
        ],
        "context": row.get("lead") == "False"
        or (row["h"], row["claim"]) == ("H1", "market"),
    }


def build(league):
    if league not in ("sf", "1qb"):
        raise ValueError(league)
    rows = read("archetype_effects.csv", league) | read("results.csv", league)
    assert all(r["grade"] in ("Provisional", "Low") for r in rows.values()), (
        "Review new evidence before release"
    )
    annual = json.loads((HERE / "no_cost" / "lead_years.json").read_text())
    span = "2021–25" if league == "sf" else "2019–25"

    def line(h):
        years = sorted(
            [r for r in annual if (r["lg"], r["h"]) == (league, h)],
            key=lambda r: r["year"],
        )
        start = 2022 if h == "F" else int(span[:4])
        assert [r["year"] for r in years] == list(range(start, 2026))
        cash, mark = [evidence(rows[h, k]) for k in ("winning", "market")]
        for item, field, n in [(cash, "payout", "n"), (mark, "pct", "marks")]:
            assert len(years) == item["years"] and sum(r[n] for r in years) == item["n"]
            assert item["positive"] == sum(r[field] > 0 for r in years)
            assert isclose(fmean(r[field] for r in years), item["value"], abs_tol=1e-5)
        resale = [r["resale"] for r in years]
        delta = fmean(resale)
        assert (
            delta * mark["value"] > 0
        )  # review wording if converting quotes changes direction
        joint = fmean(r["joint"] for r in years)
        net = cash["value"] + delta
        assert joint * net > 0 or max(abs(joint), abs(net)) < 1
        return {
            "id": h,
            "month": {"F": "November", "G": "April"}.get(h, "August"),
            "period": "2021–24" if h == "F" else span,
            "payout": cash,
            "market": mark,
            "resale": round(delta, 8),
            "range": [round(x, 6) for x in whole(resale)],
            "net": round(net, 8),
            "common": sum(r["common"] for r in years),
            "joint": round(joint, 6),
        }

    leads = []

    def add(key, title, meaning, detail, *codes):
        leads.append(
            {
                "id": key,
                "title": title,
                "meaning": meaning,
                "detail": detail,
                "lines": [line(h) for h in codes],
            }
        )

    add(
        "older",
        "At similar August prices, older players paid out more that NFL season but lost more trade value over a year.",
        "Contending? Check that the veteran still starts. Rebuilding? The younger player held value better."
        if league == "sf"
        else "The two differences nearly cancel. Choose the veteran for points now or the younger player for resale.",
        "We measured age against the typical age at each position. Players could play different positions. Changing the mix of players could erase the payout advantage.",
        "H3",
    )
    if league == "1qb":
        add(
            "model",
            "At similar August prices, the better bargain by our rankings paid out more that NFL season.",
            "Contending? Check for injuries and lost starting jobs since our December rankings. The resale gain is uncertain.",
            "We compared returning players by how far our previous December ranking moved them up relative to August market ranks. Even a smaller downgrade counted. Payouts favored that side in all seven seasons, but a different mix of players could erase the gain. Resale is uncertain.",
            "H1",
        )
    add(
        "receivers",
        "For their August price, receivers aged 21–23 drafted in rounds 1–2 paid out less than the market that season.",
        "A rebuilder can wait for a breakout. One season is too short to call these receivers bad buys.",
        "These are NFL draft rounds. Some receivers had already played in the NFL. Buyers may pay for a larger role before the targets arrive. The payout result went against our prediction. Missing prices could change the resale result.",
        "A",
    )
    add(
        "backs",
        "For their August price, running backs aged 25–26 paid out more than the market that season.",
        "A contender can use a back who still gets the carries. Don’t count on selling him for the same price.",
        "Age concerns may lower the asking price while a starter still has the workload. We have studied similar ages before. The original percentage range allows a gain or a loss.",
        "B",
    )
    add(
        "firsts",
        "For their price, first-round picks trailed the market in rookie payouts but gained more trade value over a year.",
        "A contender may need help sooner. We tracked each rookie for one season, so this can’t tell you when to sell a pick.",
        "We followed each slot to the rookie ranked there on the first June consensus list. November used three prices for 12 slots, April one per slot. November resale falls during the rookie season, April resale after it. We count full rookie payouts for both. The samples share draft classes, so don’t use them to choose a month.",
        "G",
        "F",
    )
    return {
        "schema": 1,
        "league": league,
        "tradingCost": 0,
        "asof": "Dec 19, 2026",
        "leads": leads,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for lg in ("sf", "1qb"):
        path = HERE / f"research-{lg}.json"
        text = (
            json.dumps(
                build(lg), ensure_ascii=False, separators=(",", ":"), allow_nan=False
            )
            + "\n"
        )
        if not args.check:
            path.write_text(text)
        if path.read_text() != text:
            raise SystemExit(f"Stale {path.name}")
