"""Robustness on the original locked calls. Cannot select or promote a new variant."""

from score import D, np, pd, weights, paired, review, save
import nfl, os
from nfl import T


def influence(a, k, lg):
    a = a[a.pairs > 0].copy()
    years = a.groupby("t").gain.mean()
    old = years.mean()
    per = a.groupby(["player_id", "t"]).gain.mean().unstack()
    without = years + (years - per) / (per.count() - 1).clip(lower=1)
    loo = without.fillna(years).mean(axis=1)
    named = a.drop_duplicates("player_id").set_index("player_id").name
    return dict(
        id=k,
        lg=lg,
        gain=old,
        years=len(years),
        positive=(years > 0).sum(),
        worstYear=years.idxmax(),
        omitYear=(years.sum() - years.max()) / (len(years) - 1),
        driver=named.get(loo.idxmin()),
        omitAnchor=loo.min(),
        late=years.tail(3).mean(),
        changes=(a.flips > 0).sum(),
    )


def run(lg, feat):
    v = nfl.load(lg, feat)
    d = v[v.kind.ne("pick")].fillna(0).copy()
    later = d.t > 2015
    settings = pd.read_csv(D / "nfl.csv")
    records = []
    examples = []
    stress = []
    for k, (mask, x, sign) in nfl.specs(d).items():
        q, sel = nfl.fit(d, x, mask, sign, k)
        j = mask & later
        v["new"] = v.old
        v.loc[d.index, "new"] = q
        a = paired(v.loc[d.index[j]], v[v.t > 2015])
        r = influence(a, k, lg)
        assert abs(r["gain"] - settings.query("lg==@lg and id==@k").gain.item()) < 1e-5
        # Allocate the full correction in proportion to the incumbent's annual path.
        # Evaluate subsequent annual payouts only where a season is complete.
        z = d[j].copy()
        b = T.book.arr(z, "base") * 37
        ratio = np.divide(
            q[j], z.old.to_numpy(), out=np.zeros(len(z)), where=z.old.values > 0
        )
        update = b * ratio[:, None]
        update[z.old.eq(0), 0] = q[j][z.old.eq(0)]
        y = T.book.arr(z, "cash") * 37
        use = z.t.to_numpy()[:, None] + np.arange(1, 6) <= 2025
        assert np.isfinite(y[use]).all()
        r.update(
            yearCount=use.sum(),
            annual0=np.sqrt(np.mean((b - y)[use] ** 2)),
            annual1=np.sqrt(np.mean((update - y)[use] ** 2)),
        )
        stress.append(r)
        if k not in (
            "qseat",
            "pedigree",
            "relief",
            "chain",
            "ceiling",
            "soph",
            "guard",
        ):
            continue
        # Attack the mechanism with a plausible alternative at the same strength.
        delta = q - d.old.values
        if k == "qseat":
            delta = np.maximum(0, delta) * (d.exp.eq(0) | d.ns.gt(0))
        if k == "pedigree":
            delta *= np.clip((3 - d.exp) / 3, 0, 1)
        if k == "relief":
            delta *= np.clip(d.latest / 4, 0, 1)
        if k == "chain":
            delta *= np.clip((32 - d.age) / 10, 0, 1)
        if k == "ceiling":
            delta *= np.clip(d.g / 10, 0, 1)
        if k == "soph":
            delta *= np.clip(d.g / 10, 0, 1)
        if k == "guard":
            delta *= 0.5
        v.loc[d.index, "new"] = d.old + delta
        a = paired(v.loc[d.index[j]], v[v.t > 2015])
        records.append(review(a, k, lg, "stress"))
        examples.append(a.assign(id=k, lg=lg))
    return records, examples, stress


if __name__ == "__main__":
    feat = nfl.features()
    rs = []
    ex = []
    other = []
    for lg in T.LG:
        r, x, z = run(lg, feat)
        rs += r
        ex += x
        other += z
    pd.DataFrame(other).to_csv(D / "influence.csv", index=False, float_format="%.5f")
    save(rs, ex, D, "stress")
