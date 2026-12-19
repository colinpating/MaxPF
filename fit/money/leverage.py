"""Calendar checks at fixed team strength in the validation histories."""

import numpy as np
import pandas as pd
from sf_gap import fxdraw

from realism import MONEY, D, convert, deal, future, initial, replay


def intervention(q, own, fx):
    base, s, _, _ = q.play(own)
    rank = np.where(s[0] >= 0, q.exp[0, s[0]], 0).sum(1).argsort().argsort()
    # Add one point in every scoring week. Preassignment ensures elimination
    # does not select the denominator. Also test five points each week.
    t = np.tile(np.arange(12, dtype="i"), 2)
    delta = np.repeat([1, 5], 12)
    b = np.repeat(base[None], len(t), 0)
    z = b.copy()
    z[np.arange(len(t)), :, t] += delta[:, None]
    impact = replay.impact(b.round(4), z.round(4), t, fx, q.div) @ MONEY
    return pd.DataFrame(
        {"tier": np.tile(rank // 4, 2), "points": delta, "rate": impact / (delta * q.W)}
    )


def run():
    group = {}
    rows = []
    for fn in (initial, future):
        for _, h, hold, p in fn():
            if not hold:
                continue
            q = convert(p)
            key = group.setdefault(h, len(group))
            # Conditional rates, real opponents plus random schedules within divisions.
            fx = fxdraw(q, 96)
            for i in range(-2, 12):
                if i < 0:
                    own = q.own
                else:
                    own = deal(q, 81017 + p.y * 200 + i, "move:0.2:0.4")
                g = intervention(q, own, q.fx if i == -2 else fx)
                g["method"] = (
                    "schedule" if i == -2 else "roster" if i == -1 else "simulation"
                )
                rows.append(g.assign(year=p.y, family=key))
    z = pd.concat(rows, ignore_index=True)
    z.to_csv(D / "leverage.csv", index=False)
    print(z.groupby(["method", "points", "tier"]).rate.mean().unstack().round(2))
    print(z[z.points == 1].groupby(["year", "method"]).rate.mean().unstack().round(2))


if __name__ == "__main__":
    run()
