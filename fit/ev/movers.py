"""Compare two Redux releases at full precision with the Desk's actual recommendations."""

import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd


def run(old, new):
    lines = [
        "# Week 15 release review",
        "",
        "Undiscounted annual exports summed with an 8% annual discount and $37 per unit. Dollar changes use unrounded prices. Only 62 early-career backs move in each league. All draft picks keep their prices.",
        "",
    ]
    for i, lg in enumerate(["sf", "1qb"]):
        suffix = "" if not i else "_1qb"
        price = []
        for root in [old, new]:
            frame = pd.read_csv(root / f"dynasty_title{suffix}.csv").set_index(
                "player_id"
            )
            cols = frame.filter(regex=r"^t20").columns
            price.append(
                (frame[cols] @ (37 * 1.08 ** -np.arange(5))).rename(
                    "after" if root == new else "before"
                )
            )
        v = pd.concat(price, axis=1).join(frame[["pos", "name", "method"]])
        v["change"] = v.after - v.before
        assert v[["before", "after"]].notna().all().all()
        assert v[v.change.abs() > 1e-6].pos.eq("RB").all()
        lines += ["## " + ("Die Nasty" if i else "Super Dynasty"), ""]
        plans = []
        for root in [old, new]:
            doc = json.loads((root / "roster_titles.json").read_text())["leagues"][i]
            assert doc["key"] == lg
            plan = json.loads((root / "desk" / f"trades-{lg}.json").read_text())["plan"]
            p = doc["players"]
            offers = ", ".join(
                f"{p[x['out']]['n']} for {p[x['into']]['n']} ({x['net']:+.2f})"
                for x in plan["offers"]
            )
            total, rank = plan["portfolio"]["total"]
            plans.append(
                f"{'Before' if root == old else 'After'} · roster ${total:.2f}, #{rank}, lineup ranks {plan['ranks']}. Finder offers and net dollars to Colin — {offers}."
            )
        lines += [plans[0], "", plans[1], ""]
        lines += [
            "### Largest 25 moves",
            "",
            "| Player | Before | After | Change |",
            "|---|---:|---:|---:|",
        ]
        for r in v.loc[v.change.abs().nlargest(25).index].itertuples():
            lines.append(
                f"| {r.name} | {r.before:.2f} | {r.after:.2f} | {r.change:+.2f} |"
            )
        lines += [
            "",
            "### Colin’s entire roster",
            "",
            "Full annual prices for NFL players. Unchanged draft rights use the displayed total. Roster totals above use the Desk’s rounded annual quotes.",
            "",
            "| Asset | Before | After | Change |",
            "|---|---:|---:|---:|",
        ]
        prev = json.loads((old / "roster_titles.json").read_text())["leagues"][i]
        for asset in p:
            if asset["o"] != doc["me"]:
                continue
            k = asset["n"]
            match = v[(v.name == k) & (v.pos == asset["p"]) & v.method.eq("one")]
            if len(match) == 1:
                a, b = match[["before", "after"]].iloc[0]
            else:
                prior = next(
                    r
                    for r in prev["players"]
                    if r["n"] == k and r["p"] == asset["p"] and r["o"] == asset["o"]
                )
                a, b = [37 * (r.get("t5") or 0) for r in [prior, asset]]
            lines.append(f"| {k} | {a:.2f} | {b:.2f} | {b - a:+.2f} |")
        lines.append("")
    Path(__file__).with_name("MOVERS.md").write_text("\n".join(lines).rstrip() + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
