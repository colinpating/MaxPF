"""Aggregate reports. No player rows, rosters or draft orders leave scratch."""

import os
import sys
from pathlib import Path

import pandas as pd

root = Path(os.environ["PAYOUT_OUT"])


def read(f):
    return pd.read_csv(root / (f + ".csv"))


def table(labels, rows):
    print("|" + "|".join(labels) + "|")
    print("|" + "|".join("---" for _ in labels) + "|")
    for r in rows:
        assert len(r) == len(labels)
        print("|" + "|".join(str(x) for x in r) + "|")
    print()


def interval(a, b):
    return f"[{a:+.5f}, {b:+.5f}]"


def compare(df):
    def lines():
        for _, r in df.iterrows():
            yield [
                r.lg,
                r.test,
                int(r.n),
                *[
                    f"{r[key]:.4f} ({r['bias_' + key]:+.4f})"
                    for key in ["live", "raw", "pay"]
                ],
                interval(r.lo_pay, r.hi_pay)
                if r.lg != "sf" or r.test not in ("exact all", "mix all")
                else "—",
                interval(r.low, r.high)
                if r.lg != "sf" or r.test not in ("exact all", "mix all")
                else "—",
            ]

    table(
        ["League", "Test", "n", "Started", "Title", "Payout", "vs started", "vs title"],
        lines(),
    )


def classes(folder):
    rows = []
    for lg in ["sf", "1qb"]:
        b = read(folder + "paired_" + lg)
        rows.append(b.assign(lg=lg))
    df = pd.concat(rows)

    def lines():
        for _, r in df.iterrows():
            if r.test.isdigit() and len(r.test) == 4:
                continue
            vals = []
            for key in ("live", "raw", "pay"):
                v = f"{r[key]:.5f}"
                if pd.notna(r.get("bias_" + key)):
                    v += f" ({r['bias_' + key]:+.3f})"
                vals.append(v)
            yield [
                r.lg,
                r.test,
                int(r.n),
                *vals,
                interval(r.lo_pay, r.hi_pay),
                interval(r.raw_lo_pay, r.raw_hi_pay),
            ]

    table(
        ["League", "Test", "n", "Started", "Title", "Payout", "vs started", "vs title"],
        lines(),
    )
    print(
        "Supplementary 95% player ranges within draft-round groups. The draft study resamples player return contributions with the opponent draws fixed.\n"
    )
    table(
        ["League", "Test", "vs started", "vs title"],
        (
            [
                r.lg,
                r.test,
                interval(r.playerlo_pay, r.playerhi_pay),
                interval(r.raw_playerlo_pay, r.raw_playerhi_pay),
            ]
            for r in df.itertuples()
            if pd.notna(r.playerlo_pay)
        ),
    )
    if not folder:
        print("Individual class RMSE and signed bias.\n")
        table(
            ["League", "Year", "n", "Started", "Title", "Payout"],
            (
                [
                    r.lg,
                    r.test,
                    int(r.n),
                    *[
                        f"{r[key]:.4f} ({r['bias_' + key]:+.4f})"
                        for key in ["live", "raw", "pay"]
                    ],
                ]
                for _, r in df.iterrows()
                if r.test.isdigit()
            ),
        )


def details():
    d = read("detail")
    print("""## Joint fits

QB/RB/WR/TE in points per game. Rate is 100 times the fitted coefficient per 100 PAR, in percentage points for a championship or playoff berth and equivalent percentage points for prizes. Playoffs uses regular-season production. Playoffs_full uses the same all-week PAR as the other measures. Extended includes weekly highs during playoffs. The 1.50 SF check is called premium. Real-roster estimates in particular can be unstable.
""")
    table(
        ["League", "Draw", "Target", "QB", "RB", "WR", "TE", "Rate"],
        (
            [
                r.lg,
                r.mode,
                r.target,
                *[f"{x:.4f}" for x in (r.QB, r.RB, r.WR, r.TE, 100 * r.k_per_100)],
            ]
            for r in d.itertuples()
            if pd.notna(r.k_per_100)
        ),
    )
    print("""## Dollars per PAR point

The first four dollar columns sum to the payout rate up to rounding. For comparability all contributions use the fixed league-specific snake payout thresholds. The last two columns use the alternative fixed started and title thresholds with dollar slopes refitted on the indicated sample. Position-specific slopes are diagnostics. The forecast uses one slope per league.
""")
    table(
        [
            "League",
            "Draw",
            "Position",
            "First",
            "Second",
            "Third",
            "Weekly",
            "Payout",
            "Started",
            "Title",
        ],
        (
            [
                r.lg,
                r.mode,
                r.target,
                *[
                    f"{x:.4f}"
                    for x in (
                        r.prize1,
                        r.prize2,
                        r.prize3,
                        r.weekly,
                        r.cash,
                        r.live,
                        r.raw,
                    )
                ],
            ]
            for r in d.itertuples()
            if pd.notna(r.cash)
        ),
    )


