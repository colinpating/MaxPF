"""Add descriptive interval diagnostics without changing the earlier competitions."""

import sys
from score import np, pd, review, save, D

sys.path.insert(0, str(D.parent / "shortlist"))
from medical import T, calc, panel
import displaced as s
from nfl import paired


def main():
    p = s.p
    rows = []
    examples = []
    for lg in T.LG:
        v = panel("later", lg)
        h, z = calc(v, [("role", 1, 8, 1 / 32)])
        v["old"] = T.book.arr(v, "base") @ T.W * 37
        v["new"] = v.old
        v["earned"] = v.paidcash * 37
        v["truth"] = v.earned + 37 * v.balance
        v.loc[T.mask(v, "return"), "new"] = z[0] @ T.W * 37
        a = paired(v[T.mask(v, "return") & v.pos.eq("RB")], v)
        a["name"] = a.player_id.map(p.info().display_name)
        rows.append(review(a, "med", lg, "shortlist"))
        examples.append(a.assign(id="med", lg=lg))
        v = p.panel(lg, 2024)
        d = p.data(lg, 2025)
        z = v[v.t.ge(2021)].copy()
        for t, g in z.groupby("t"):
            a, m = s.fit(lg, v, d, t, [("marginal", "all", 500, 0.125)], [10], 2021)
            change = (
                pd.Series(m[:, 0] * p.W[a.h.values - 1], index=a.row)
                .groupby(level=0)
                .sum()
            )
            z.loc[g.index, "new"] = (
                g.old.values + change.reindex(g.index, fill_value=0).values
            )
        z["name"] = z.player_id.map(p.info().display_name)
        z["earned"] = z.paidcash * 37
        a = paired(z[z.kind.ne("pick")], z)
        rows.append(review(a, "disp", lg, "shortlist", seed=210126, B=5000))
        examples.append(a.assign(id="disp", lg=lg))
    np.testing.assert_allclose(
        [r["gain"] for r in rows], [0.259784, 0.224008, 0.077717, 0.247074], atol=1e-6
    )
    for row in rows:
        lg = row["lg"]
        if row["id"] == "med":
            ref = (
                pd.read_csv(D.parent / "shortlist/medical.csv")
                .query("lg==@lg and test=='lifetime' and scope=='RB'")
                .iloc[0]
            )
            row.update(plo=ref.player_gain_lo, phi=ref.player_gain_hi)
        else:
            ref = (
                pd.read_csv(D.parent / "shortlist/displaced.csv")
                .query(
                    "lg==@lg and metric=='RMSE' and group=='all' and target=='lifetime' and model=='test'"
                )
                .iloc[0]
            )
            row.update(plo=ref.gain_plo, phi=ref.gain_phi)
        np.testing.assert_allclose(ref.gain, row["gain"], atol=1e-6)
    save(rows, examples, D, "previous")


if __name__ == "__main__":
    main()
