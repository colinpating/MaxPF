"""Sensitivity only. One claimant per temporary free agent, even in donor counterfactuals."""

import numpy as np
import pandas as pd
from engine import PATH, Pool, T, frame, impacts
from score import estimates


def allocate(pool, owner, rng):
    weekly = np.broadcast_to(owner, pool.pts.shape).copy()
    for pos, rank in enumerate(pool.wa):
        free = np.flatnonzero((owner < 0) & (pool.p == pos))
        ordered = free[np.argsort(-pool.exp[:, free], kind="stable", axis=1)]
        first = max(0, rank - 6)
        agents = ordered[:, first : first + T]
        lottery = rng.random((pool.W, T)).argsort(axis=1)[:, : agents.shape[1]]
        weekly[np.arange(pool.W)[:, None], agents] = lottery
    return weekly


def run():
    rows = []
    for lg in ["sf", "1qb"]:
        frames = []
        for year in range(2015, 2026):
            p = Pool(lg, year)
            res = np.zeros((len(p.test), 3))
            count = []
            for j, own, target, opp in p.cases(150):
                weekly = allocate(
                    p, own, np.random.default_rng(701000 + year * 200 + j)
                )
                _, _, chosen, A, Z, dm = p.simulate(
                    weekly, players=p.test, target=target
                )
                idx = chosen[: p.reg]
                count.append(((idx >= 0) & (own[idx] < 0)).sum() / (T * p.reg))
                res += np.column_stack(
                    [impacts(A, Z, target, opp, np.full(T, -1, "i")), dm]
                )
            frames.append(frame(p, res / 150))
            rows.append({"lg": lg, "year": year, "pickup": np.mean(count)})
            print(lg, year, flush=True)
        rows.append(dict(lg=lg, year="all", **estimates(pd.concat(frames), lg)))
    pd.DataFrame(rows).to_csv(PATH / "wire.csv", index=False)


if __name__ == "__main__":
    run()
