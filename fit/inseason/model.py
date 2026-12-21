"""Pooled cut and horizon estimates. A forecast takes evidence only, never the cut number."""

import os
import sys
from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

from fit.inseason.baseline import WORK
from fit.young_qb.roles import logistic

SHAPE = os.environ.get("INSEASON_SHAPE") == "1"
GRID = list(product(["shape"] if SHAPE else ["role", "full"], [2, 12, 64]))
if os.environ.get("INSEASON_LOCAL") == "1":
    GRID = list(product(["local"], [0, 4, 10]))
if os.environ.get("INSEASON_RETURNS") == "1":
    GRID = list(product(["return"], [0, 4, 10]))
PARTS = ["share_y", "first_y", "survive", "conditional"]


def matrix(d, family):
    cap = np.log(301 / d.slot.clip(1, 300)) / 5.7
    a = (d.age0 - 26) / 10
    youth = np.exp(-d.experience.clip(lower=0) / 2)
    h = (d.h - 1) / 4
    if family == "shape":
        # Positive basis on [1,5] lets evidence persist differently at each
        # endpoint without allowing its sign to reverse between them.
        cap = np.log(309 / (9 + d.slot.clip(1, 300))) / 3.4
        free = [a, (a - 0.4).clip(lower=0), youth, d.listed, d.absences, d.snap_seen]
        other = [*free, h, h * h, *[u * h for u in free]]
        assert len(other) == 14
        strong = [
            cap,
            cap * youth,
            d.ew,
            d.last,
            d.recent,
            d.score,
            d.depth,
            d.prior / 16,
            d.starts / 16,
            d.held,
            d.share,
            d.db,
            d.snap_starts,
            (d.starts - d.team_games) / 16,
            -d.relief,
            d.ew * youth,
            d.prior * youth / 16,
            d.opportunity * d.held / 16,
        ]
        terms = other + [u * v for u in strong for v in (h, 1 - h)]
        return np.column_stack(terms)
    core = [
        cap,
        a,
        (a - 0.4).clip(lower=0),
        youth,
        d.prior / 16,
        d.starts / 16,
        d.recent,
        d.ew,
        d.last,
        d.team_games / 16,
        d.opportunity / 16,
        d.share,
        d.held,
        d.appear / 16,
        d.previous_games / 16,
        d.score,
    ]
    if family == "full":
        core.extend(
            [
                d.depth,
                d.listed,
                d.pace,
                d.db,
                d.relief,
                d.snap_starts,
                d.snap_seen,
                d.absences,
                d.medical * 1.0,
            ]
        )
    terms = [
        *core,
        h,
        h * h,
        *[x * h for x in core],
        cap * youth,
        cap * d.ew,
        d.ew * d.score,
        youth * d.score,
        d.ew * youth,
        d.ew * cap * youth,
        d.team_games * d.ew / 16,
        cap * youth * d.team_games / 16,
    ]
    x = np.column_stack(terms)
    assert np.isfinite(x).all()
    return x


def weight(d):
    return 1 / d.groupby(["player_id", "finish"]).h.transform("size").to_numpy()


def labeled(d, labels):
    frame = d.loc[d.index.repeat(5)].reset_index(drop=True)
    frame["h"] = np.tile(np.arange(1, 6), len(d))
    frame["finish"] = frame.t + frame.h
    u = frame.merge(labels, on=["player_id", "finish"], how="left", validate="m:1")
    cols = ["opener", "starts_y", "games_y", "points_y"]
    u.loc[u.finish <= 2025, cols] = u.loc[u.finish <= 2025, cols].fillna(0)
    return u


def bounded(x, y, w, pen):
    ridge = np.full(x.shape[1], float(pen))
    ridge[0] = 0.0

    def loss(b):
        a = x @ b
        return (
            w @ (np.logaddexp(0, a) - a * y) + 0.5 * ridge @ (b * b),
            x.T @ (w * (expit(a) - y)) + ridge * b,
        )

    free = 15
    r = minimize(
        loss,
        np.zeros(x.shape[1]),
        jac=True,
        method="L-BFGS-B",
        bounds=[(None, None)] * free + [(0.0, None)] * (x.shape[1] - free),
        options={"maxiter": 500, "ftol": 1e-10},
    )
    if not r.success:
        raise RuntimeError(r.message)
    return r.x


def learn(frame, origin, family, pen):
    # Label availability is enforced before scaling, reweighting or any fit.
    train = frame[frame.finish < origin]
    assert train.finish.max() < origin and train.finish.max() <= 2025
    x = matrix(train, family)
    mu, sd = x.mean(axis=0), x.std(axis=0).clip(0.1)
    x = np.ascontiguousarray(np.column_stack([np.ones(len(x)), (x - mu) / sd]))
    g = train.games_y.to_numpy()
    w = weight(train)
    solver = bounded if family == "shape" else logistic
    if family in ("local", "return"):
        from fit.inseason.local import constrained

        def solver(x, y, w, pen):
            return constrained(x, y, w, sd, pen / 100, family == "return")

    co = np.stack(
        [
            solver(x, np.asarray(y, float), v, pen)
            for y, v in [
                (train.starts_y, w),
                (train.opener, w),
                (g > 0, w),
                ((g - 1) / 16, w * (g > 0)),
            ]
        ]
    )
    return (family, mu, sd, co)


def predict(d, pars):
    family, mu, sd, co = pars
    return expit(
        np.column_stack([np.ones(len(d)), (matrix(d, family) - mu) / sd]) @ co.T
    )


def code(family, pen):
    return f"{family}{pen}"


def history():
    return labeled(
        pd.read_parquet(WORK / "evidence.parquet"),
        pd.read_parquet(WORK / "targets.parquet"),
    )


def fit_all(today):
    hist = history()
    d = (
        labeled(
            pd.read_parquet(WORK / "current.parquet"),
            pd.read_parquet(WORK / "targets.parquet"),
        )
        if today
        else hist
    )
    for t in [2026] if today else range(2015, 2025):
        print("job fits", t, flush=True)
        z = d[d.t == t].copy()
        for family, pen in GRID:
            params = learn(hist, t, family, pen)
            z[[code(family, pen) + k for k in PARTS]] = predict(z, params)
        z.to_parquet(WORK / f"pred{t}.parquet", index=False)


if __name__ == "__main__":
    fit_all("--today" in sys.argv)
