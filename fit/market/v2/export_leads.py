"""Generate the research-only payload separately from weekly roster exports."""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name, league):
    with (HERE / "no_cost" / name).open() as stream:
        return {
            (r["h"], r["claim"]): r for r in csv.DictReader(stream) if r["lg"] == league
        }


def build(league):
    rows = read("archetype_effects.csv", league)
    prev = read("results.csv", league)
    assert all(
        r["grade"] in ("Provisional", "Low") for r in (*rows.values(), *prev.values())
    ), "Review new evidence before releasing a card"
    leads = []

    def add(r, title, note, context, when, earlier=False):
        mark = r["claim"] == "market"
        value = float(r["estimate" if earlier else "effect"])
        if earlier:
            n = f"{r['n']} comparisons"
        elif r["h"] == "F":
            n = f"{int(r['years']) * 3} pick bands"
        else:
            n = f"{r['n']} observations"

        def fmt(x):
            precision = 1 if abs(x) < 1 else 0
            amount = f"{abs(x):.{precision}f}"
            return ("−" if x < 0 else "+") + (amount + " pp" if mark else "$" + amount)

        def span(a, b):
            return fmt(float(r[a])) + " to " + fmt(float(r[b]))

        leads.append(
            {
                "id": ("prior-" if earlier else "") + r["h"] + "-" + r["claim"],
                "claim": "Market value" if mark else "Winning",
                "grade": r["grade"],
                "title": title,
                "value": fmt(value),
                "unit": ("vs. similar prices" if earlier else "vs. average player")
                if mark
                else ("per swap" if earlier else "vs. average player"),
                "caveat": note,
                "detail": context,
                "period": when,
                "count": n,
                "positive": int(r["positive"]),
                "years": int(r["years"]),
                "seasons": span("lo", "hi"),
                "players": span("players_lo", "players_hi")
                if earlier
                else span("plo", "phi"),
                "recheck": "Aug 31, 2027" if mark else "Jan 31, 2027",
            }
        )

    span = "2021–25" if league == "sf" else "2019–25"
    if league == "1qb":
        r = prev["H1", "winning"]
        add(
            r,
            "When the model preferred a player",
            f"Positive in {r['positive']} of {r['years']} seasons. A different mix of players could erase the gain.",
            "At similar August prices, we chose the player our model ranked higher relative to DynastyProcess. We reconstructed prior December forecasts. The result passed the correction for multiple tests, but the player range still includes a loss.",
            span,
            True,
        )
    older = "We compared similarly priced players in August. Age was measured relative to the typical age at each position."
    add(
        prev["H3", "winning"],
        "Older players earned more right away",
        "The size of the gain depends on which players we sample. Older players also lost resale value.",
        older,
        span,
        True,
    )
    add(
        prev["H3", "market"],
        "Older players lost resale value",
        "Earlier research used these seasons. Better immediate payouts may offset part of the decline.",
        older,
        span,
        True,
    )
    for (h, claim), r in rows.items():
        if r["lead"] != "True":
            continue
        mark = claim == "market"
        if h == "A":
            title = "WRs aged 21–23 drafted in rounds 1–2"
            note = (
                "This measures one season. Young receivers may take longer to pay off."
            )
            context = "August prices for receivers aged 21–23 drafted in NFL rounds one or two. The result ran against the original prediction. We need fresh seasons before treating it as a sell signal."
            if mark:
                title = "Young receivers gained resale value"
                note = "Missing prices could erase the gain. These receivers also earned less in replay payouts."
                context = "Receivers aged 21–23 drafted in NFL rounds one or two gained ground from August to August. The result fell short after accounting for multiple tests."
        elif h == "B":
            title = "Backs aged 25–26 earned more"
            note = (
                "We studied similar age groups before. This payout gain may not repeat."
            )
            context = "Running backs aged 25–26 at the August price. The apparent advantage did not clear the correction for multiple tests."
        else:
            assert h in ["F", "G"]
            month = "November" if h == "F" else "April"
            title = f"{month} first-round picks " + (
                "rose on the board" if mark else "trailed in payouts"
            )
            if mark:
                note = "A buyer might pay less than the quoted price. Rookie payouts also lagged."
                if h == "G" and league == "1qb":
                    note = "Missing resale prices could erase the gap. Rookie payouts also lagged."
            else:
                note = "Only the rookie season counts here. The same picks gained market value."
            context = (
                (
                    "We split early, middle and late prices equally across four slots each."
                    if h == "F"
                    else "We used the quoted price for each of the 12 slots."
                )
                + " Each pick became the rookie in that slot on the first June consensus board. The same years were used in a previous pick study."
            )
            if mark:
                context += " The rookies trailed on average in payout dollars. This compares published quotes, with no verified sale."
        add(r, title, note, context, "2022–25" if h == "F" else span)
    order = [
        "prior-H1-winning",
        "prior-H3-winning",
        "prior-H3-market",
        "A-winning",
        "A-market",
        "B-winning",
        "G-winning",
        "G-market",
        "F-winning",
        "F-market",
    ]
    leads.sort(key=lambda lead: order.index(lead["id"]))
    return {
        "schema": 1,
        "league": league,
        "tradingCost": 0,
        "asof": "Dec 19, 2026",
        "leads": leads,
    }


if __name__ == "__main__":
    for lg in ("sf", "1qb"):
        path = Path(sys.argv[1]) / "dynasty" / f"research-{lg}.json"
        path.write_text(json.dumps(build(lg), ensure_ascii=False, indent=2) + "\n")
