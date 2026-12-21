"""Audit the selected RB rule by draft tier, with and without the incumbent terminal."""

from nfl import T, panel, paired, review, pd, D, np


def check(lg):
    v = panel("later", lg).copy()
    v["old"] = T.book.arr(v, "base") @ T.W * 37
    v["earned"] = v.paidcash * 37
    v["truth"] = v.earned + v.balance * 37
    m = v.pos.eq("RB") & v.exp.le(2) & v.kind.ne("pick")
    assert v.loc[m, "pick"].between(1, 300).all()
    correction = (37 + v.old) * np.log(105 / v.pick.clip(1, 300)) / 128
    v["new"] = (v.old + correction.where(m, 0)).clip(lower=0)
    a = paired(v[m], v)
    r = review(a, "pedigree", lg, "pooled")
    b = pd.read_csv(D / "nfl.csv").query('lg==@lg and id=="pedigree"').iloc[0]
    assert b.rule == 0
    np.testing.assert_allclose([b.gain, b.rmse1], [r["gain"], r["rmse1"]], atol=1e-5)

    def group(arm):
        for k, g in a.groupby(arm):
            yield review(g, "pedigree", lg, k)

    return [
        r,
        *group(pd.cut(a.pick, [0, 32, 105, 300], labels=["1–32", "33–105", "106+"])),
        *group(a.exp.astype(int).map(lambda y: f"Y{y+1}")),
    ]


if __name__ == "__main__":
    pd.DataFrame([z for lg in T.LG for z in check(lg)]).to_csv(
        D / "tiers.csv", index=False, float_format="%.6f"
    )
