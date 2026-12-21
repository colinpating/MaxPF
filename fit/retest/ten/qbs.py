"""Remove non-starts from the scoring fit, retaining evidence about job security."""

from pathlib import Path
import sys, os, pickle
import pandas as pd
import numpy as np

D = Path(__file__).resolve().parent
X = Path(os.environ["X"])
F = D.parents[1]
sys.path[:0] = [
    str(F / "sf_qb"),
    str(F / "young_qb"),
    str(F.parent),
    str(Path(os.environ["PROS"]) / "explore/payout"),
]
import relief as r, trial


def run(stage):
    g = r.grid(stage == "early")
    jobs = pd.read_parquet(r.Y / f"roles-{stage}.parquet").set_index(
        ["t", "player_id", "h"]
    )
    with open(r.Y / f"{stage}.pkl", "rb") as f:
        pars = pickle.load(f)
    for lg in r.LG:
        orig = pd.read_pickle(Path(os.environ["BOOK"]) / f"{lg}-{stage}.pkl")
        d = trial.features(orig, 14)
        d = d[d.pos.eq("QB") & d.kind.ne("pick")].reset_index(drop=True)
        d = d[(d.ns >= 3) | d.exp.le(2)].copy()
        out = []
        for t, q in d.groupby("t"):
            q = q.copy()
            mask = (q.exp <= 2) & q.starts.isna()
            q = q[~mask]
            tr = g[g.t + g.h < t]

            def runfit(n, wt=0.75):
                params = list(pars[lg, t])
                if params[-1]:
                    params[-1] = dict(params[-1], weight=wt)
                return r.fit(q, tr, n, r.om.RULE[lg][0], t, params, jobs.loc[t])

            z = runfit(0)
            w = np.tile(q.weight.values[:, None], (1, 5))
            w[q.exp.eq(2), 4] = 0
            inc = r.book.arr(q, "base")
            for k in [10, 20, 100]:
                alt = runfit(k)
                q["rel" + str(k)] = ((alt - z) * (1 - w)) @ r.W * 37
            for k in [0.5, 0.625, 0.875, 1]:
                q["job" + str(k)] = (runfit(0, k) @ r.W) / (z @ r.W).clip(min=1e-10)
            np.testing.assert_allclose(runfit(0, 0.75), z, atol=1.0e-8)
            assert q.job1.between(0.5, 1.34).all()
            rebuilt = z * (1 - w) + r.book.arr(q, "p") * w
            assert np.abs(rebuilt - inc).max() < 0.012
            print(lg, t, "max error", np.abs(rebuilt - inc).max(), flush=True)
            out.append(
                q[
                    ["t", "player_id", "rel10", "rel20", "rel100"]
                    + [k for k in q if k.startswith("job")]
                ]
            )
        pd.concat(out).to_pickle(X / f"pass-{stage}-{lg}.pkl")


if __name__ == "__main__":
    for stage in ["early", "later"]:
        run(stage)
