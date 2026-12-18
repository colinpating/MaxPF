"""Publish paired aggregate scores only. Run with ROLES and DATED set to the two replay directories."""

import os
from pathlib import Path
import pandas as pd
from moves import R

DATED = Path(os.environ["DATED"])
HERE = Path(__file__).resolve().parent
lines = []
write = lines.append


def table(header, rows):
    write("")
    write("| " + " | ".join(header) + " |")
    write("|" + "---|" * len(header))
    for row in rows:
        write("| " + " | ".join(map(str, row)) + " |")
    write("")


def read(name, folder=R):
    return pd.read_csv(folder / (name + ".csv"))


def fmt(row, arm):
    return f'{row[arm]:.3f} ({row[arm+"_bias"]:+.3f})'


def pair(d, arm=""):
    k = arm + "_" if arm else ""
    return " / ".join(f'[{d[k+block+"_lo"]:+.3f},{d[k+block+"_hi"]:+.3f}]' for block in ("t", "player_id"))


def bench(folder):
    d = read("bench", folder)
    d = d[(d.pos == "all") & (d.base == 0)]
    arms = ["live", "season_end", "news", "update", "external", "common", "augcommon"]
    table(
        [
            "Source",
            "Selection",
            "League",
            "n",
            "Dec",
            "End",
            "Aug",
            "Refresh",
            "Expert",
            "Shared Dec",
            "Shared Aug",
        ],
        (
            [x.source, x["sample"], x.league, f"{x.n}/{x.eligible}", *[fmt(x, k) for k in arms]]
            for _, x in d.iterrows()
        ),
    )


def summary(folder, minimal=False):
    for study, arms, metrics, title in [
        ("light", ["live", "added", "light"], ["trade", "short", "PAR", "rate"], "RB, WR and TE scoring"),
        (
            "role",
            ["live", "week_only", "week_role", "season_end", "news", "role_games_only", "role"],
            ["games", "PAR", "trade", "short"],
            "RB and QB role models",
        ),
        (
            "refresh",
            ["live", "week_update", "season_end", "news", "matched_news", "aug_games", "aug_rate", "update"],
            ["trade", "short", "PAR"],
            "All four positions",
        ),
    ]:
        d = read(study, folder)
        tab = d[d.base == 0]
        if minimal:
            tab = tab[(tab.pos == "all") & tab.metric.isin(["games", "trade", "PAR"])]
        write("### " + title)
        rows = []
        for metric in metrics:
            for _, x in tab[tab.metric == metric].iterrows():
                if metric == "games" and x.league == "1qb":
                    continue
                if study == "refresh" and x.pos != "all":
                    continue
                rows.append([x.era, x.league, x.pos, metric, x.n, *[fmt(x, k) for k in arms]])
        table(["Era", "League", "Pos", "Unit", "n", *arms], rows)
        if minimal:
            continue
        key = {
            "light": ["added", "light"],
            "role": ["week_role", "role"],
            "refresh": ["season_end", "update"],
        }[study]
        rows = []
        for _, x in tab[tab.metric.isin(["games", "trade"] if study == "role" else ["trade"])].iterrows():
            if x.metric == "games" and x.league == "1qb":
                continue
            if study == "refresh" and x.pos != "all":
                continue
            group = d[
                (d.era == x.era)
                & (d.pos == x.pos)
                & (d.league == x.league)
                & (d.base != 0)
                & (d.metric == x.metric)
            ]
            rows.append(
                [
                    x.era,
                    x.league,
                    x.pos,
                    x.metric,
                    *[f"{(group[k]<group.live).sum()}/{len(group)} · {pair(x,k)}" for k in key],
                ]
            )
        write(
            "Bases with lower error, then paired 95% ranges for the RMSE change from live, by year / player."
        )
        table(["Era", "League", "Pos", "Unit", *key], rows)


def annual():
    write("# Annual results")
    write("")
    write("[Methods and definitions](README.md) · [Pooled scores and uncertainty](results.md)")
    write("")
    write(
        "The base is the December season. Its first forecast season and expert vintage are base plus one. Cells give RMSE (signed bias). RB and QB role tables show the shared games and workload scores under SF."
    )
    write("")
    for name, arms in [
        ("light", "live added light"),
        ("refresh", "live week_update season_end news matched_news aug_games aug_rate update"),
        ("role", "live week_only week_role season_end news matched role_games_only role"),
        ("workload", "week_load week_rolehat load rolehat"),
        ("bench", "live season_end news update external common augcommon"),
    ]:
        d = read(name)
        d = d[d.base != 0].copy()
        if name == "bench":
            d["metric"] = "PAR"
            d["study"] = d.source + " " + d["sample"]
        elif name == "workload":
            d = d[d.pos != "all"]
            d["metric"] = "share"
            d["study"] = name
        elif name == "light":
            d = d[d.metric != "games"]
        if name == "role":
            d = d[(d.metric != "games") | (d.league == "sf")]
        for label, x in d.groupby("study"):
            write("## " + label)
            table(
                ["Base", "League", "Pos", "Unit", "n", *arms.split()],
                (
                    [q.base, q.league, q.pos, q.metric, q.n, *[fmt(q, k) for k in arms.split()]]
                    for _, q in x.sort_values(["metric", "league", "pos", "base"]).iterrows()
                ),
            )
    (HERE / "annual.md").write_text("\n".join(lines).rstrip() + "\n")
    lines.clear()


