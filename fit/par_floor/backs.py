"""Post-hoc mechanism check. Fit only to earlier RB starts."""

import sys
from tail import LG, LIVE, D, np, pd, read, raw, factors, trades, gains, check

opts = {
    f"{mode}{r}": (mode, r)
    for mode in ("joint", "separate")
    for r in (25, 100, 400, 1600)
}


def price(l, early):
    train = read(l, "train")
    refs = []
    for group in ["ev", "er"]:
        a = read(l, group)
        a["basis"] = raw(l, a)[np.arange(len(a)), a.age.astype(int) - 16]
        refs.append(
            a.assign(group=group[-1])[
                ["player_id", "pos", "group", "live", "start", "y5", "y10", "basis"]
            ]
        )
    ref = pd.concat(refs, ignore_index=True)
    for k in ["v", "r"]:
        d = read(l, "e" + k if early else "primary-checked-" + k * 2)
        if early:
            d = d[d.start >= 2010]
        d = d.reset_index(drop=True)
        a = raw(l, d)
        for year, g in d.groupby("start"):
            h = train[train.start < year] if early else train
            u = ref[ref.start < year] if early else ref
            v = h.groupby("player_id")[["y5", "y10"]].sum()
            m = v.sum().values - v.reindex(g.player_id).fillna(0).values
            e = m[:, 1] / m[:, 0] - 1
            d.loc[g.index, "e"] = e
            rate = e * u.live.sum() / u.basis.sum()
            a[g.index] *= rate[:, None]
            for name, (mode, r) in opts.items():
                z = u[u.pos == "RB"].copy()
                if mode == "separate":
                    z = z[z.group == k]
                z["actual"] = z.y10 - z.y5
                z["count"] = 1
                s = z.groupby("player_id")[["actual", "basis", "count"]].sum()
                target, expected, n = (
                    s.sum().values - s.reindex(g.player_id).fillna(0).values
                ).T
                expected *= rate
                prior = r * expected / n
                mult = (target + prior).clip(0) / (expected + prior)
                d.loc[g.index, "adj" + name] = np.where(g.pos == "RB", mult, 1.0)
        for key in [LIVE, *opts]:
            q = a if key == LIVE else a * d["adj" + key].values[:, None]
            d[key] = (
                dict(factors(d.live.values, q, d.age.values, d.e.values))[LIVE] * 37
            )
        if not early:
            np.testing.assert_allclose(d[LIVE], 37 * d.guard, atol=1e-7)
        d["source"] = k
        d["truth"] = 37 * d.y10
        yield d


def run(early):
    rows = []
    for l in LG:
        d = pd.concat(list(price(l, early)), ignore_index=True)
        if not early:
            best = pd.read_csv(D / "rb-early.csv").iloc[0].model
            z = trades(d, [LIVE, best])
            rows.append(
                gains(z.loc[d.pos == "RB"], [best]).assign(
                    lg=l, group="RB", target="trade"
                )
            )
            rows.append(gains(z, [best]).assign(lg=l, group="all", target="trade"))
        for kind, g in d[d.pos == "RB"].groupby("source"):
            for label in ["full", "tail"]:
                h = g.copy()
                if label == "tail":
                    for name in [LIVE, *opts]:
                        h[name] = h[name] * (1 + h.e) - 37 * h.live
                    h.truth -= 37 * h.y5
                if early:
                    err = (h[[LIVE, *opts]].values - h.truth.values[:, None]) ** 2
                    rows.append(
                        pd.DataFrame(
                            dict(
                                model=list(opts),
                                lg=l,
                                group=kind,
                                target=label,
                                loss=err[:, 1:].mean(0) / err[:, 0].mean(),
                            )
                        )
                    )
                else:
                    rows.append(
                        check(h, [LIVE, best]).assign(
                            lg=l,
                            group=kind,
                            target=label,
                            factor=h["adj" + best].mean(),
                        )
                    )
    tab = pd.concat(rows)
    if early:
        tab = tab.groupby(["model", "target"]).loss.mean().unstack().reset_index()
        tab["eligible"] = tab.full <= 1
        tab = tab.sort_values(["eligible", "tail"], ascending=[False, True])
    print(tab.to_string(index=False))
    tab.to_csv(D / ("rb-early.csv" if early else "rb-later.csv"), index=False)


if __name__ == "__main__":
    run({"select": True, "confirm": False}[sys.argv[1]])
