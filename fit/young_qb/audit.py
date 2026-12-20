"""Independent accounting, role trajectories and concentration checks after the freeze."""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from pricing import FORMATS, HERE, K, W, Y, book, panel
from roles import RAW, features
from score import RULES


def all_young():
    f, label = features(2025)
    # Dec 1 approximate age at snapshot, including quarterbacks beyond the third NFL season.
    sample = f[f.t.between(2016, 2020) & (f.age0 * 10 + 26 + 0.25 < 27)].copy()
    for h in [1, 5]:
        a = label[label.h == h].set_index("ix")
        for key in ("wk1", "actual", "actual_starts"):
            sample[key + str(h)] = a[key]
    for group, sub in [
        ("all", sample),
        ("recent3", sample[sample.recent >= 0.75]),
        ("reserve", sample[sample.recent == 0]),
    ]:
        assert sub.actual5.notna().all()
        for lg in FORMATS:
            ca = (
                pd.read_csv(K / f"replay_payout_{lg}.csv")
                .set_index(["pid", "season"])
                .cash
            )
            r = {
                "lg": lg,
                "group": group,
                "players": sub.player_id.nunique(),
                "checkpoints": len(sub),
            }
            for h in [1, 5]:
                start = sub["actual_starts" + str(h)]
                r["wk1_" + str(h)] = sub["wk1" + str(h)].mean()
                r["games" + str(h)] = sub["actual" + str(h)].mean()
                r["starts" + str(h)] = start.mean()
                r["zero" + str(h)] = (start == 0).sum()
                r["eight" + str(h)] = (start >= 8).sum()
                money = (
                    ca.reindex(pd.MultiIndex.from_arrays([sub.player_id, sub.t + h]))
                    .fillna(0)
                    .values
                )
                r["payout" + str(h)] = money.mean()
                r["cash_if_eight" + str(h)] = money[start >= 8].mean()
                if h == 1:
                    money1 = money
                else:
                    r["higher"] = int((money > money1).sum())
                    r["lower"] = int((money < money1).sum())
                    r["earlier_cash_same_eight"] = money1[start >= 8].mean()
            yield r


def coverage(lg, stage):
    end = 2015 if stage == "early" else 2025
    confirmed = 2009 if stage == "early" else 2016
    d, p = panel(stage, lg)
    d = d[d.entry.between(confirmed, confirmed + (5 if stage == "early" else 6))]
    cal = pd.read_csv(K / f"replay_payout_{lg}.csv")
    if stage == "early":
        cal = pd.concat(
            [cal]
            + [
                pd.read_csv(Path(os.environ["OLD"]) / f"{lg}{t}.csv")
                for t in range(2010, 2015)
            ]
        )
    cal = cal[cal.season <= end].set_index(["pid", "season"]).cash
    seen = (
        pd.concat(
            [
                pd.read_parquet(
                    RAW / f"stats_player_week_{t}.parquet",
                    columns=["player_id", "season", "week", "fantasy_points_ppr"],
                    filters=[
                        ("week", "<=", 16 if t <= 2020 else 17),
                        ("season_type", "=", "REG"),
                    ],
                )
                for t in range(confirmed + 1, end + 1)
            ]
        )
        .groupby(["player_id", "season"])
        .fantasy_points_ppr.agg(["size", "sum"])
    )
    latest = seen.xs(end, level=1)
    for kind, q in [("anchor", d), *p.groupby("kind")]:
        cash = np.zeros(len(q))
        unique = set()
        active, missing, points = 0, 0, 0
        for t in range(confirmed + 1, end + 1):
            a = q.pid.map(cal.xs(t, level=1))
            cash += a.fillna(0).values * (q.t < t) * 1.08 ** (q.t + 1 - t)
            ids = set(q.pid[q.t < t])
            current = seen.xs(t, level=1)
            played = ids.intersection(current.index)
            miss = played - set(cal.xs(t, level=1).index)
            active += len(played)
            missing += len(miss)
            points += current.loc[list(miss), "sum"].sum()
            unique.update(q.pid[(q.t < t) & a.notna()])
        np.testing.assert_allclose(q.paidcash * 37, cash, atol=1e-8)
        unquoted = q[~q.marked].drop_duplicates("pid")
        yield {
            "stage": stage,
            "lg": lg,
            "group": kind,
            "rows": len(q),
            "players": q.pid.nunique(),
            "paid": len(unique),
            "active_seasons": active,
            "missing_cash": missing,
            "missing_ppr": points,
            "unquoted": len(unquoted),
            "unquoted_played": unquoted.pid.isin(latest.index).sum(),
            "unquoted_four": (unquoted.pid.map(latest["size"]) >= 4).sum(),
        }