def position_tables():
    print("""## Diagnostic position fits and average contributions

These allow the threshold and slope to vary together per position. The final columns average contributions per eligible player-season including depth players. First, second, third and playoffs are changes in probability in percentage points. High is the change in expected regular-season weekly wins. Base means all synthetic years. The premium check is SF 2025 only.
""")
    table(
        [
            "League",
            "Draw",
            "Pos",
            "n",
            "Level",
            "$/PAR",
            "First",
            "Second",
            "Third",
            "High",
            "Playoffs",
            "Dollars",
        ],
        (
            [
                r.lg,
                r.mode,
                r.pos,
                r.n,
                *[
                    f"{x:.4f}"
                    for x in [
                        r.level,
                        r.rate,
                        100 * r.first,
                        100 * r.second,
                        100 * r.third,
                        r.high,
                        100 * r.playoffs,
                        r.cash,
                    ]
                ],
            ]
            for r in read("positions").itertuples()
        ),
    )


def peers():
    print("""## Sensitivity of close trades to peer selection

Use one set of close pairs across the three methods. Each row selects those pairs using a different board or their mean. Enumerate all 823,543 resamples of seven classes to check intervals near zero. Values and changes are fractions.
""")
    table(
        ["League", "Peers", "Started", "Title", "Payout", "vs started", "vs title"],
        (
            [
                r.lg,
                r.selection,
                f"{r.live:.6f}",
                f"{r.raw:.6f}",
                f"{r.pay:.6f}",
                interval(r.low, r.high),
                interval(r.lowraw, r.highraw),
            ]
            for r in read("exact").itertuples()
        ),
    )


def run(private):
    print("""# Payout-weighted results

The columns identify the replacement thresholds. Price tests give RMSE with signed bias in parentheses, in percentage points of a title-equivalent. Multiply by $37 for dollars. Each range is a paired 95% change for payout minus the indicated comparator. Lower error wins. See the [study](README.md) for folds and limitations.
""")
    if not private:
        details()
        position_tables()
        for key, title in [
            ("direct", "Direct fit on replay PAR"),
            ("real_scores", "Earlier snake rates tested on real rosters"),
            ("veterans", "Forward Week 14 veterans"),
            ("dated", "All thresholds and rates fitted before the test year"),
            ("stress", "Sensitivity to outcome draws and TE scoring"),
            ("unchanged", "Veterans versus unchanged title-only prices"),
        ]:
            print("## " + title + "\n")
            df = read(key)
            compare(
                df[df.test.str.endswith("all")]
                if key == "real_scores"
                else df[~df.test.str.match(r"^\d{4} \d{4}$")]
            )
            if key == "veterans":
                print("Annual results by base.\n")
                table(
                    ["League", "Era and base", "n", "Started", "Title", "Payout"],
                    (
                        [
                            r.lg,
                            r.test,
                            int(r.n),
                            *[
                                f"{r[key]:.4f} ({r['bias_' + key]:+.4f})"
                                for key in ["live", "raw", "pay"]
                            ],
                        ]
                        for _, r in df.iterrows()
                        if r.test[-4:].isdigit()
                    ),
                )
    print("""## Whole classes

The close-trade rows show accuracy and the signed rookie-minus-veteran pricing error. First and four show first-pick and mean four-pick return for each seed. Higher wins on those rows. Other rows give RMSE. Class ranges govern the decision.
""")
    classes("")
    peers()
    print("""## Unchanged title-only prices against the dollar yardstick

Only the payout column has been recalibrated in this sensitivity.
""")
    classes("unchanged/")
    print("All comparisons are research only.")


if __name__ == "__main__":
    run("--private" in sys.argv)
