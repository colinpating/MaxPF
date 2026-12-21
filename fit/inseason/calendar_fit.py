"""Cache chronological NFL fits per cut outside Git. Never train on 2026."""

import os
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from fit.inseason.baseline import K, om, weekly

ROOT = Path(os.environ.get("SWEEP", "/tmp/all-clock"))


def capture(b, lg, k):
    # Reuse the exact chronological fits already made by discounts.
    # Cache parameters only for the diagnostic, never in the refresh.
    fits = {}
    fit, project = om.fit, om.project

    def run(b, league, t):
        cs = []

        def collect(x, y, w, ridge):
            ans = fit(x, y, w, ridge)
            cs.append(ans)
            return ans

        with patch.object(om, "fit", collect):
            p = project(b, league, t)
        if t >= 2015:
            assert len(cs) == 16
            fits[t] = np.stack(cs).reshape(4, 4, -1)
        return p

    with patch.object(om, "project", run):
        beta = om.discounts(b, lg, k)
    # 2025 has no later label. Synthetic h=1 used only to invoke project.
    for t in [2025, 2026]:
        pred = b[b.t == 2026].copy()
        pred["t"] = t
        run(pd.concat([b[b.t < t], pred], ignore_index=True), lg, t)
    return fits, beta


def run():
    ROOT.mkdir(exist_ok=True, parents=True)
    history = weekly()
    cur = pd.read_csv(K / "current/dynasty_title.csv")
    for w in [14, *[j for j in range(18) if j != 14]]:
        print("fit", w, flush=True)
        path = ROOT / f"fit{w}.npz"
        if path.exists():
            continue
        with patch.object(om, "weekly", lambda: history):
            b, whole = om.panel(w, cur, expanded=True)
        b = b[b.g + b.prev >= 4].copy()
        store = {}
        for lg in ("sf", "1qb"):
            k = om.rate(whole, lg)
            fits, beta = capture(b, lg, k)
            store[lg + "k"] = k
            store[lg + "beta"] = [beta[p] for p in om.POS]
            for t, c in fits.items():
                store[lg + str(t)] = c
                tr = b[b.t + b.h < t]
                r = om.RULE[lg][0]
                m = tr["total" + r] / np.maximum(tr.games, 1) - tr.pos.map(om.LV[r])
                store[lg + str(t) + "cap"] = (
                    (m.groupby(tr.pos).max() + 1).clip(lower=24).loc[om.POS].values
                )
        np.savez(path, **store)


if __name__ == "__main__":
    run()
