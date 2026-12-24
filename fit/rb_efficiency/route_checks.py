"""Proxy quality, matched changes versus yards per target and direction."""

from ast import literal_eval
import pandas as pd
import numpy as np
from fit.rb_efficiency.routes import CACHE, OUT, ID
from fit.rb_efficiency.route_study import ARMS, ROUTES
from fit.rb_efficiency.panel import K, ROLE
from fit.rb_efficiency.scoring import rmse_change
from fit.rb_efficiency.workload import setup, fit_fold, GRID, PEN, LIMIT


def rates(a):
    q = pd.read_parquet(CACHE / "snaps.parquet")
    q = q[(q.t >= 2016) & (q.t <= 2025) & q.week.le(14)].merge(
        a[a.week == 14][K], on=K, validate="m:1"
    )
    print(
        "matched snaps",
        q[q.valid].offense_snaps.sum() / q.offense_snaps.sum(),
        q.valid.sum(),
        len(q),
    )
    v = (
        q[q.valid]
        .groupby(K)[["receiving_yards", "targets", "routes", "simple", "actual"]]
        .sum()
    )
    rows = []
    # This screen is solely for measuring rate agreement away from zero.
    for n in (1, 50, 150):
        s = v[(v.actual >= n) & (v.routes > 0)]
        for k in ["receiving_yards", "targets"]:
            actual = s[k] / s.actual
            for proxy in ["simple", "routes"]:
                hat = s[k] / s[proxy]
                err = hat - actual
                rows.append(
                    [
                        n,
                        k,
                        proxy,
                        len(s),
                        err.mean(),
                        err.abs().mean(),
                        hat.corr(actual),
                    ]
                )
    pd.DataFrame(rows, columns="minDB metric estimator n bias mae corr".split()).to_csv(
        OUT / "validation_rates.csv", index=False, float_format="%.6f"
    )


def extra(a):
    diffs = []
    direction = []
    for name, metrics in ARMS.items():
        if not set(metrics).intersection(ROUTES):
            continue
        oldname = "rush_ypt" if len(metrics) > 2 else "ypt"
        old = pd.read_parquet(CACHE / oldname / "pred.parquet")
        new = pd.read_parquet(CACHE / name / "pred.parquet")
        pd.testing.assert_frame_equal(old[K + ["week", "h"]], new[K + ["week", "h"]])
        for h in (1, 2, 3):
            m = (new.t >= 2016) & (new.targetYear <= 2025) & new.h.eq(h)
            for k in ROLE:
                g = new[m].assign(prior=old.loc[m, k + "1"])
                diffs.append(
                    [name, oldname, k, h, len(g), *rmse_change(g, k, "prior", k + "1")]
                )
            now = new[(new.t == 2026) & new.h.eq(h)]
            k = GRID.index(literal_eval(now.rule.iat[0]))
            j = PEN.index(now.pen.iat[0])

            def effect(data):
                base, cloud, pay = fit_fold(
                    data, setup(data, metrics), h, 2026, 15, metrics
                )
                z, models = cloud[k]
                return (np.clip(base[j] + z @ models[j][0], 0, LIMIT) - base[j]) @ pay

            ref = effect(a)
            np.testing.assert_allclose(
                ref, now[["sfDelta", "1qbDelta"]].values, atol=1e-9
            )
            for key, move in [("yprr", 0.25), ("tprr", 0.05)]:
                if key not in metrics:
                    continue
                inp = a.copy()
                inp.loc[inp.t == 2026, key] += move
                gain = effect(inp) - ref
                assert gain.min() >= -1e-10
                direction.append(
                    [
                        name,
                        h,
                        key,
                        move,
                        gain.min(),
                        gain.max(),
                        (gain[:, 0] > 1e-9).sum(),
                        gain[:, 0].mean(),
                        gain[:, 1].mean(),
                    ]
                )
    pd.DataFrame(
        diffs, columns="arm previous metric h n base new delta lo hi".split()
    ).to_csv(OUT / "incremental_workload.csv", index=False, float_format="%.8f")
    pd.DataFrame(
        direction,
        columns="arm h rate change minPAR maxPAR gains sfMean oneMean".split(),
    ).to_csv(OUT / "direction.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    data = pd.read_parquet(CACHE / "inputs.parquet")
    rates(data)
    extra(data)
