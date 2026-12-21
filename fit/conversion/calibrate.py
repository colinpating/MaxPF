"""Fit conversion choices without reading the two held-out forecast panels' labels."""

import numpy as np
import pandas as pd
from prepare import LG, NAMES, OUT, D, W, annual, discount


def objective(g, weight):
    weight = weight / weight.sum()
    y = g.v.to_numpy()
    x = g.par.to_numpy()
    denom = weight @ (y**2)

    def score(k, b):
        err = annual(x[None, :], np.atleast_1d(k)[:, None], g.pos.map(b).values) - y
        return ((err**2) @ weight + (err @ weight) ** 2) / denom

    return score


def choose(k, kr, b, r, v):
    grid = k * np.arange(70, 136) / 100
    w = 1 / v.groupby(["player_id", "season"]).h.transform("size").values
    assert (v.season == v.t + v.h).all()
    nfl = objective(v, w)
    rookie = objective(r, W[r.h - 1])
    assert grid[30] == k or np.isclose(grid[30], k)
    candidates = []
    for i, s in enumerate(grid):
        beta = discount(v, "par", s)
        loss = nfl(s, beta).item()
        row = loss + rookie(grid, beta)
        candidates.append(row)
    xy = np.array(candidates)

    def best(diagonal):
        return min(
            (xy[i, j], abs(i - 30) + abs(j - 30), i, j)
            for i in range(len(grid))
            for j in ([i] if diagonal else range(len(grid)))
        )[-2:]

    i, _ = best(True)
    j, h = best(False)
    shared = grid[i]
    half = (k + shared) / 2
    return {
        "live": (k, kr, b),
        "shared": (shared, shared, discount(v, "par", shared)),
        "separate": (grid[j], grid[h], discount(v, "par", grid[j])),
        "flat": (k, k, b),
        "half": (half, (kr + shared) / 2, discount(v, "par", half)),
    }


def run():
    rows = []
    for lg in LG:
        for mode, years in [
            ("archive", range(2015, 2022)),
            ("dated", range(2019, 2026)),
        ]:
            for t in years:
                k, kr, b, r, v, *_ = pd.read_pickle(OUT / f"{lg}-{mode}-{t}.pkl")
                models = choose(k, kr, b, r, v)
                assert list(models) == NAMES
                for name, (kv, ka, beta) in models.items():
                    rows.append(
                        dict(
                            league=lg,
                            book=mode,
                            start=t,
                            model=name,
                            nfl=kv * 37,
                            draft=ka * 37,
                            **beta,
                        )
                    )
            print(lg, mode, flush=True)
    pd.DataFrame(rows).to_csv(D / "rates.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    run()
