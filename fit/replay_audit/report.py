"""Emit aggregate tables only. No user, roster, player or league IDs."""

import os
from pathlib import Path

import pandas as pd

S = Path(os.environ["S"])


def read(name):
    return pd.read_csv(S / (name + ".csv"))


def table(rows, columns, n=2, *, last=False):
    # Keep labels like 2025 as strings rather than formatted floating point.
    def fmt(x):
        if pd.isna(x):
            return "—"
        if isinstance(x, float):
            return f"{x:.{n}f}"
        return str(x)

    print("|" + "|".join(columns) + "|")
    print("|" + "|".join(["---"] * len(columns)) + "|")
    for row in rows[columns].itertuples(index=False, name=None):
        print("|" + "|".join(map(fmt, row)) + "|")
    if not last:
        print()


def summarize():
    print("""# Replay audit tables

See [methods and interpretation](README.md). SF uses 1.25 per TE catch, premium uses 1.50 for the historical SF check. The 1QB sample begins in 2023 and SF in 2025. Base is the archived snake, fix the clustering trial. All spreads and quantiles are computed inside a league-season, then averaged over draws. Dashes mark unavailable or inapplicable results.

## Regular season

Actual uses full Sleeper scoring. Matched reprices those skill starters at replay scoring. Projected uses the replay lineup rule on the real roster. Weekly points give mean, SD and 10th and 90th percentiles. PF gives team season points, psd their SD, gap the leader over the median and span first minus last. Share is the fraction of the season’s top 24 PAR players held by the three highest scoring teams, averaged over weeks. Depth counts starters per team-week below the preseason position cutoff. MaxPF is always on the replay skill basis, including for the actual row.
""")
    actual = read("real")
    keys = ["lg", "year", "kind"]
    stats = [
        "avg",
        "sd",
        "lo",
        "hi",
        "pf",
        "psd",
        "gap",
        "span",
        "share",
        "depth",
        "maxpf",
    ]
    a = actual[actual.kind.isin(["actual", "matched", "projected"])][keys + stats]
    for mode in ["base", "fix"]:
        x = read(mode + "_summary").assign(kind=mode)
        x = x.merge(a[["lg", "year"]].drop_duplicates())
        a = pd.concat([a, x.groupby(keys, as_index=False)[stats].mean()])
    table(a.sort_values(keys), keys + stats)
    print("""## Banked MaxPF

Mean and SD are official full-format season totals across the 12 teams. Exact, mean and maximum absolute errors and signed bias use the archived player directory. With eligibility restores the two missing players at their offensive positions. Remaining is the largest absolute error after that change.
""")
    table(
        read("banked"),
        [
            "lg",
            "year",
            "mean",
            "sd",
            "exact",
            "mae",
            "max",
            "bias",
            "with_eligibility",
            "remaining",
        ],
    )
    print("""## Sixth seed and champion

All rows except base_random use the real fixture list. Actual includes historical scoring, K/DEF and division byes where applicable. Observed is matched. Suffix league adds the historical K/DEF points and division rule to the replay core. Sixth and champ are regular-season PF, final and runner are Week 17 points. No 2026 title results.
""")
    z = read("seeding")
    table(
        z[
            z.tag.isin(
                [
                    "actual",
                    "base_random",
                    "base",
                    "fix",
                    "projected",
                    "observed",
                    "projected_league",
                    "base_league",
                ]
            )
        ],
        ["lg", "year", "tag", "sixth", "champ", "final", "runner"],
        1,
    )
    print("""## Historical scoring by season

Use the historical SF premium in 2025 and 2026. Die Nasty adds the same observed kicker and defense to each team index across arms. Actual uses Sleeper scores without any substitutions.
""")
    mask = (z.lg != "sf") | (z.year == 2026)
    table(
        z[mask & z.tag.isin(["base_league", "projected_league", "actual"])],
        ["lg", "year", "tag", "avg", "sd", "p10", "p90", "pf", "psd", "gap", "span"],
        1,
    )
    print("""## Starts and sensitivity

Pickup starts and their points per team-week, shared starts beyond the first use of each free agent, top-24 share by total points and within positions, changes in weekly scoring from admitting active no-stat players and keeping negative scores. Observed uses actual starts for usage and matched scoring for concentration. Its sensitivity columns use projected starts on those rosters.
""")
    st = read("stress")
    table(
        st,
        keys + ["pickup", "pickpts", "shared", "scores", "within", "active", "signed"],
        3,
    )
    print("""## One extra point

Title probability change in percentage points from one extra point on a randomly chosen team and week, also split by regular season and playoffs. Point50 is the per-point gain for 50 points spread evenly over all 17 weeks. Mix varies fixture assignments. Rules adds historical K/DEF and division byes. Only completed seasons.
""")
    r = read("points")
    d = read("base_summary")
    b = (
        st[st.kind.eq("base") & st.year.lt(2026)]
        .merge(d.groupby(["lg", "year"], as_index=False).point50.mean())
        .assign(mode="base", draw="circle")
    )
    table(
        pd.concat([r, b])
        .groupby(["lg", "mode", "draw"], as_index=False)
        .mean(numeric_only=True),
        ["lg", "mode", "draw", "one", "one_reg", "one_po", "point50"],
        4,
    )
    print("""## Title rates and levels

QB through TE are unconstrained joint replacement estimates in points per game. k is their rate. The remaining rate columns use fixed levels, with live denoting the Dec 17 started-point table, nov and dec the aligned title tables and own the league-specific waiver title table. Units are title percentage points per 100 PAR, or per 100 incremental started points in the last column. Overlap pools 2025 SF or 2023–25 1QB. All covers the 11 NFL seasons. The premium rows use the same 1.25 fixed thresholds for rate comparisons and refit k at 1.50.
""")
    f = read("fits")
    w = read("wire")
    x = pd.concat(
        [
            f[f.period.isin(["overlap", "all"]) | (f.lg == "premium")],
            w[w.year.eq("all")].assign(mode="exclusive", period="all"),
            read("second").assign(period="second seed"),
        ]
    )
    table(
        x,
        [
            "lg",
            "period",
            "mode",
            "QB",
            "RB",
            "WR",
            "TE",
            "k",
            "live",
            "nov",
            "dec",
            "own",
            "started_rate",
        ],
        3,
    )
    print("""## Marginal points

Fitted levels against changes in all-week started points and regular-season MaxPF on the overlap sample.
""")
    table(
        f[
            (f.period.eq("overlap") | (f.lg == "premium"))
            & f["mode"].isin(["base", "exact", "fix"])
        ],
        ["lg", "mode"]
        + [k + p for k in ["started", "maxpf"] for p in ["QB", "RB", "WR", "TE"]],
    )
    print("""## Fixture comparisons

Title points per 100 PAR at fixed league-specific levels. The first four columns after year are synthetic teams with circle schedules, actual fixtures, reassigned fixtures and actual fixtures with league rules. The next four columns are real teams with projected starts. Last two use observed starters as the baseline with historical rules. There are no K/DEF or division changes for SF.
""")
    a = f[f.period.isin(["2023", "2024", "2025"])].copy()
    a["year"] = a.period.astype(int)
    a = a.pivot(index=["lg", "year"], columns="mode", values="own").reset_index()
    b = read("schedule")
    b = (
        b[b["mode"].eq("base")]
        .pivot(index=["lg", "year"], columns="schedule", values="own")
        .reset_index()
    )
    table(
        a.merge(b),
        [
            "lg",
            "year",
            "base",
            "schedule",
            "reassigned",
            "rules",
            "exact",
            "mix",
            "league",
            "mixleague",
            "starters",
            "starters_mix",
        ],
    )
    print("""## Reassigned fixtures

Middle 95% of fixed own rates across fixture assignments for the same player outcomes. This measures fixture variation within a season.
""")
    q = (
        read("fixture")
        .groupby(["lg", "year", "kind"])
        .rate.quantile([0.025, 0.5, 0.975])
        .unstack()
        .reset_index()
    )
    q.columns = ["lg", "year", "kind", "low", "median", "high"]
    table(q, list(q.columns))
    print("""## 2025 title prediction

Price with levels and rate fitted on 2015–24. Signed bias is prediction less observation. Last two columns give paired player resampling limits for challenger minus baseline RMSE conditional on this season. The second seed reruns the synthetic training draws independently. The premium sensitivity refits the entire SF training history at 1.50.
""")
    z = pd.concat(
        [
            read("errors"),
            read("historical"),
            read("second_errors").assign(seed="second"),
        ]
    )
    z["seed"] = z.seed.fillna("first")
    table(
        z[z.model.isin(["base", "fix"])],
        ["seed", "lg", "truth", "model", "rmse", "bias", "lo", "hi"],
        3,
        last=True,
    )


if __name__ == "__main__":
    summarize()
