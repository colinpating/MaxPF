"""Post-confirmation influence checks on the primary decision estimate."""

import numpy as np
import pandas as pd

from confirm4 import HOME, LG, RULES, SPECS, weekly
from continuous import book4, combine, forward, prepare


def run():
    w, _ = weekly(2025)
    rows = []
    results = pd.read_csv(HOME / "checks4.csv")
    for lg in LG:
        train, d, p = prepare("later", lg, w)
        pred, _ = forward(train, d, lg, SPECS)
        vals = combine(book4(d, p, pred, np.minimum(3 - d.year, 2025 - d.t)))
        for i, rule in enumerate(RULES):
            a = d[["entry", "player_id", "tier"]].assign(
                delta=vals[0][:, i], n=vals[1], changes=vals[2][:, i]
            )
            a = a[a.entry.between(2016, 2023) & a.n.gt(0)].copy()
            for name, group in [("primary", a), ("primary_tier1", a[a.tier.eq(1)])]:
                assets = group.groupby(["entry", "player_id"]).delta.mean()
                by_class = assets.groupby(level=0).mean()
                avg = by_class.mean()
                expected = results[
                    (results.lg == lg)
                    & (results.rule == rule)
                    & (results["sample"] == name)
                    & (results.metric == "decision")
                ].change.item()
                np.testing.assert_allclose(avg, expected, atol=1e-7)
                # Singleton class drops when its sole anchor is removed. Keep
                # peer books and learned coefficients fixed, as in the bootstrap.
                omissions = []
                for (entry, pid), val in assets.items():
                    n = len(assets.loc[entry])
                    if n == 1:
                        omissions.append(by_class.drop(entry).mean())
                    else:
                        omissions.append(
                            avg + (by_class[entry] - val) / (n - 1) / len(by_class)
                        )
                rows.append(
                    {
                        "lg": lg,
                        "rule": rule,
                        "sample": name,
                        "classes": len(by_class),
                        "players": len(assets),
                        "players_flipped": group[group.changes > 0].player_id.nunique(),
                        "class_gains": (by_class > 0).sum(),
                        "class_losses": (by_class < 0).sum(),
                        "avg": avg,
                        "omit_anchor_min": min(omissions),
                        "omit_anchor_max": max(omissions),
                        "min_matches": group.n.min(),
                        "median_matches": group.n.median(),
                    }
                )
    pd.DataFrame(rows).to_csv(HOME / "leverage4.csv", index=False, float_format="%.9g")


if __name__ == "__main__":
    run()
