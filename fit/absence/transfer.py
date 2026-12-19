"""Extra predictive check after the primary test. Does adding reasons travel across eras?"""

import numpy as np
import pandas as pd
from book import weights
from reasons import HOME, LEAGUES, evidence, panel


def errors(dev, test, columns):
    x, y = evidence(dev, "early")
    z, truth = evidence(test, "later")
    x = x[:, :columns]
    z = z[:, :columns]
    mean = x.mean(axis=0)
    intercept = y.mean()
    for year in dev.entry.unique():
        m = dev.entry.eq(year).to_numpy()
        x[m] -= x[m].mean(axis=0)
        y[m] -= y[m].mean()
    std = x.std(axis=0)
    std[std < 1e-8] = 1
    x = x / std
    coef = np.linalg.solve(x.T @ x + 10 * np.eye(columns), x.T @ y)
    return intercept + (z - mean) / std @ coef - truth


def transfer(lg):
    train, _ = panel("early", lg)
    later, _ = panel("later", lg)
    later = later[(later.year == 1) & later.entry.le(2023)].reset_index(drop=True)
    err = np.zeros((len(later), 2))
    for pos, test in later.groupby("pos"):
        dev = train[(train.pos == pos) & (train.year == 1)]
        err[test.index] = np.column_stack([errors(dev, test, n) for n in (8, 13)])
    for pos in ["all", *later.pos.unique()]:
        g = later if pos == "all" else later[later.pos == pos]
        rmse = [
            np.sqrt(w @ np.square(err[g.index]))
            for w in weights(g.reset_index(drop=True))
        ]

        def bounds(a):
            return np.quantile(a[1:, 1] - a[1:, 0], [0.025, 0.975])

        yield [lg, pos, len(g), *rmse[0][0], *bounds(rmse[0]), *bounds(rmse[1])]


if __name__ == "__main__":
    pd.DataFrame(
        [r for lg in LEAGUES for r in transfer(lg)],
        columns=[
            "format",
            "pos",
            "n",
            "control",
            "reasons",
            "class_lo",
            "class_hi",
            "player_lo",
            "player_hi",
        ],
    ).to_csv(HOME / "transfer.csv", index=False, float_format="%.4f")
