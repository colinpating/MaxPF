"""Time-restricted tail anchors, standalone chain, and leave-history checks."""

from pricing import B
from tail import LG, LIVE, D, factors, gains, np, pd, raw, read, trades


def scale(l):
    train = read(l, "train")
    names = [LIVE, "w75c10"]
    chains = []
    calendar = []
    for f in ["ev", "er"]:
        g = read(l, f)
        chains.append(
            (g.live.sum(), raw(l, g)[np.arange(len(g)), g.age.astype(int) - 16].sum())
        )
    reference = sum(y for x, y in chains) / sum(x for x, y in chains)
    for kind in ["vv", "rr"]:
        d = read(l, "dated-checked-" + kind).reset_index(drop=True)
        x = raw(l, d)
        d["unscaled"] = x[np.arange(len(d)), d.age.astype(int) - 16]
        for year, g in d.groupby("start"):
            a = (
                train[train.start + 9 < year - 1]
                .groupby("player_id")[["y5", "y10"]]
                .sum()
            )
            z = a.sum().values - a.reindex(g.player_id).fillna(0).values
            d.loc[g.index, "excess"] = z[:, 1] / z[:, 0] - 1 if len(a) else 0.0
        e = d.excess.values
        for k, v in factors(d.live.values, x * e[:, None] / reference, d.age.values, e):
            if k in names:
                d[k] = v
        np.testing.assert_allclose(d.guard, d[LIVE], atol=1.0e-7)
        calendar.append(d)
    allrows = pd.concat(calendar, ignore_index=True)
    allrows["truth"] = allrows.y10 * 37
    allrows[names] *= 37
    for key, g in [("all", allrows), *allrows.groupby("pos")]:
        for c in [*names, "unscaled", "zero"]:
            truth = 37 * (g.y10 - g.y5)
            expected = (
                g[c] * (1 + g.excess) - 37 * g.live
                if c in names
                else 37 * g.unscaled if c == "unscaled" else 0.0
            )
            u = expected - truth
            yield dict(
                lg=l,
                pos=key,
                n=len(g),
                forecast=c,
                rmse=np.sqrt((u * u).mean()),
                bias=u.mean(),
            )
    print(l, gains(trades(allrows, names), names[1:]).to_string(index=False))


def influence(l):
    d = pd.read_pickle(B / f"{l}-pred.pkl")
    d = d[d.t < 2026].reset_index(drop=True)
    z = []
    for year, g in d.groupby("t"):
        q = g.old.to_numpy()
        v = g.par_start.to_numpy()
        pts = g.truth.to_numpy()
        diff = q[:, None] - q
        ok = (abs(diff) <= np.maximum(37, 0.25 * q[:, None])) & (
            ~np.eye(len(g), dtype=bool)
        )
        gain = (
            0.5 * (np.sign(v[:, None] - v) - np.sign(diff)) * (pts[:, None] - pts) * ok
        )
        n = ok.sum(1)
        anchors = g.kind.to_numpy() != "pick"
        base = gain.sum(1)
        mean = lambda m, k: np.mean(m[anchors] / np.maximum(k[anchors], 1), axis=0)
        point = mean(base, n)
        drop = (base[:, None] - gain) / np.maximum(n[:, None] - ok, 1)
        amount = drop[anchors].sum(0) - np.diag(drop) * anchors
        leave = amount / (anchors.sum() - anchors)
        z.append(pd.Series(point - leave, index=g.player_id))
    delta = pd.concat(z, axis=1)
    full = pd.read_csv(D / "by-base.csv").query("lg==@l").par_start.mean()
    # A slot is a different asset each season. Focus on NFL players.
    leave = full - delta.sum(axis=1) / len(z)
    leave = leave[~leave.index.str.startswith("slot-")]
    print(l, "leave any one player out", leave.min(), leave.max())


if __name__ == "__main__":
    pd.DataFrame([row for l in LG for row in scale(l)]).to_csv(
        D / "calendar.csv", index=False, float_format="%.5f"
    )
    for l in LG:
        influence(l)