def influence(lg):
    d = (
        pd.read_parquet(Y / f"{lg}-diagnostic.parquet")
        .query("2016<=entry<=2022")
        .copy()
    )
    assert d.starter.notna().all()
    table = pd.read_csv(HERE / "checks.csv")
    main = table[(table.lg == lg) & (table["sample"] == "lifetime")]
    for rule in RULES:
        gains = d.groupby(["entry", "name"])[rule + "_gain"].mean()
        by = gains.groupby(level=0)
        mean = by.mean().mean()
        leave = mean - (gains - by.transform("mean")) / (by.transform("size") - 1) / 7
        row = main[main.rule.eq(rule)].set_index("metric")
        np.testing.assert_allclose(row.loc["decision", "change"], mean, atol=1e-5)
        print(
            lg,
            rule,
            "omit an anchor",
            leave.idxmin(),
            leave.min().round(3),
            leave.idxmax(),
            leave.max().round(3),
        )
        for year, g in d.groupby("entry"):
            rank = (
                g.groupby("year")
                .apply(
                    lambda r, rule=rule: (
                        spearmanr(r[rule], r.total).statistic
                        - spearmanr(r.live, r.total).statistic
                    ),
                    include_groups=False,
                )
                .mean()
            )
            yield {
                "lg": lg,
                "rule": rule,
                "entry": year,
                "players": g.player_id.nunique(),
                "gain": by.mean().at[year],
                "omit_min": leave.loc[year].min(),
                "omit_max": leave.loc[year].max(),
                "rank_change": rank,
            }
    print(lg, "active snapshot/total", d.snaprows.sum(), d.stats_n.sum())
    print(
        lg,
        "mean paid and terminal",
        book.weights(d.reset_index(drop=True))[0][0]
        @ d[["realized", "remaining"]].values,
    )


def desk():
    if "DESK" not in os.environ:
        return
    for lg in FORMATS:
        path = Path(os.environ["DESK"]) / f"values-{lg}.json"
        a = pd.DataFrame(json.loads(path.read_text())["assets"])
        g = a[a.p.eq("QB") & a.age.lt(27) & a.t.notna()]
        assert (g.t.map(lambda u: u[4] / W[4] < u[0])).all()
        print(lg, "all decline in published sample", len(g))
        now = pd.read_csv(HERE / "now.csv").query("lg==@lg")
        for r in now.itertuples():
            val = g[g.n == r.name].t.item()
            assert round(sum(val) * 37) == r.desk_live, (r.name, val, r.desk_live)


if __name__ == "__main__":
    for name, rows in [
        ("under27", all_young()),
        (
            "coverage",
            (r for s in ["early", "later"] for lg in FORMATS for r in coverage(lg, s)),
        ),
        ("influence", (r for lg in FORMATS for r in influence(lg))),
    ]:
        out = pd.DataFrame(rows)
        if name == "influence":
            stats = pd.read_csv(HERE / "checks.csv")
            for (lg, key), g in out.groupby(["lg", "rule"]):
                test = stats[
                    (stats.lg == lg)
                    & (stats.rule == key)
                    & (stats["sample"] == "lifetime")
                    & (stats.metric == "spearman")
                ].change.item()
                np.testing.assert_allclose(g.rank_change.mean(), test, atol=1e-5)
        out.to_csv(HERE / f"{name}.csv", index=False, float_format="%.5f")
    desk()
