"""Same controlled job experiment as PR 54. No quarterback stats or priors change."""

import json

import numpy as np
import pandas as pd

from fit.inseason.checkpoints import events, history, learn, legacy_scenarios
from fit.inseason.smooth.clocks import blended
from fit.inseason.smooth.forecast import (
    BASES,
    OUT,
    PLUS,
    ROLES,
    WORK,
    S,
    om,
    path,
    price,
    starter,
)


def scenarios():
    choice = json.loads((WORK / "choices.json").read_text())[-1]
    assert choice["rule"] == "return0" and choice["trust"] == 1
    a = pd.read_parquet(WORK / "forecasts.parquet").query(
        't==2026 and name=="Fernando Mendoza"'
    )
    return legacy_scenarios(events(a, learn(history(), 2026, "return", 0), choice))


def apply(x, d, jobs):
    v = x.copy()
    if not d.medical.iloc[0]:
        if jobs:
            v[0, :, 0] = d.new_surv
            v[0, :, 1] = (d.new_cond - 1) / 16
        else:
            v[0, :, 0], v[0, :, 1] = starter.exposure(
                v[0, :, 0], v[0, :, 1], (d.old_surv * d.old_cond).values
            )
    return v


def audit(lg, q):
    d = pd.read_parquet(S / f"z-{lg}-14.parquet")
    raw = dict(np.load(S / f"x-{lg}-14.npz"))
    ix = d.index[d.name.eq("Fernando Mendoza") & (d.t == 2026)]
    assert len(ix) == 1
    z = d.loc[ix].reset_index(drop=True)
    for scenario, h in q.groupby("scenario", sort=False):
        for mode in BASES:
            for m in [mode] + ([PLUS[mode], ROLES[mode]] if mode in PLUS else []):
                v = apply(raw[mode][ix], h, m in ROLES.values())
                weight = path(z, 14, m in ("stack", "full") or m in PLUS.values())
                cost = blended(z, price(z, v, lg, 14), weight)[0]
                yield {
                    "lg": lg,
                    "scenario": scenario,
                    "method": m,
                    "games": v[0, 0, 0] * (1 + 16 * v[0, 0, 1]),
                    "price": cost,
                }


if __name__ == "__main__":
    q = scenarios()
    output = pd.DataFrame(row for lg in om.RULE for row in audit(lg, q))
    ref = pd.read_csv(OUT.parent / "returns/news.csv")
    for m, c in [("live", "old_price"), ("jobs", "price")]:
        np.testing.assert_allclose(
            output.loc[output.method == m, "price"], ref[c], atol=0.01
        )
    output.to_csv(OUT / "news.csv", index=False, float_format="%.5f")
