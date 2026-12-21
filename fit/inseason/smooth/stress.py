"""Frozen Week 14 sweep plus a separate counterfactual DNP. DNPs are news."""

import numpy as np
import pandas as pd

from fit.inseason.smooth.clocks import blended, metrics
from fit.inseason.smooth.forecast import OUT, S, intervene, om, path, price, state


def price_at(z, x, lg, clock, facts, tag):
    # W14 coefficients below are the common money scale. A calendar argument
    # can only reach the job and prior steps, tested independently here.
    v = price(z, intervene(z, x, tag, clock, facts), lg, 14)
    return blended(z, v, path(z, clock, True))


def frozen(lg):
    z = pd.read_parquet(S / f"z-{lg}-14.parquet")
    x = dict(np.load(S / f"x-{lg}-14.npz"))
    for mode, tag in [("K", "full"), ("AB", "stack")]:
        previous = price_at(z, x[mode], lg, 0, 14, tag)
        high = np.zeros(len(z))
        for clock in range(1, 19):
            now = price_at(z, x[mode], lg, clock, 14, tag)
            high = np.maximum(high, abs(now - previous))
            previous = now
        np.testing.assert_allclose(high, 0, atol=1e-9)
        print("W14 fixed", lg, tag, len(z), high.max(), flush=True)


def dnp(lg):
    for w in [0, 1, 3, 7, 13]:
        d = pd.read_parquet(S / f"z-{lg}-{w}.parquet")
        ix = (d.t < 2026) & (d.g + d.prev >= 4) & (d.off == 0)
        z = d[ix].reset_index(drop=True)
        # Keep the role report and targets untouched, including QB job status.
        nxt = z.assign(slates=z.slates + 1)
        for mode, tag in [("K", "full"), ("AB", "stack")]:
            a = price_at(z, state(z, lg, mode), lg, w, w, tag)
            b = price_at(nxt, state(nxt, lg, mode), lg, w + 1, w, tag)
            q = z.assign(prior=a, after=b, w=w + 1)
            yield dict(lg=lg, from_week=w, **metrics(q, tag, "prior", "after"))


if __name__ == "__main__":
    for lg in om.RULE:
        frozen(lg)
    pd.DataFrame([row for lg in om.RULE for row in dnp(lg)]).to_csv(
        OUT / "dnp.csv", index=False, float_format="%.3f"
    )
