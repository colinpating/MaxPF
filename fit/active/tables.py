"""Allowlisted aggregate reporting only. Keep private cohorts in scratch."""

import os
from pathlib import Path

import pandas as pd

O = Path(os.environ["O"])
NAMES = ["live", "raw", "pay", "clean"]
KEYS = ["raw", "pay", "clean", "clean_raw", "clean_pay"]


def interval(a, k, stem=""):
    l = a.get(stem + "lo_" + k)
    if pd.isna(l):
        return ""
    return f"[{l:+.4f}, {a[stem + 'hi_' + k]:+.4f}]"


def table(names):
    print("|" + "|".join(names) + "|")
    print("|" + "|".join(["---"] * len(names)) + "|")


def put(cols):
    print("|" + "|".join(map(str, cols)) + "|")


def rates():
    print("# Historical replay comparisons\n")
    print(
        "Observed is the equal-history mean. P10 to P90 uses the actual starter scores for league shape and projected starts on the same real rosters for incremental values. Brackets show the paired 95% interval for each simulator minus its real reference. One and ten denote a boost in one team-week, normalized per point. Title units are percentage points. PAR uses the earlier payout thresholds, fixed across arms.\n"
    )
    d = pd.read_csv(O / "validation.csv")
    for lg, a in d.groupby("fmt", sort=False):
        print(f"## {lg}\n")
        table(
            [
                "Metric",
                "Observed",
                "P10 to P90",
                "Real projected",
                "Snake",
                "Snake difference",
                "Clean",
                "Clean difference",
            ]
        )
        for _, r in a.iterrows():
            q = r.managers if pd.notna(r.managers) else r.projected
            put(
                [
                    r.metric,
                    f"{q:.4f}",
                    f"{r.p10:.4f} to {r.p90:.4f}",
                    f"{r.projected:.4f}",
                    f"{r.snake:.4f}",
                    f"[{r.snake_lo:+.4f}, {r.snake_hi:+.4f}]",
                    f"{r.clean:.4f}",
                    f"[{r.clean_lo:+.4f}, {r.clean_hi:+.4f}]",
                ]
            )
        print()

    print("## Colin’s skill rules on validation rosters\n")
    table(["Format", "Metric", "Projected real", "Snake", "Clean", "Clean minus real"])
    for r in pd.read_csv(O / "transfer.csv").itertuples():
        put(
            [
                r.fmt,
                r.metric,
                *[f"{k:.4f}" for k in [r.projected, r.snake, r.clean]],
                f"[{r.clean_lo:+.4f}, {r.clean_hi:+.4f}]",
            ]
        )
    print()
    print("## Prediction on actual weekly rosters\n")
    print(
        "Compare each simulation’s player-season marginal value with the same player on the observed rosters, selecting by projection on the actual schedule. Mean squared error and bias are averaged within a history, then across histories. The interval resamples histories before taking square roots. Cash is dollars, title is percentage points.\n"
    )
    d = pd.read_csv(O / "match.csv")
    table(
        [
            "League",
            "Unit",
            "Histories",
            "Snake RMSE",
            "Clean RMSE",
            "Snake bias",
            "Clean bias",
            "Paired RMSE change",
        ]
    )
    for r in d.itertuples():
        put(
            [
                r.format,
                r.unit,
                r.n,
                *[f"{v:.4f}" for v in [r.old, r.new, r.biasold, r.biasnew]],
                f"[{r.lo:+.4f}, {r.hi:+.4f}]",
            ]
        )
    print()


def report(d, player=False):
    prefix = "player" if player else ""
    table(
        [
            "Outcome",
            "n",
            *NAMES,
            "Raw − live",
            "Pay − live",
            "Clean − live",
            "Clean − raw",
            "Clean − pay",
        ]
    )
    for _, a in d.iterrows():
        if player and not interval(a, "clean", prefix):
            continue

        def cell(k, a=a):
            v = a[k]
            b = a.get("bias_" + k)
            return f"{v:.4f}" + (f" ({b:+.4f})" if pd.notna(b) else "")

        put(
            [
                a.test,
                int(a.n),
                *[cell(k) for k in NAMES],
                *[interval(a, k, prefix) for k in KEYS],
            ]
        )
    print()


def prices():
    print("## Price tests\n")
    print(
        "Order is started levels, original league title, original payout, cleaned payout. Cells show RMSE and signed forecast minus outcome in parentheses. Fairness shows correct fraction and signed difference error. First and four are mean returns per pick. Higher is better for accuracy and return. Endpoints are paired 95% ranges. Direct covers 2016–25. Year labels for veterans indicate the first base of an era.\n"
    )
    for lg in ["sf", "1qb"]:
        print(f"### {lg}\n")
        for label, f in [("Veterans", "base"), ("Independent payout draws", "8000")]:
            d = pd.read_csv(O / f"scores_{f}.csv")
            d = d[d.lg == lg]
            if f != "base":
                d = d[d.test.str.endswith("all")]
            print(label + "\n")
            report(d)
        d = pd.read_csv(O / f"joint_{lg}.csv")
        print("Outer classes, whole-class intervals\n")
        report(d[~d.test.str.isnumeric()])
        print("Same experiment, secondary within-round player intervals\n")
        report(d, True)
        a = pd.read_csv(O / "dated.csv")
        print("Rolling thresholds, including direct fit\n")
        report(a[a.lg == lg])

    print("### Exact whole-class close trades by peer selection\n")
    print(
        "Mean is the prespecified set. The other rows vary which prices choose the peers. All intervals compare clean against live.\n"
    )
    table(["League", "Selection", *NAMES, "Exact change"])
    for r in pd.read_csv(O / "exact.csv").itertuples():
        put(
            [
                r.lg,
                r.selection,
                *[f"{getattr(r, k):.5f}" for k in NAMES],
                f"[{r.low:+.5f}, {r.high:+.5f}]",
            ]
        )

    print("\n### Secondary forward-only close trades\n")
    print(
        "All rows hold forecasts fixed. Base and redraw each have 150 deals, combined averages both outcome tables, precision uses 600 additional SF deals. The last five columns are changes by rookie class. All entries are fractions.\n"
    )
    d = pd.read_csv(O / "sensitivity.csv", dtype={"tag": str})
    tags = {
        "base": "base",
        "8000": "redraw",
        "combined": "combined",
        "16000": "precision",
    }
    years = [str(y) for y in range(2017, 2022)]
    table(["League", "Draws", "Peers", "n", "Live", "Clean", "Difference", *years])
    for _, r in d.iterrows():
        if r.selection not in ["live", "clean", "mean"]:
            continue
        put(
            [
                r.lg,
                tags[r.tag],
                r.selection,
                r.n,
                f"{r.live:.5f}",
                f"{r.clean:.5f}",
                f"[{r.lo:+.5f}, {r.hi:+.5f}]",
                *[f"{r[y]:+.5f}" for y in years],
            ]
        )


if __name__ == "__main__":
    rates()
    prices()
