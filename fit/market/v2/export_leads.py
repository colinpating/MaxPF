"""Publish selected historical comparisons only. No private files or fitting."""

import argparse
import csv
import json
from pathlib import Path

import confidence_cards

HERE = Path(__file__).resolve().parent


def study(name, league):
    with (HERE / name).open() as f:
        return {r["h"]: r for r in csv.DictReader(f) if r["lg"] == league}


def dollars(n):
    digits = 2 if abs(n) < 1 else 0
    return f"${abs(n):,.{digits}f} " + ("less" if n < 0 else "more" if n > 0 else "difference")


def follow_up(lg):
    """Reviewed historical investigations. Revisit with the January settlement."""
    if lg == "sf":
        return {
            "QB": (
                "In August 2021, Hurts, Allen and Burrow accounted for the miss. Without them our forecast was $17 high. "
                "The new starter rules cut the $50 shortfall to $41. "
                "A lower QB cutoff and revised payout rate gained about $1 per trade but priced 2023–24 starters $12 high on average. "
                "Check the individual job before paying extra for a second QB."
            )
        }
    return {
        "H2": (
            "Without five purchases of Derrick Henry and Davante Adams, our forecast was only $1 low. "
            "Extra credit for missed time changed one of 559 simulated choices. Check the returning player’s workload before buying."
        ),
        "younger": "Both deals came from one league in 2020. Two trades cannot tell us what to pay for youth.",
    }


def explicit(lg, report):
    """Approved aggregate fields only. Retain the original all-years accounting."""
    cards, audits = report["leads"], report["audit"]
    groups = {"G": "first", "D": "older"}
    fields = [
        "n",
        "players",
        "cost",
        "gross",
        "paid",
        "price_model",
        "halfedge",
        "marketedge",
        "trim",
        "cleanhalfedge",
        "cleanN",
        "premium",
        "output",
        "equalN",
        "epL",
        "epH",
        "edgeL",
        "edgeH",
        "calls",
        "flips",
        "dollars",
        "cross",
    ]
    with (HERE / "explicit_history.csv").open() as f:
        hist = {row["key"]: row for row in csv.DictReader(f) if row["lg"] == lg}

    with (HERE / "explicit_directions.csv").open() as f:
        directions = {row["key"]: row for row in csv.DictReader(f) if row["lg"] == lg}

    def select(key, columns):
        return {
            k: round(float(hist[key][k])) if hist[key][k] else None for k in columns
        }

    checks = {}
    for card in cards:
        code = card["id"]
        key = groups.get(code, code)
        checks[code] = select(key, fields)
        direction = directions["veteranVsOthers" if code == "depth" else key]
        checks[code].update(
            {
                "direct" + k: round(float(direction[k]))
                for k in [
                    "players",
                    "calls",
                    "dollars",
                    "screen",
                    "cleanN",
                    "delete3",
                    "cross",
                ]
            }
        )
        checks[code]["winPct"] = round(100 * float(direction["win"]))
        assert checks[code]["n"] == audits[code]["n"]
        assert abs(float(hist[key]["paid"]) - audits[code]["earned"]) < 0.02

    return {
        "schema": 1,
        "league": lg,
        "asof": report["asof"],
        "settlement": "half-model-half-market",
        "last": 2021,
        "first": 2021 if lg == "sf" else 2019,
        "groups": checks,
        "wr": {
            k: select(k, ["n", "players", "priceBias", "modelBias", "halfedge", "trim", "trimOne", "epL", "epH", "price_model", "paid", "cost"])
            for k in ("WR1", "WR13", "WR25", "WR49", "early", "est", "toRB")
        },
    }


