import os
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
B = Path(os.environ["B"])
LG = ["sf", "1qb"]


def trades(d, cols):
    # Dollars throughout. Include both directions only if both anchors qualify.
    out = []
    for _, g in d.groupby("start"):
        q = g[cols].values
        y = g.truth.values
        diff = q[:, 0, None] - q[:, 0]
        ok = (np.abs(diff) <= np.maximum(37, 0.25 * q[:, 0, None])) & (
            g.player_id.to_numpy()[:, None] != g.player_id.to_numpy()
        )
        n = ok.sum(1)
        r = g[["start", "player_id", "pos"]].copy()
        r["pairs"] = n
        for i, k in enumerate(cols):
            moved = (np.sign(q[:, i, None] - q[:, i]) - np.sign(diff)) / 2
            r[k] = (moved * (y[:, None] - y) * ok).sum(1) / np.maximum(n, 1)
            r[k + "_flip"] = ((moved != 0) & ok).sum(1)
        out.append(r)
    return pd.concat(out).sort_index()


def check(g, cols, by="start"):
    # Paired changes, identical resampling of years. Secondary resample player IDs,
    # preserve checkpoints and the original year weights on observations.
    g = g.reset_index(drop=True)
    z = g[cols].values
    truth = g.truth.values[:, None]
    err = z - truth
    x = np.concatenate([err**2, err, z, z * z, truth, z * truth], axis=1)

    def stats(a):
        n = len(cols)
        slope = (a[:, 4 * n + 1 :] - a[:, 4 * n, None] * a[:, 2 * n : 3 * n]) / (
            a[:, 3 * n : 4 * n] - a[:, 2 * n : 3 * n] ** 2
        )
        return np.stack([np.sqrt(a[:, :n]), a[:, n : 2 * n], slope], axis=2)

    rng = np.random.default_rng(210126)

    def ci(keys, eq):
        idx, ids = pd.factorize(g[keys])
        m = np.zeros((len(ids), x.shape[1] + 1))
        w = np.ones(len(g)) if eq else 1 / g.groupby(by)[by].transform("size").values
        np.add.at(m, idx, np.column_stack([x * w[:, None], w]))
        if eq:
            m /= m[:, [-1]]

        def calc(y):
            return stats(y[:, :-1] / y[:, [-1]])

        p = calc(m.sum(0, keepdims=True))[0]
        r = np.concatenate(
            [
                calc(
                    rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), 200) @ m
                )
                for _ in range(25)
            ]
        )
        delta = r - r[:, 0:1]
        delta[:, :, 1] = abs(r[:, :, 1]) - abs(r[:, 0:1, 1])
        delta[:, :, 2] = abs(r[:, :, 2] - 1) - abs(r[:, 0:1, 2] - 1)
        return p, np.quantile(delta, [0.025, 0.975], axis=0)

    p, ci1 = ci(by, True)
    _, ci2 = ci("player_id", False)
    return pd.DataFrame(
        [
            dict(
                model=k,
                metric=label,
                n=len(g),
                old=p[0, j],
                new=p[i, j],
                lo=ci1[0, i, j],
                hi=ci1[1, i, j],
                plo=ci2[0, i, j],
                phi=ci2[1, i, j],
            )
            for i, k in enumerate(cols[1:], 1)
            for j, label in enumerate(["RMSE", "bias", "slope"])
        ]
    )


def gains(g, cols, by="start"):
    g = g[g.pairs > 0].copy()
    a = g.groupby(by)[cols].mean().values
    rng = np.random.default_rng(210126)
    c = rng.choice(a, (5000, len(a))).mean(1)
    u = g.assign(w=1 / g.groupby(by)[by].transform("size"))
    u[cols] = u[cols].multiply(u.w, axis=0)
    m = u.groupby("player_id")[cols + ["w"]].sum().values
    r = np.concatenate(
        [
            rng.multinomial(len(m), np.full(len(m), 1 / len(m)), 200) @ m
            for _ in range(25)
        ]
    )
    return pd.DataFrame(
        [
            dict(
                model=k,
                n=len(g),
                pairs=g.pairs.sum(),
                flips=g[k + "_flip"].sum(),
                gain=a[:, i].mean(),
                lo=np.quantile(c[:, i], 0.025),
                hi=np.quantile(c[:, i], 0.975),
                plo=np.quantile(r[:, i] / r[:, -1], 0.025),
                phi=np.quantile(r[:, i] / r[:, -1], 0.975),
            )
            for i, k in enumerate(cols)
        ]
    )
