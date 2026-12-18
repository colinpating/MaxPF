"""Robustness to overlapping player samples and to the pool of players on a page."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd
from score import boot, pairs


def check(g):
    err = g[["old", "new"]].values - g.y.values[:, None]
    print(
        len(g),
        "RMSE",
        np.sqrt((err**2).mean(0)).round(4),
        "bias",
        err.mean(0).round(4),
        "year CI",
        boot(err**2, g.start.values).flatten(),
    )
    print("net bias by pos and realized tail")
    by = (
        g.assign(delta=g.y - g["first"], error5=g.old - g.y, error10=g.new - g.y)
        .groupby("pos")[["delta", "tail", "error5", "error10"]]
        .mean()
    )
    print(by.round(4))
    # Collapse clusters before sampling to avoid constructing a giant count matrix.
    a = (
        pd.DataFrame(err**2, columns=["a", "b"])
        .assign(n=1, pid=g.player_id.values)
        .groupby("pid")[["a", "b", "n"]]
        .sum()
        .values
    )
    rng = np.random.default_rng(71)
    samples = []
    for _ in range(100):
        z = a[rng.integers(0, len(a), size=(100, len(a)))].sum(1)
        samples.append((np.sqrt(z[:, 1]) - np.sqrt(z[:, 0])) / np.sqrt(z[:, 2]))
    print("player clusters", len(a), np.percentile(np.concatenate(samples), [2.5, 97.5]))
    pairs(g)
    total = err[:, 1] ** 2 - err[:, 0] ** 2
    impact = g.assign(impact=total).groupby("player_id").impact.sum().nlargest(3)
    print("drop most costly three", total.sum(), impact.sum(), len(impact))
    o = g[~g.player_id.isin(impact.index)]
    print(np.sqrt(((o[["old", "new"]].values - o.y.values[:, None]) ** 2).mean(0)))


if __name__ == "__main__":
    for lg in ["sf", "1qb"]:
        v = pd.read_parquet(Path(sys.argv[1]) / f"vet_{lg}.parquet")
        d = v[v.start.between(2014, 2016)]
        for n, g in [
            ("all", d),
            ("top300", d[d.groupby("start").old.rank(ascending=False, method="first") <= 300]),
            ("established", d[d.exp >= 2]),
        ]:
            print(lg, n)
            check(g)
