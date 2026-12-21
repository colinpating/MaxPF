"""Small changes to the original ridge logits along specified evidence contrasts."""

from functools import lru_cache
from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import LinearConstraint, minimize
from scipy.special import expit

from fit.inseason.events import summarize


def evidence(idle, run, bench=0, previous=0, points=16):
    quiet = [0] * 8
    start = [1, 1, 32, points, 62, 1, 0, 1]
    cur = np.array([quiet] * idle + [start] * run + [quiet] * bench, float)
    prev = np.array([start] * previous, float).reshape(-1, 8)
    return summarize(cur, prev, 2 if bench else 1, False)


@lru_cache(maxsize=2)
def contrasts(returns=False):
    from fit.inseason.model import matrix

    left, right, slope = [], [], []

    def add(before, after, first):
        left.append(dict(**base, **before))
        right.append(dict(**base, **after))
        slope.append(first)

    for slot, h in product((1, 10), (1, 5)):
        base = {"slot": slot, "h": h, "age0": 23, "experience": 0}
        for idle, n, pts in product((4, 9, 13), range(4), (12, 16)):
            after = evidence(idle, n + 1, points=pts)
            for skip in (idle, idle + 1):
                add(evidence(skip, n, points=pts), after, True)
        for yr, idle, n in [(0, 9, 3), (1, 0, 2)]:
            base.update(experience=yr)
            for b in range(6):
                # A healthy bench week can't help. No statement about an injury.
                add(
                    evidence(idle, n, b + 1, 16 * yr),
                    evidence(idle, n, b, 16 * yr),
                    False,
                )
    if returns:
        # Vary both quality and prior experience. Constrain job transitions, never a particular player's price.
        start = [[1, 1, 32, 16, 62, 1, 0, 1]]
        quiet = [[0] * 8]
        relief = [[0, 1, 3, 0, 6, 1, 0, 1]]
        for h, yr, n, pts in product((1, 5), (0, 1), (2, 8), (8, 16)):
            base = {"slot": 1, "h": h, "age0": 23 + yr, "experience": yr}
            run = [[1, 1, 32, pts, 62, 1, 0, 1]] * n
            prev = np.array(run[:1] * (yr * 16), float).reshape(-1, 8)

            def snapshot(games, prev=prev):
                return summarize(np.array(games, float), prev, 1, False)

            for b in (0, 1, 4, 8):
                series = run + quiet * b
                current = snapshot(series)
                idle = snapshot(series + quiet)
                back = snapshot(series + start)
                add(idle, current, False)
                add(current, back, True)
                if b > 0:
                    add(snapshot(series + relief), current, False)
    d = matrix(pd.DataFrame(right), "role") - matrix(pd.DataFrame(left), "role")
    return np.column_stack([np.zeros(len(d)), d]), np.array(slope, float)


def constrained(x, y, w, sd, minimum, returns=False):
    # Change coordinates to approximately whiten the Hessian. This is still
    # the original ridge objective, including the unpenalized intercept.
    ridge = np.full(x.shape[1], 2.0)
    ridge[0] = 0.0
    hess = x.T @ ((0.2 * w)[:, None] * x) + np.diag(ridge)
    t = np.linalg.inv(np.linalg.cholesky(hess).T)
    z = x @ t
    delta, starts = contrasts(returns)
    a = (delta / np.r_[1.0, sd]) @ t
    norm = np.linalg.norm(a, axis=1)
    bound = minimum * starts

    def loss(u):
        eta = z @ u
        b = t @ u
        return (
            w @ (np.logaddexp(0, eta) - eta * y) + 0.5 * ridge @ (b * b),
            z.T @ (w * (expit(eta) - y)) + t.T @ (ridge * b),
        )

    result = minimize(
        loss,
        np.zeros(x.shape[1]),
        method="SLSQP",
        jac=True,
        constraints=LinearConstraint(a / norm[:, None], bound / norm, np.inf),
        options={"ftol": 1e-9, "maxiter": 200},
    )
    if not result.success or np.min(a @ result.x - bound) < -1e-7:
        raise RuntimeError(result.message)
    return t @ result.x
