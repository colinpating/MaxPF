import sys

import numpy as np
import pandas as pd
from engine import PATH, Pool, T, frame, impacts, ledger


def simulate(lg, year, n, weight, mode):
    pool = Pool(lg, year)
    p = pool.test
    result = np.zeros((len(p), 3))
    rows = []
    for j, own, target, opp in pool.cases(n):
        own = pool.cluster(own, weight, year * 10000 + j)
        wa = pool.waivers(own)
        complete = year < 2026 and mode != "grid"
        kw = {"players": p, "target": target} if complete else {}
        base, mx, started, A, Z, dm = pool.simulate(
            own, wa, unique=mode == "dedup", **kw
        )
        d = pool.describe(own, base, mx, started, wa)
        if complete:
            result += np.column_stack(
                [impacts(A, Z, target, opp, np.full(T, -1, "i")), dm]
            )
            d.update(ledger(base, pool.reg, opp, np.full(T, -1, "i")))
            d["double"] = (
                (wa[np.arange(pool.W)[:, None], pool.p[p]] == p) & (pool.exp[:, p] > 0)
            ).sum() / len(p)
            d["shared"] = np.mean(
                [
                    np.sum((started[w, :, :, None] == wa[w]).any(1).sum(0) > 1)
                    for w in range(pool.reg)
                ]
            )
        rows.append(d)
    if complete:
        df = frame(pool, result / n)
        df.to_csv(PATH / f"{mode}_{lg}{year}.csv", index=False)
    return pd.DataFrame(rows).assign(lg=lg, year=year, weight=weight)


GRID = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
if __name__ == "__main__":
    mode = sys.argv[1]
    parts = []
    for lg in (
        ["1qb"]
        if mode == "grid"
        else ["1qb", "sf", "premium"]
        if mode == "base"
        else ["1qb", "sf"]
    ):
        for year in (
            [2025]
            if lg == "premium"
            else [2023, 2024]
            if mode == "grid"
            else range(2015, 2027)
        ):
            for weight in GRID if mode == "grid" else [float(sys.argv[2])]:
                parts.append(
                    simulate(lg, year, 60 if mode == "grid" else 150, weight, mode)
                )
            print(mode, lg, year, flush=True)
            pd.concat(parts).to_csv(PATH / (mode + "_summary.csv"), index=False)
