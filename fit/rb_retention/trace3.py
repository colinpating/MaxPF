"""Descriptive after confirmation. Attribute the primary decision changes by volume."""

import numpy as np
import pandas as pd

from confirm3 import RULES, quotes
from evaluate_retention import weights
from opportunity import UNIT, panel
from study import HOME, LG, book


def run():
    d, p = panel("later")
    rows = []
    for lg in LG:
        g = d[
            d.lg.eq(lg) & d.entry.le(2023) & d.year.eq(1) & d.pos.isin(["TE", "RB"])
        ].reset_index(drop=True)
        peers = p[p.lg.eq(lg) & p.t.isin(g.t)]
        gain, count, flips, b, z, _y = book(g, peers, 2, quotes(g))
        use = count > 0
        m = g[use].reset_index(drop=True)
        u = m.current / m.pos.map(UNIT)
        cls, ply = weights(m)
        for pos in ("RB", "TE"):
            for label, mask in {
                "zero": u == 0,
                "low": (u > 0) & (u < 0.25),
                "regular": u >= 0.25,
            }.items():
                mask = (mask & m.pos.eq(pos)).values
                for i, rule in enumerate(RULES):
                    val = gain[use, i] * mask
                    lo, hi = np.quantile(cls[1:] @ val, [0.025, 0.975])
                    plo, phi = np.quantile(ply[1:] @ val, [0.025, 0.975])
                    rows.append(
                        {
                            "lg": lg,
                            "pos": pos,
                            "band": label,
                            "rule": rule,
                            "players": mask.sum(),
                            "flips": flips[use, i][mask].sum(),
                            "mean_quote_change": (z[use, i] - b[use])[mask].mean(),
                            "contribution": cls[0] @ val,
                            "lo": lo,
                            "hi": hi,
                            "plo": plo,
                            "phi": phi,
                        }
                    )
    out = pd.DataFrame(rows)
    out.to_csv(HOME / "trace3.csv", index=False, float_format="%.9g")
    print(out[out.rule.eq("A")].round(3).to_string(index=False))


if __name__ == "__main__":
    run()