def run():
    annual()
    write("# Paired results")
    write("")
    write("[Methods and column definitions](README.md) · [Individual base years by position](annual.md)")
    write("")
    write(
        "Entries are RMSE (signed bias) unless specified. Early bases 2016–20, late 2021–24. RB and QB games and workload are identical across formats and appear once. Ranges resample whole base years and whole players separately."
    )
    write("")
    write("## Expert season PAR")
    write("")
    write(
        "Counts give matches over eligible forecasts. Prior and live take ten per position and year before matching. FFT covers 2022–25 and FP covers 2022, 2024 and 2025."
    )
    bench(R)
    write("Expert minus August with team and draft information.")
    table(
        ["Source", "Selection", "League", "Δ RMSE", "95% year / player"],
        (
            [x.source, x["sample"], x.league, f"{x.delta:+.3f}", pair(x)]
            for _, x in read("expert_range").iterrows()
        ),
    )
    write(
        "Games attribution as a percentage of net MSE saved, varying assumed appearances at fixed prorated expert points. A negative net means the expert lost. The ranges can exceed 0–100% if factors offset."
    )
    s = read("split")
    table(
        [
            "Source",
            "Selection",
            "League",
            "Comparator",
            "Assume 13",
            "14",
            "15",
            "16",
            "16-game MSE saved",
            "Games",
            "Rate",
        ],
        (
            [
                *idx,
                *[f"{q.share:.1%}" for q in x.sort_values("assumed").itertuples()],
                *[f"{x[x.assumed==16][k].item():+.2f}" for k in ("net", "games", "level")],
            ]
            for idx, x in s.groupby(["source", "sample", "league", "base"])
        ),
    )
    write(
        "Observed games diagnostic for expert versus August on all matches. Contributions sum to the full MSE improvement within league and source."
    )
    table(
        ["Source", "League", "Actual games", "n", "MSE saved", "Share"],
        (
            [x.source, x.league, x.played, x.n, f"{x.mse_gain:+.2f}", f"{x.share:.1%}"]
            for x in read("played").itertuples()
        ),
    )
    write("## Confirmation with production history weights")
    write("")
    summary(R)
    write("### Forecasting workload directly")
    write("")
    write(
        "QB start and RB carry shares of the counted schedule. Each comparator repeats the observed share at its own cutoff."
    )
    d = read("workload")
    table(
        ["Era", "Pos", "n", "Repeat Dec", "Dec role", "Repeat End", "Aug role"],
        (
            [x.era, x.pos, x.n, *[fmt(x, k) for k in ["week_load", "week_rolehat", "load", "rolehat"]]]
            for _, x in d[(d.pos != "all") & (d.base == 0)].iterrows()
        ),
    )
    write("### Incumbent roles")
    write("")
    write(
        "Exploratory subset with at least half the Week 14 schedule share. Use exactly the same players for both dates."
    )
    a = read("incumbents")
    arms = "live week_role season_end news role".split()
    table(
        ["Era", "League", "Pos", "Unit", "n", *arms],
        (
            [x.era, x.league, x.pos, x.metric, x.n, *[fmt(x, k) for k in arms]]
            for _, x in a[(a.league == "sf") | (a.metric != "games")].iterrows()
        ),
    )
    write("### Incremental refresh effect")
    write("")
    write(
        "Final refresh minus comparator in RMSE. Attribution on the live rows is the MSE saved by changing games or PAR per appearance, averaging both orders."
    )
    table(
        ["Era", "League", "Metric", "Comparator", "Δ RMSE", "95% year / player", "Games", "Rate"],
        (
            [
                x.era,
                x.league,
                x.metric,
                x.base,
                f"{x.delta:+.4f}",
                pair(x),
                *[f"{x[k]:+.4f}" if x.base == "live" else "" for k in ("games", "rate")],
            ]
            for _, x in read("attribution").iterrows()
        ),
    )
    write("### August team information audit")
    write("")
    write(
        "First regular-week roster as a later check only. Changed compares the last observed team to this roster. Correct counts flagged changes matching the destination. Agreement includes stays."
    )
    table(
        ["Season", "Eligible", "Rostered", "Changed", "Flagged", "Correct", "Agreement"],
        (
            [x.year, x.eligible, x.rostered, x.changed, int(x.flagged), x.correct, f"{x.agreement:.1%}"]
            for x in read("teams").itertuples()
        ),
    )
    write("## Sensitivity with historical decay weights and repeated selection")
    write("")
    bench(DATED)
    summary(DATED, True)
    (HERE / "results.md").write_text("\n".join(lines).rstrip() + "\n")


if __name__ == "__main__":
    run()
