"""Learn what a displaced starter, and a boom or bust actually started, paid."""

from evaluate import D, X, sys, pd, np, run, write

sys.path.insert(0, str(D.parents[1] / "par_floor"))
import pricing as p
from itertools import product
from scipy.optimize import nnls


def basis(d, k):
    if k == "net":
        return d[["start"]].values
    if k == "A03" and "--reference" in sys.argv:
        return d[["seasonal"]].values
    if k == "A03":
        return d[["marginalreg", "marginalpost"]].values
    u = d.start - d.shortfall
    assert u.min() > -1e-6
    return np.c_[u, d.shortfall]


def price(x, k, ridge, audit=None):
    # Prize attribution separately for playoff places and regular-season weekly highs.
    # Start-only upside and downside slopes cannot reward a bust.
    a = basis(x, k)
    scale = np.sqrt((a * a).mean(0)).clip(1)
    z = np.zeros(len(x))
    for part, label in zip(
        ["weekly", "places"], [40 * x.high.values, x.cash.values - 40 * x.high.values]
    ):
        pooled = nnls(a, label)[0]
        for pos, i in x.groupby("pos").indices.items():
            pen = np.diag(scale * np.sqrt(ridge))
            b = nnls(np.vstack([a[i], pen]), np.r_[label[i], pen @ pooled])[0]
            if audit is not None:
                audit.append(
                    dict(
                        arm=k,
                        part=part,
                        pos=pos,
                        slope1=b[0],
                        slope2=b[1] if len(b) > 1 else 0.0,
                    )
                )
            z[i] += a[i] @ b
    return z


arms = list(
    product(
        [25, 250, 2500],
        ["all", "vol"],
        [50, 500, 2000],
        [0.0625, 0.125, 0.25, 0.5, 1],
        [5, 15, 50],
    )
)


def predict(lg, t, cut, a, data):
    x = data[data.season < cut].reset_index(drop=True)
    train = a[a.season.isin(x.season)].copy()
    assert train.season.max() < cut <= t
    te = a[a.t == t]
    w = 1 / train.groupby(["player_id", "season"]).h.transform("size").values
    out = {}
    for k in ["A03", "A60"]:
        y = np.column_stack(
            [
                pd.Series(price(x, k, r), index=pd.MultiIndex.from_frame(x[p.KEY]))
                .reindex(pd.MultiIndex.from_arrays([train.player_id, train.season]))
                .fillna(0)
                .values
                for r in (25, 250, 2500)
            ]
        )
        # Translate to annual forecasts before applying the blended shares and career extension.
        # For A60, isolate the effect of separate boom/bust rates against net started points.
        if k == "A60":
            control = np.column_stack(
                [
                    pd.Series(
                        price(x, "net", r), index=pd.MultiIndex.from_frame(x[p.KEY])
                    )
                    .reindex(pd.MultiIndex.from_arrays([train.player_id, train.season]))
                    .fillna(0)
                    .values
                    for r in (25, 250, 2500)
                ]
            )
            y -= control
        else:
            y -= train.nfl.to_numpy()[:, None]
        fitted = {}
        for mode in ["all", "vol"]:
            z = p.design(train, mode)
            q = p.design(te, mode)
            if k == "A60" and "--isolate" in sys.argv:
                # Match position and expected level. Predict only the incremental dollars
                # relative to a player with ordinary weekly variance, holding price fixed.
                avg = te.copy()
                avg["dev"] = 6 + 4 * 0.36 * ((avg.avg - avg.bar) / 6).clip(-2, 2)
                q = q - p.design(avg, mode)
            for r in (50, 500, 2000):
                m = q @ np.linalg.solve(
                    z.T @ (w[:, None] * z) + np.eye(z.shape[1]) * r,
                    z.T @ (w[:, None] * y),
                )
                for j, pen in enumerate([25, 250, 2500]):
                    fitted[pen, mode, r] = m[:, j]
        f = te.nfl.to_numpy()
        raw = np.column_stack(
            [
                np.maximum(-f, fitted[r, m, b] * s) * f / (f + soft)
                for r, m, b, s, soft in arms
            ]
        )
        out[k] = raw * (te.factor * (1 - te.weight)).to_numpy()[:, None]
    return te, out


def main():
    panels = {}
    cv = {"A03": [], "A60": []}
    for lg in p.LG:
        v = p.panel(lg, 2024)
        d = p.data(lg, 2025)
        a = p.annual(v, lg, d)
        panels[lg] = v, d, a
        for t in [2018, 2019]:
            te, q = predict(lg, t, t, a, d)
            y = (
                d.set_index(p.KEY)
                .cash.reindex(pd.MultiIndex.from_arrays([te.player_id, te.season]))
                .fillna(0)
                .values
            )
            ok = te.season <= 2020
            err = np.choose(te.h - 1, [te[f"base{i}"] for i in range(5)]) * 37 - y
            for k in q:
                cv[k].append(
                    ((q[k][ok] + err[ok, None]) ** 2).mean(0) / (err[ok] ** 2).mean()
                )
    choice = {k: np.mean(scores, 0).argmin() for k, scores in cv.items()}
    out = []
    slopes = []
    for lg, (v, d, a) in panels.items():
        for k, index in choice.items():
            log = []
            price(d[d.season <= 2020], k, arms[index][0], log)
            slopes.extend(dict(lg=lg, **row) for row in log)
        h = v[v.t >= 2021].copy()
        h["earned"] = h.paidcash * 37
        for t, g in h.groupby("t"):
            te, q = predict(lg, t, 2021, a, d)
            for k in q:
                h.loc[g.index, k] = (
                    pd.Series(q[k][:, choice[k]] * p.W[te.h - 1], index=te.row)
                    .groupby(level=0)
                    .sum()
                    .reindex(g.index, fill_value=0)
                )
        h["lineup"] = h.A03 + h.A60
        if "--isolate" not in sys.argv and "--reference" not in sys.argv:
            h.to_pickle(X / f"line-{lg}.pkl")
        for k in ["A03", "A60", "lineup"]:
            z = h.assign(new=(h.old + h[k]).clip(lower=0))
            out.append(
                run(
                    k,
                    lg,
                    z,
                    z.kind.ne("pick"),
                    str(arms[choice[k]]) if k in choice else "sum",
                    check=k != "lineup",
                )
            )
    tag = (
        "reference"
        if "--reference" in sys.argv
        else "isolate" if "--isolate" in sys.argv else "lineup"
    )
    pd.DataFrame(slopes).to_csv(D / (tag + "-slopes.csv"), index=False)
    write(out, tag)


if __name__ == "__main__":
    main()
