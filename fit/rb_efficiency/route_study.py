"""All comparisons on the same price book. The route estimates are never outcomes."""

import sys
import pandas as pd
from fit.rb_efficiency.routes import CACHE, OUT
from fit.rb_efficiency.panel import FEATS, PAR, ID, K, EXTRA
from fit.rb_efficiency import workload, scoring, examples, checks

RUSH = FEATS[:-1]
ROUTES = ["yprr", "tprr"]
ARMS = {
    "rush_ypt": FEATS,
    "ypt": ["ypt"],
    "yprr": ["yprr"],
    "tprr": ["tprr"],
    "both": ROUTES,
    "rush": RUSH,
    "rush_yprr": RUSH + ["yprr"],
    "rush_tprr": RUSH + ["tprr"],
    "rush_both": RUSH + ROUTES,
    "all": FEATS + ROUTES,
}


def run(name, a):
    tmp = CACHE / name
    tmp.mkdir(exist_ok=True)
    print(name, flush=True)
    features = ARMS[name]
    pred = workload.predictions(a, features)
    pred.to_parquet(tmp / "pred.parquet", index=False)
    scoring.review(pred, features, tmp, tmp)
    if name == "rush_ypt":
        for table in ["accuracy", "decisions", "changes"]:
            assert (tmp / f"{table}.csv").read_bytes() == (
                scoring.D / f"{table}.csv"
            ).read_bytes()
    examples.concentration(pred, tmp, tmp)
    checks.interval_table(pred, tmp, tmp)


def peers(a):
    rows = []
    for name in examples.NAMES:
        x = a[(a.t == 2026) & a.name.eq(name)].iloc[0]
        cohort = a[(a.t == 2026) & a.name.ne(name) & (a.routes > 0)]
        q = cohort.loc[(cohort.routes - x.routes).abs().nsmallest(12).index]
        hist = a[(a.t.between(2016, 2025)) & (a.week == 14) & (a.routes > 0)]
        g = hist.loc[(hist.routes - x.routes).abs().nsmallest(30).index]
        rows.append(
            [
                name,
                x.offense_snaps,
                x.routes,
                x.paired,
                x.yards,
                x.yprr,
                x.tprr,
                q.routes.min(),
                q.routes.max(),
                q.yprr.median(),
                q.tprr.median(),
                g.routes.min(),
                g.routes.max(),
                g.yprr.median(),
                g.tprr.median(),
            ]
        )
    pd.DataFrame(
        rows,
        columns="player snaps estimated targets yards YPRR TPRR currentMin currentMax currentYPRR currentTPRR pastMin pastMax pastYPRR pastTPRR".split(),
    ).to_csv(OUT / "peers.csv", index=False, float_format="%.5f")


def combine():
    for table in [
        "accuracy",
        "changes",
        "influence",
        "decisions",
        "tiers",
        "lifetime_intervals",
    ]:
        files = [
            pd.read_csv(CACHE / name / f"{table}.csv").assign(arm=name) for name in ARMS
        ]
        pd.concat(files, ignore_index=True).to_csv(OUT / f"{table}.csv", index=False)
    direct = []
    err = []
    prices = []
    for lg in PAR:
        data = {}
        for name in ARMS:
            tmp = CACHE / name
            pred = pd.read_parquet(tmp / "pred.parquet")
            data[name] = scoring.price(lg, pred, tmp)
            current = pd.read_csv(tmp / f"current-{lg}.csv")
            prices.append(
                current[current.name.isin(examples.NAMES)]
                .drop(columns=ID)
                .assign(arm=name, lg=lg)
            )
        for name in [
            "yprr",
            "tprr",
            "both",
            "rush_yprr",
            "rush_tprr",
            "rush_both",
            "all",
        ]:
            ref = "ypt" if name in ("yprr", "tprr", "both") else "rush_ypt"
            d = data[name].copy()
            q = data[ref]
            pd.testing.assert_frame_equal(
                d[K + ["pid", "old", "anchor"]], q[K + ["pid", "old", "anchor"]]
            )
            d["previous"] = q.new
            # Each contender supplies half the remaining career, replacing
            # the live half of the original expiry price. Same fixed offers.
            d["blend"] += q.blend - q.earned - 37 * q.balance
            r = scoring.pairs(d, reference="previous")
            for settle in ("blend", "market"):
                err.append(
                    [
                        lg,
                        ref,
                        name,
                        settle,
                        *scoring.rmse_change(d[d.anchor], settle, "previous", "new"),
                    ]
                )
                for label, book in [("all", r), ("mature", r[r.t <= 2019])]:
                    direct.append(
                        [lg, ref, name, settle, label, *scoring.decisions(book, settle)]
                    )
    pd.DataFrame(
        err, columns="league prior arm settle base new delta lo hi".split()
    ).to_csv(OUT / "incremental_error.csv", index=False, float_format="%.6f")
    keys = list(pd.read_csv(scoring.D / "decisions.csv").columns)[3:]
    pd.DataFrame(
        direct, columns=["league", "prior", "arm", "settle", "origins", *keys]
    ).to_csv(OUT / "incremental.csv", index=False, float_format="%.6f")
    pd.concat(prices, ignore_index=True).to_csv(
        OUT / "today.csv", index=False, float_format="%.5f"
    )


if __name__ == "__main__":
    a = pd.read_parquet(CACHE / "inputs.parquet")
    peers(a)
    for name in ARMS:
        if (
            "--reuse" not in sys.argv
            or not (CACHE / name / "lifetime_intervals.csv").exists()
        ):
            run(name, a)
    combine()