def build(lg):
    if lg not in ("sf", "1qb"):
        raise ValueError(lg)
    sf = lg == "sf"
    market = study("lifetime_results.csv", lg)
    rows = study("model_close/lifetime_results.csv", lg)
    checks = study("model_close/lifetime_checks.csv", lg)
    pos = json.loads((HERE / f"positional-{lg}.json").read_text())
    assert pos["asOf"] == "2026-12-18"
    gap = pos["today"][f"ktc-{pos['players']}"]["live"]
    deals = json.loads((HERE / f"trades-{lg}.json").read_text())["types"]
    cards = []
    evidence = confidence_cards.read(
        lg, "purchase", {"depth", "D", "TE"} if sf else {"depth", "G", "QB", "swap"}
    )

    def add(code, direction, title, why, now, later, caution, context):
        r = rows[code]
        assert r["eligible"] == "True" and r["grade"] == "Provisional"
        assert float(r["net"]) * direction > 0 and float(r["real"]) * direction > 0
        fields = [
            "net",
            "real",
            "terminal",
            "prizes",
            "premium",
            "costa",
            "costb",
            "grossa",
            "grossb",
            "pera",
            "perb",
            "rate",
            "sharea",
            "shareb",
            "tight",
            "redraw",
            "holm",
        ]
        vals = {k: float(r[k]) for k in fields}
        assert abs(vals["net"] - vals["real"] - vals["terminal"]) < 0.001
        cards.append(
            {
                "id": code,
                "grade": evidence[code]["grade"],
                "title": title,
                "why": why,
                "now": now,
                "later": later,
                "caution": caution,
                "context": context,
                **vals,
                "season": [float(r["lo"]), float(r["hi"])],
                "player": [float(r["plo"]), float(r["phi"])],
                "cashRange": [float(r["realLo"]), float(r["realHi"])],
                "marketNet": float(market[code]["net"]),
                "trim": float(checks[code]["trim3"]),
                "start": int(r["start"]),
                "end": int(r["end"]),
                "month": "April" if code == "G" else "August",
                "n": int(r["buyers"]),
                "pairs": int(r["n"]),
                "years": int(r["years"]),
                "positive": int(r["positive"]),
            }
        )

    def trades(code, description):
        d = deals[code]
        return f"{d['n']} actual trades · {dollars(d['margin'])} for {description} including our estimate of remaining value."

    def position(k):
        label = {
            "QB": "quarterbacks",
            "RB": "running backs",
            "TE": "tight ends",
            "PICK": "draft picks",
        }[k]
        return f"Dec 18 position prices · the model valued {label} at {dollars(gap['perTeam'][k])} per team than KTC."

    add(
        "depth",
        -1,
        "Receivers outside the top 12 beat their cost but trailed similar buys by $32."
        if sf
        else "In Die Nasty, every receiver tier trailed similarly priced players on average.",
        "We ranked receivers by August price. Paying for a breakout before the targets arrive can leave you short on points.",
        "Ask a WR-needy team about a starter. Check both lineups.",
        "Keep the receiver if you see a clear path to leading his team in targets.",
        (
            "In 2021 the market priced these receivers below what they earned. Their alternatives earned even more."
            if sf
            else "Both prices ran high after removing risky cases."
        ),
        [
            f"Dec 18 position prices · Desk valued WR13 and lower at {dollars(gap['depth']['WR'])} per team than KTC and the top 12 at {dollars(gap['top12']['WR'])}.",
            trades("rb", "the manager getting the back"),
        ],
    )
    if sf:
        add(
            "D",
            -1,
            "Quarterbacks aged 30 or older returned $154 less than similarly priced players.",
            "A scarce starter can lose his job sooner than his price suggests. A team down to one starter may still pay for immediate starts.",
            "Pay for a second starter if you need one, but check his job security.",
            "Avoid paying for several seasons when only one looks secure.",
            "Both prices ran high for the 2021 group. Our forecast missed by more.",
            [
                trades("qb", "the side getting a QB of any age"),
                "Those deals included packages and all ages. Protect your second starting QB.",
            ],
        )
        add(
            "TE",
            1,
            "Three standouts drove a $105 advantage for tight ends.",
            "Here a tight end earns a full point per catch while other receivers earn half. The market board uses standard scoring.",
            "Look for a tight end who already earns steady targets.",
            "Check the route to a starting job before paying for the scoring bonus.",
            "McBride and Kittle helped the estimate. Both prices ran low.",
            [position("TE"), trades("te", "the tight end side in premium leagues")],
        )
    else:
        add(
            "G",
            1,
            "April firsts returned $194 more than similarly priced players.",
            "We used the rookie ranked at that slot in June.",
            "Ask for an established starter before giving up a first.",
            "Keep the pick if you can wait for the rookie to develop.",
            "Much of the gain in the longer study depended on our August estimate.",
            [
                f"Following actual rookie selections in the {int(rows['G']['draftYears'])} available draft years instead gave {dollars(float(rows['G']['draft']))} per pick.",
                position("PICK"),
                trades("picks", "the manager getting picks"),
            ],
        )
        add(
            "QB",
            1,
            "Quarterbacks returned $225 more than similarly priced players.",
            "A difference at one starting spot can last for years. Allen, Jackson and Mahomes accounted for much of the gain.",
            "Pay up only for an upgrade to your starter.",
            "Look for a secure job and rushing upside. A backup may add little.",
            "Removing three standout quarterbacks cut the advantage by more than half.",
            [
                position("QB"),
                "Today’s position gap is small. Check the price of the individual starter.",
            ],
        )
        add(
            "swap",
            1,
            "Running backs returned $132 more than similarly priced receivers.",
            "Backs earned more through 2025 and our model also gave them more value left. Workloads can change quickly.",
            "Check a goal-line back if you can spare a starting receiver.",
            "Be wary of a short window. A committee can erase the advantage.",
            "Just nine actual trades matched. A straight swap may be hard to find.",
            [position("RB"), trades("rb", "the manager getting the back")],
        )
    return {
        "schema": 2,
        "residual": "model",
        "league": lg,
        "tradingCost": 0,
        "asof": "Dec 22, 2026",
        "basis": "lifetime",
        "exit": "2026-08-28",
        "discount": 0.08,
        "leads": cards,
        "audit": evidence,
        "review": confidence_cards.queue(lg),
        "reviewNotes": follow_up(lg),
        "close": [
            {
                "id": code,
                "label": label,
                "net": float(rows[code]["net"]),
                "marketNet": float(market[code]["net"]),
                "reason": reason,
            }
            for code, label, reason in [
                (
                    "H1",
                    "Model vs market",
                    (
                        "Other players earned more, but the comparison could go either way."
                        if sf
                        else "The result changes with the forecast used."
                    ),
                ),
                (
                    "B",
                    "RBs aged 25–26",
                    "Players varied widely. Market estimates reverse the result.",
                ),
                (
                    "A",
                    "WRs 21–23, rounds 1–2",
                    "Other players earned more, but the comparison could go either way.",
                ),
                (
                    "F",
                    "November firsts",
                    "Only four classes. Most of the gain is estimated.",
                ),
            ]
        ],
        "positions": {
            "date": pos["asOf"],
            "gaps": gap["perTeam"],
            "published": pos["published"]["live"]["perTeam"],
        },
        "deals": [
            {
                "type": k,
                "grade": info["grade"],
                **{
                    field: info[field]
                    for field in (
                        "margin",
                        "n",
                        "season95",
                        "rawMargin",
                        "cash",
                        "market",
                    )
                },
            }
            # Common manager decisions, selected independently of observed returns.
            for k in ("consolidation", "contender", "picks")
            for info in [deals[k]]
            if info["n"] and not info["small"]
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for lg in ("sf", "1qb"):
        report = build(lg)
        for name, doc in [("research", report), ("mature", explicit(lg, report))]:
            path = HERE / f"{name}-{lg}.json"
            text = (
                json.dumps(
                    doc, ensure_ascii=False, allow_nan=False, separators=(",", ":")
                )
                + "\n"
            )
            if not args.check:
                path.write_text(text)
            if path.read_text() != text:
                raise SystemExit("Stale " + path.name)
