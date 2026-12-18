"""Generate aggregate evidence only. All underlying rows remain outside git."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
from scores import scores

F = Path(os.environ["F"])
O = Path(os.environ["O"])


def boot(a, b, root=False):
    i = np.random.default_rng(6743).integers(0, len(a), (20000, len(a)))
    k = np.sqrt if root else np.asarray
    d = k(np.asarray(a)[i].mean(1)) - k(np.asarray(b)[i].mean(1))
    return np.quantile(d, [0.025, 0.975])


def span(a):
    return f"[{a[0]:+.4f}, {a[1]:+.4f}]"


def table(rows):
    d = pd.DataFrame(rows)
    print("| " + " | ".join(d.columns) + " |")
    print("|" + "---|" * len(d.columns))

    def fmt(x):
        if pd.isna(x):
            return "—"
        if isinstance(x, float):
            return f"{x:.3f}"
        return str(x)

    for t in d.itertuples(index=False, name=None):
        print("| " + " | ".join(map(fmt, t)) + " |")
    print()


def delta(a, b):
    return f"{(a - b).mean():+.3f} " + span(boot(a, b))


def experiments(extra):
    tag = "_extra" if extra else ""
    m = pd.read_csv(F / ("extra.csv" if extra else "mechanism.csv"))
    moves = pd.read_csv(F / f"trades{tag}.csv").rename(columns={"kind": "method"})
    moves.method = moves.method.map({"clean": "trades", "move:0.2:0.4": "both"})
    m = pd.concat([m, moves], ignore_index=True)
    z = m[m.hold]
    d = z.groupby(["history", "method"]).mean(numeric_only=True)
    a = d.rate.unstack()
    assert a.notna().all().all()
    print("### " + ("Extension" if extra else "Original SF holdout") + "\n")
    print(
        len(d.index.levels[0]),
        "histories and",
        len(z[z.method == "real"]),
        "seasons.\n",
    )
    r = []
    for k, g in d.groupby("method"):
        base = "realMix" if k.endswith("Mix") else "real"
        r.append(
            {
                "Arm": k,
                "Rate": g.rate.mean(),
                "Difference": delta(a[k], a[base]),
                "SD": g.sd.mean(),
                "Lead": g.gap.mean(),
                "Stars": g.share.mean(),
                "QBs": g.qb.mean(),
                "PF": g.pf.mean(),
            }
        )
    table(r)
    pairs = [
        ("noAdds", "clean"),
        ("realPool", "noAdds"),
        ("freeze", "realPool"),
        ("undo", "freeze"),
        ("real", "undo"),
        ("real", "freeze"),
        ("correct", "clean"),
        ("both", "correct"),
        ("teSimMix", "teRealMix"),
    ]
    table(
        [
            {
                "Step": f"{x} to {y}",
                "Difference": delta(a[y], a[x]),
                "Shuffled": delta(a[y + "Mix"], a[x + "Mix"])
                if y + "Mix" in a
                else None,
            }
            for y, x in pairs
        ]
    )
    print("On perturbed pregame ranks\n")
    z = (
        pd.read_csv(F / f"lineups{tag}.csv")
        .groupby(["history", "method"])
        .rate.mean()
        .unstack()
    )
    table(
        [{"Arm": k, "Rate": z[k].mean(), "Difference": delta(z[k], z.real)} for k in z]
    )
    print("On submitted starters and actual slots\n")
    h = (
        pd.read_csv(F / f"human{tag}.csv")
        .groupby(["lg", "kind", "family"])
        .mean(numeric_only=True)
    )
    table(
        [
            {
                "League": lg,
                "Rules": k,
                "Overlap": g.match.mean(),
                "Sim": g.simulated.mean(),
                "Projected": g.project.mean(),
                "Offered": g.actual.mean(),
                "Change": delta(g.actual, g.project),
            }
            for (lg, k), g in h.groupby(["lg", "kind"])
        ]
    )
    print(
        "Direct cash RMSE on observed rosters, training every rate on the primary corrected replay\n"
    )
    c = (
        pd.read_csv(F / f"direct{tag}.csv")
        .groupby(["history", "name"])
        .mean(numeric_only=True)
    )
    live = c.mse.unstack().live
    table(
        [
            {
                "Level": k,
                "Observed": g.slope.mean(),
                "Predicted": g.rate.mean(),
                "RMSE": np.sqrt(g.mse.mean()),
                "Bias": g.bias.mean(),
                "Change": span(boot(g.mse, live, True)),
            }
            for k, g in c.groupby("name")
        ]
    )
    return a


def comparison(d, method="clean"):
    def interval(r, stem):
        name = stem + "lo_" + method
        if name not in r or pd.isna(r[name]):
            return None
        return span([r[name], r[stem + "hi_" + method]])

    table(
        [
            {
                "Test": r.test,
                "N": int(r.n),
                "Live": r.live,
                "New": r[method],
                "Paired 95%": interval(r, ""),
                "Player 95%": interval(r, "player"),
                "Bias live": r.get("bias_live"),
                "Bias new": r.get("bias_" + method),
            }
            for _, r in d.iterrows()
        ]
    )


def flips():
    print(
        "## Original SF flips by group\n\nRookie first. Count is the number of switches. To first counts calls newly preferring the rookie. First won counts higher rookie outcomes. Right counts are unweighted. PP gives the change in percentage points with equal weight per rookie or slot. Subtotals across different groupings overlap.\n"
    )
    for name in ["rook", "slot"]:
        d = pd.read_csv(F / f"{name}_groups.csv")
        print("### " + ("Players" if name == "rook" else "Mean slot outcomes") + "\n")
        cols = ["pair", "tier", "ageband", "role", "dir"]
        if name == "rook":
            cols += ["pos_r", "pos_v"]
        rows = []
        for k in cols:
            for _, r in d[d.group == k].iterrows():
                assert not r.ties
                rows.append(
                    {
                        "Group": k,
                        "Category": r[k],
                        "Count": r.n,
                        "To first": r.toR,
                        "First won": r.rookWon,
                        "Live right": r.oldRight,
                        "Clean right": r.n - r.oldRight,
                        "PP": r.pp,
                    }
                )
        table(rows)
        print("Flips by position pair and mean price tier\n")
        tab = d[d.group == "['pair', 'tier']"].pivot(
            index="pair", columns="tier", values="n"
        )
        table(
            tab[["0-1", "1-3", "3-7", "7-15", "15+"]]
            .fillna(0)
            .astype(int)
            .reset_index()
        )


def settings():
    print("### Changes in catch scoring with Colin's slots\n")
    h = (
        pd.read_csv(F / "gap.csv")
        .query("hold and lg=='sf'")
        .groupby(["family", "method"])
        .rate.mean()
        .unstack()
    )
    d = pd.read_csv(F / "scoring.csv")
    rows = []
    for k in ["noTE", "full"]:
        r = d[d.method == k]
        for label, x, y in [
            ("original", h[k + "Sim"], h[k]),
            ("extension", r.clean, r.real),
        ]:
            rows.append(
                {
                    "Sample": label,
                    "Rule": k,
                    "Sim": x.mean(),
                    "Real": y.mean(),
                    "Gap": delta(x, y),
                }
            )
    table(rows)
    print(
        "### 2021 class and 2020 base on weekly validation rosters\n\nPrices from each simulator, outcomes from actual ownership, projected starters and actual fixtures under Colin's skill rules. One season of data in 2021 limits the comparison.\n"
    )
    table(pd.read_csv(F / "actual_prices.csv"))


def report():
    print(
        "# SF dollar checks\n\nPaired changes have 95% intervals. Rates are dollars per PAR. The leaderboard gap is first minus median season PF. Stars gives the fraction of the top 24 held by the three leaders. Differences use real ownership with matching fixtures and premium scoring as the reference unless another pair is named. The two TE arms remove the bonus.\n"
    )
    a = experiments(False)
    b = experiments(True)
    z = pd.concat([a, b])
    print("### All held-out SF histories\n")
    table(
        [
            {"Arm": k, "Rate": z[k].mean(), "Difference": delta(z[k], z.real)}
            for k in ["clean", "correct", "trades", "both", "real"]
        ]
    )
    print("### Isolating the two simulator changes on the extension\n")
    d = pd.concat([pd.read_csv(F / "extra.csv"), pd.read_csv(F / "factors.csv")])
    u = d.pivot(index="history", columns="method", values="rate")
    a = (u["move:0.1:0.4"] - u.clean + u.correct - u["rho0.2"]) / 2
    b = u.correct - u.clean - a
    print("Mean over both swap orders, relative to the original clean method.\n")
    table(
        [
            {"Intervention": k, "Dollar change": delta(x, x * 0)}
            for k, x in [("QB access", a), ("Team strength", b)]
        ]
    )
    table(
        [
            {
                "Arm": k,
                "Rate": g.rate.mean(),
                "Variation": delta(u[k], u.clean),
                "SD": g.sd.mean(),
                "Leader gap": g.gap.mean(),
                "Star share": g.share.mean(),
                "QB": g.qb.mean(),
            }
            for k, g in d.groupby("method")
            if k
            in (
                "clean",
                "correct",
                "rho0.2",
                "move:0.1:0.4",
                "bench-3",
                "bench3",
                "real",
            )
        ]
    )
    print(
        "### Seven-class prices held fixed across replay targets\n\nOwn uses the simulator being priced. Prior reuses the original clean replay. Rates and predictions remain frozen. The common suffix applies the original four-board peer rule to all methods. Other rows use the live and challenger mean to select peers.\n"
    )
    c = pd.read_csv(F / "locked.csv")
    table(
        [
            {
                "Model": r.model,
                "Outcomes": r.target,
                "Draw": r.draw,
                "Live": r.live,
                "New": r.clean,
                "Class 95%": span([r.lo_clean, r.hi_clean]),
                "Player 95%": span([r.playerlo_clean, r.playerhi_clean]),
            }
            for r in c.itertuples()
        ]
    )
    settings()
    flips()
    print(
        "## Forward tests\n\nAll prices and returns are five-season discounted value points on available seasons. Fairness is accuracy as a fraction and its bias is the forecast minus actual rookie advantage. The player range resamples within draft round. Class and base ranges govern decisions.\n"
    )
    cases = [
        "rook",
        "slot",
        "pool_veteran",
        "pool_forward",
        "fairness",
        "fairness_forward",
        "first_18",
        "four_18",
        "first_71",
        "four_71",
        "2016 all",
        "2021 all",
        "confirm2019",
    ]
    for name, path in [
        ("SF correction", F),
        ("SF independent 600-deal refit", F / "redraw"),
        ("SF correction plus player trades", F / "movement"),
        ("SF correction plus lineup noise", F / "choice"),
        ("1QB control", O),
    ]:
        print("### " + name + "\n")
        if path == O:
            u = pd.read_csv(O / "scores_base.csv").query("lg=='1qb'")
            v = pd.read_csv(O / "joint_1qb.csv")
        else:
            u = (
                pd.DataFrame([next(scores("sf", "base"))])
                if path == F
                else pd.DataFrame()
            )
            v = pd.read_csv(path / "summary.csv")
        if path == F:
            u = u[u.test.eq("direct")]
        d = pd.concat([u, v], ignore_index=True)
        select = cases + ["direct"]
        if path in [F, O]:
            select += [
                f"{y} {p}" for y in (2016, 2021) for p in ("QB", "RB", "WR", "TE")
            ]
        comparison(d[d.test.isin(select)])
    print("### Rolling thresholds and rates\n")
    d = pd.read_csv(F / "dated.csv")
    comparison(d[d.lg == "sf"])
    for name, path in [
        ("Original", F / "hybrid"),
        ("Corrected", F / "combo"),
        ("With transfers", F / "movement" / "combo"),
    ]:
        print("### " + name + " target with the early-selected position mix\n")
        d = pd.read_csv(path / "summary.csv")
        comparison(d[d.test.isin(cases)], "fix")
    print(
        "### Original four-board peer rule\n\nHere ties in replay outcomes are omitted within each draw. The fixed check also holds all 69,311 original comparisons and assigns half credit to realized ties. Hybrid uses the original simulation, correct uses the QB correction. Prior outcomes scores corrected prices against the original simulation. Prior prices reverses that test. Movement and choice add player transfers or lineup noise. A prior suffix means evaluation on the previous clean target. 16000 identifies the independent 600-deal run.\n"
    )
    d = pd.read_csv(F / "peers.csv")
    table(
        [
            {
                "Prices": r.method,
                "Draw": r.tag,
                "From": r.start,
                "Pairs": r.pairs,
                "Live": r.live,
                "New": r.clean,
                "Change": span([r.lo_clean, r.hi_clean]),
                "QB": r.qb,
                "TE": r.te,
                "Mix": r.fix,
                "MixChange": span([r.lo_fix, r.hi_fix]) if pd.notna(r.fix) else None,
            }
            for r in d.itertuples()
            if "fixed" not in r.tag or r.method in ["correct", "movement"]
        ]
    )


if __name__ == "__main__":
    report()
