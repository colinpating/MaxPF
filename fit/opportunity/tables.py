"""Write aggregate tables only. No source projections or player identifiers."""

from pathlib import Path
import pandas as pd
from build import OUT
from evaluate import ARMS


def report():
    lines = [
        "# Matched forecasts by season",
        "",
        "Every cell gives RMSE and signed bias in parentheses. Positive bias means overprediction. L is live, C is components alone and A adds components to live. The three positions pooled exclude QBs. SF uses 1.25 points per TE reception in year one and 1.00 thereafter. 1QB uses half PPR. See [method and limits](README.md).",
        "",
    ]

    def heading(title, note, arms=ARMS):
        lines.extend(
            [
                "## " + title,
                "",
                note,
                "",
                "| League | Pos | Base | N | "
                + " | ".join(
                    {
                        "live": "L",
                        "solo": "C",
                        "added": "A",
                        "expert": "External",
                        "common": "External × live games",
                    }[k]
                    for k in arms
                )
                + " |",
                "|---|---|---:|---:|" + "---:|" * len(arms),
            ]
        )

    def display(d, arms=ARMS):
        for r in d.sort_values(["league", "pos", "base"], ascending=[False, True, True]).to_dict("records"):
            row = [r["league"].upper(), r["pos"], str(r["base"] or "Pooled"), str(r["n"])]
            for k in arms:
                row.append(f"{r[k]:.3f} ({r[k+'_bias']:+.3f})")
            lines.append("| " + " | ".join(row) + " |")
        lines.append("")

    d = pd.read_csv(OUT / "primary.csv")
    for metric, label, note in [
        (
            "PAR/g",
            "Next season · PAR per game",
            "N counts player forecasts with an appearance. Each game has equal weight.",
        ),
        (
            "PAR",
            "Next season · total PAR",
            "Season scoring proxy for lineup contribution. Nonappearances score zero.",
        ),
        (
            "trade",
            "Redux · value points",
            "The five-season method has four, three, two and one observed years respectively. Future seasons are unscored.",
        ),
        ("cumPAR", "Discounted PAR", "Same windows and 8% discount as Redux, before the title conversion."),
    ]:
        heading(label, note)
        display(d[d.metric == metric])
    heading(
        "Established players · next-season PAR",
        "Third season or later. The original lineup rows and scoring procedure were unavailable. These are total PAR errors.",
    )
    e = pd.read_csv(OUT / "established.csv")
    display(e[e.metric == "PAR"])
    c = pd.read_csv(OUT / "combined.csv")
    lines.extend(
        [
            "## Uncertainty in RMSE changes",
            "",
            "Each interval is the paired 95% percentile range of new minus live. Each bootstrap holds the fitted predictions fixed. Four years give a coarse view, especially for overlapping trade windows.",
            "",
            "| Metric | League | Pos | C by base | A by base | C by player | A by player |",
            "|---|---|---|---:|---:|---:|---:|",
        ]
    )
    for r in c[c.metric != "cumPAR"].to_dict("records"):
        cols = [r["metric"], r["league"].upper(), r["pos"]]
        for block in ("t", "player_id"):
            for k in ARMS[1:]:
                m = k + "_" + block
                cols.append(f"{r[m+'_lo']:+.4f} to {r[m+'_hi']:+.4f}")
        lines.append("| " + " | ".join(cols) + " |")
    lines.append("")
    for filename, title, note in [
        (
            "established",
            "Third NFL season or later",
            "Matched players in season three or later at the forecast cutoff.",
        ),
        (
            "rolling",
            "Dated decay",
            "Same selected configurations with MaxPF decay fitted on earlier seasons.",
        ),
        (
            "dated",
            "Dated decay and selection",
            "Repeat early selection under dated decay, then repeat confirmation.",
        ),
        (
            "full",
            "Complete five-season history",
            "2016–20 bases. Development overlaps these years. Descriptive only.",
        ),
    ]:
        heading(title + " · Redux", note)
        frame = pd.read_csv(OUT / f"{filename}.csv")
        display(frame[(frame.metric == "trade") & ((frame.base == 0) | (filename == "full"))])
    for filename, title in [("benchmark", "FF Today"), ("consensus", "FantasyPros")]:
        arms = ARMS + ["expert", "common"]
        heading(
            title + " · next-season PAR",
            "Benchmark projections have the benefit of offseason information. Base 2021 corresponds to the 2022 season, etc. External uses 16 games. The last column uses each player's predicted number of games. The two sources cover different players.",
            arms,
        )
        display(pd.read_csv(OUT / f"{filename}.csv"), arms)
    return "\n".join(lines)


if __name__ == "__main__":
    Path(__file__).with_name("results.md").write_text(report())
