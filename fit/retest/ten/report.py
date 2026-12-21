"""Produce the comparison tables from anonymized aggregates and named NFL examples."""

from pathlib import Path
import pandas as pd

D = Path(__file__).resolve().parent
arms = {
    "A02": ("checks", "roleRB", "Medical return with recent role"),
    "A03": ("lineup", "A03", "Displaced starter, split by prize and phase"),
    "A08": ("direction", "guarded", "QB job paths with performance guard"),
    "A13": ("direction", "cameos", "Actual short cameo and retained job"),
    "A14": ("checks", "fadeRB", "Young back investment with fade"),
    "A24": ("market", "A24", "Dated consensus check"),
    "A31": ("checks", "news", "Season close on the same dollar scale"),
    "A42": ("durable", "supported", "Extra tail credit conditional on staying power"),
    "A60": ("lineup", "A60", "Separate upside and bust slopes"),
    "A83": ("swaps", "modernA83", "Matched August RB vs WR, rolling fit"),
}


def table(frame):
    return (
        "| "
        + " | ".join(frame.columns)
        + " |\n|"
        + "|".join(["---"] * len(frame.columns))
        + "|\n"
        + "\n".join("| " + " | ".join(row) + " |" for row in frame.astype(str).values)
        + "\n"
    )


def pair(z, key, m=1):
    return f'{m*z[key+"0"]:.3f} → {m*z[key+"1"]:.3f}'


def bounds(x, y):
    return f"[{x:+.3f}, {y:+.3f}]"


def render():
    rows = []
    ex = []
    deletions = []
    prices = []
    for k, (file, code, headline) in arms.items():
        data = pd.read_csv(D / (file + ".csv"))
        g = data[data.id == code]
        assert set(g.lg) == {"sf", "1qb"} and len(g) == 2
        for r in g.to_dict("records"):
            label = k + " " + r["lg"].upper()
            rows.append(
                [
                    label,
                    int(r["n"]),
                    int(r["matched"]),
                    int(r["pairs"]),
                    int(r["flips"]),
                    f"{r['gain']:+.3f}",
                    bounds(r["lo"], r["hi"]),
                    bounds(r["plo"], r["phi"]),
                    f"{r['mde']:.3f}",
                    "clears" if r["lo"] > -1 else "open" if r["hi"] >= -1 else "harm",
                ]
            )
            prices.append(
                [
                    label,
                    pair(r, "rmse"),
                    bounds(r["baseerrorlo"], r["baseerrorhi"]),
                    pair(r, "bias"),
                    pair(r, "slope"),
                    pair(r, "cover", 100),
                    pair(r, "width"),
                    pair(r, "interval"),
                ]
            )
            deletions.append(
                [
                    label,
                    f"{r['paid']:+.3f}",
                    f"{int(r['positive'])}/{int(r['years'])}",
                    bounds(r["dropYearLow"], r["dropYearHigh"]),
                    r["driver"],
                    f"{r['without']:+.3f}",
                    bounds(r["dropPlayerLow"], r["dropPlayerHigh"]),
                    f"[years]({file}-years.csv)",
                ]
            )
        people = pd.read_csv(D / (file + "-examples.csv"))
        people = people[people.id == code]
        assert len(people) == 5
        ex.append(f"### {k} · {headline}\n\n[{code} in {file}.csv]({file}.csv)\n")
        examples = []
        for r in people.to_dict("records"):
            examples.append(
                [r["name"], r["t"]]
                + [
                    f"{r['old_'+l]:.2f} → {r['new_'+l]:.2f} ({r['truth_'+l]:.2f})"
                    for l in ["sf", "1qb"]
                ]
            )
        ex.append(
            table(
                pd.DataFrame(
                    examples,
                    columns=[
                        "Player",
                        "Origin",
                        "SF old → new (settled)",
                        "1QB old → new (settled)",
                    ],
                )
            )
        )
    return "\n".join(
        [
            "# Ten side-by-side research quotes",
            "",
            "December 21 · See [results](RESULTS.md) for the verdicts, the earlier specification for each and which refinements followed inspection. All numbers below are descriptive reruns. Read the original and refined variants together.",
            "",
            "## Dollars per matched decision",
            "",
            "N counts player snapshots. Matched excludes snapshots without a qualifying alternative. Both 95% ranges carry unchanged calls at zero. Changed includes a change to or from a tie. The −$1 screen uses the lower block endpoint. MDE is an approximate detectable effect in dollars, unstable with so few years.",
            "",
            table(
                pd.DataFrame(
                    rows,
                    columns=[
                        "Test",
                        "N",
                        "Matched",
                        "Pairs",
                        "Changed",
                        "Gain",
                        "Year 95%",
                        "Player 95%",
                        "MDE",
                        "−$1",
                    ],
                )
            ),
            "## Forecasts on all eligible snapshots",
            "",
            "Dollar RMSE, its paired change from incumbent by year, signed bias (quote minus settlement), slope, 80% coverage in percent, mean full width and interval score. Lower interval scores are better. Coverage is reconstructed from other evaluation years and is not a live confidence guarantee.",
            "",
            table(
                pd.DataFrame(
                    prices,
                    columns=[
                        "Test",
                        "RMSE",
                        "Δ RMSE 95%",
                        "Bias",
                        "Slope",
                        "Coverage %",
                        "Width",
                        "Interval score",
                    ],
                )
            ),
            "## What drives the results?",
            "",
            "Earned drops the closing balance. Year and player deletion columns span all remaining estimates, not confidence intervals. The named player moves the estimate most in either direction when deleted from both sides. Each years file gives every omission by rule and league.",
            "",
            table(
                pd.DataFrame(
                    deletions,
                    columns=[
                        "Test",
                        "Earned",
                        "Years positive",
                        "Drop year",
                        "Largest influence",
                        "Without",
                        "Drop player",
                        "Detail",
                    ],
                )
            ),
            "## Five examples per change",
            "",
            "Largest combined absolute changes among players in both formats, one origin per person. Observed settlements can be negative when the replacement lineup would have done better. A83 shows the RB decision quote at the August match, not a universal roster price.",
            "",
            *ex,
        ]
    )


if __name__ == "__main__":
    (D / "TABLES.md").write_text(render())
