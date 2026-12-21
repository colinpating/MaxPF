"""Post-selection checks only. Never choose a correction on this comparison."""

import numpy as np
import pandas as pd
from displaced import p, c, fit, D
from medical import calc, panel, T


def yearly(d, old, new, cash, lg, model):
    x = []
    for j in range(5):
        a = d.t + j + 1 <= 2025
        ix = pd.MultiIndex.from_arrays([d.player_id[a], d.t[a] + j + 1])
        assert set(ix.get_level_values(1)).issubset(cash.index.get_level_values(1))
        x.append(
            pd.DataFrame(
                dict(
                    start=d.t[a],
                    player_id=d.player_id[a],
                    old=old[a, j],
                    new=new[a, j],
                    truth=cash.reindex(ix).fillna(0).values,
                )
            )
        )
    z = pd.concat(x)
    return c.check(z, ["old", "new"]).assign(lg=lg, arm=model)


def main():
    detail = []
    for lg in p.LG:
        d = p.data(lg, 2025)
        cash = d.set_index(p.KEY).cash
        h, z = calc(panel("later", lg), [("role", 1, 8, 1 / 32)])
        ix = h.pos.eq("RB")
        detail.append(
            yearly(
                h[ix],
                37 * T.book.arr(h[ix], "base"),
                37 * z[0, ix],
                cash,
                lg,
                "medical",
            )
        )
        v = p.panel(lg, 2024)
        book = v[v.t.ge(2021)].copy()
        names = ["seasonal", "marginal"]
        for t, g in book.groupby("t"):
            a, changes = fit(
                lg, v, d, t, [(m, "all", 500, 0.125) for m in names], [10, 10], 2021
            )
            q = (
                pd.DataFrame(changes * p.W[a.h.values - 1, None], index=a.row)
                .groupby(level=0)
                .sum()
            )
            book.loc[g.index, names] = (
                g.old.values[:, None] + q.reindex(g.index, fill_value=0).values
            )
            book.loc[g.index, "inc"] = g.old
            for h, b in a.groupby("h"):
                book.loc[b.row, "change" + str(h - 1)] = changes[a.h.eq(h), 1]
        z = book[book.kind.ne("pick")].copy()
        old = T.book.arr(z, "base") * 37
        detail.append(
            yearly(z, old, old + T.book.arr(z, "change"), cash, lg, "marginal")
        )
        # Keep peer eligibility and old comparator fixed, then difference the paired gains.
        pairs = c.trades(book, ["inc"] + names)
        pairs["increment"] = pairs.marginal - pairs.seasonal
        pairs["increment_flip"] = pairs.marginal_flip
        print(
            lg,
            c.gains(pairs.loc[z.index], names + ["increment"])
            .drop(columns=["flips"])
            .round(4),
        )
    pd.concat(detail).to_csv(D / "annual.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
