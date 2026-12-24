"""Expanding origin, empirical response surface for shrinkage and team strength."""

from scipy.optimize import minimize, nnls
from fit.ev.situation import TMP, OUT, pd, np
from fit.rb_efficiency.workload import (
    controls,
    residual,
    PARAMS,
    SCALE,
    LIMIT,
    ROLE,
    PAR,
    PEN,
)

FEATURES = ["ypc", "success", "explosive", "ngs", "contact", "ypt", "yprr", "tprr"]
KNOTS = np.array([6.0, 30.0, 125.0, 500.0])
MODES = ["raw", "situation", "role", "tracking", "before_contact"]


def matrix(a, mode):
    b = a.copy()
    key = {
        "situation": "dd",
        "role": "rd",
        "tracking": "hybrid",
        "before_contact": "hybrid",
    }.get(mode)
    if key:
        b.ypc = 4.2 + b[key]
        b.mates = 4.2 + b["blocking" if mode == "before_contact" else "context"].fillna(
            0
        )
        # Remove the separate NGS predictor when it's in the blended rate.
        if key == "hybrid":
            b.tracked = 0
    lag = (
        b[b.week == 14]
        .set_index(["player_id", "t"])
        .reindex(pd.MultiIndex.from_arrays([b.player_id, b.t - 1]))
    )

    def parts(c):
        vol, center, scale, mult, pseudo = zip(*(PARAMS[k] for k in FEATURES))
        count = c[list(vol)].fillna(0).values
        y = np.nan_to_num(c[FEATURES].values - center) * count / scale
        team = (c.mates.fillna(4.2).values - 4.2)[:, None] * count * mult / scale
        return count / np.array(pseudo), y / np.array(pseudo), team / np.array(pseudo)

    cur, prev = parts(b), parts(lag)
    return [i + 0.5 * j for i, j in zip(cur, prev)]


def fit(a, stuff, h, t, w):
    tr = ((a.t + h < t) & (a.week == 14)).values
    te = ((a.t == t) & (a.week == w)).values
    x = controls(a)
    y = a[[k + str(h) for k in ROLE]].values
    par = a[[k + str(h) for k in PAR]].values
    reg = (y[tr] - y[tr].mean(0)) / SCALE
    dollars = (
        np.column_stack([nnls(reg, c - c.mean())[0] for c in par[tr].T])
        / SCALE[:, None]
    )
    err = []
    base = []
    for pen in PEN:
        e, b = residual(x, tr, te, y, pen)
        err.append(e / SCALE)
        base.append(b.clip(0, LIMIT))
    # Opportunity controls absorb what production already predicts.
    u = x[:, :-4]
    q = np.column_stack(
        (np.ones(len(u)), (u - u[tr].mean(0)) / u[tr].std(0).clip(0.01))
    )
    n, tot, team = stuff
    grids = []
    for k in KNOTS:
        z = np.zeros((len(a), len(FEATURES), 2))
        for j in range(len(FEATURES)):
            vol = n[:, j] / (n[:, j] + k)
            if not vol[tr].sum():
                continue
            rates = np.column_stack((tot[:, j], tot[:, j] - team[:, j])) / n[
                :, j, None
            ].clip(1e-8)
            qt = q[tr].T * vol[tr]
            beta = np.linalg.solve(
                qt @ q[tr] + np.diag([0.0] + [125.0] * (q.shape[1] - 1)), qt @ rates[tr]
            )
            z[:, j] = vol[:, None] * (rates - q @ beta)
        # Interpolate the two endpoint fits continuously. Positive endpoint weights.
        points = []
        for zz in z.transpose(2, 0, 1):
            root = np.linalg.cholesky(zz[tr].T @ zz[tr] + 55 * np.eye(zz.shape[1])).T
            coef = np.linalg.solve(root.T, zz[tr].T @ np.hstack(err))
            co = np.column_stack([nnls(root, b)[0] for b in coef.T])
            points.append(
                (zz[te, :, None] * co)
                .reshape(te.sum(), len(FEATURES), len(PEN), 3)
                .transpose(2, 0, 1, 3)
                * SCALE
            )
        grids.append(points)
    return np.array(base), np.array(grids), y[te], dollars


def change(grid, pars):
    k, c, rush, rec = pars
    pos = np.interp(k, np.log(KNOTS), np.arange(len(KNOTS)))
    j = min(int(pos), len(KNOTS) - 2)
    d = grid[j] + (grid[j + 1] - grid[j]) * (pos - j)
    return (d[0] + c * (d[1] - d[0])) * np.array(5 * [rush] + 3 * [rec])[:, None]


def select(hist, mode):
    prior = np.array([np.log(80.0), 0.0, 1.0, 1.0])
    if not hist:
        return 1, prior
    b = np.concatenate([f[0] for f in hist], axis=1)
    y = np.vstack([f[2] for f in hist])
    j = np.mean(((b - y) / SCALE) ** 2, (1, 2)).argmin()
    z = np.concatenate([f[1][:, :, j] for f in hist], axis=2)

    def loss(par):
        pred = (b[j] + change(z, par).sum(1)).clip(0, LIMIT)
        return np.sum(((pred - y) / SCALE) ** 2) + np.sum(
            ((par - prior) * [0.25, 0.45, 0.65, 0.65]) ** 2
        )

    bounds = [(np.log(6.0), np.log(500.0)), (0.0, 1.0), (0.0, 2.0), (0.0, 2.0)]
    sol = minimize(loss, prior, method="L-BFGS-B", bounds=bounds)
    return j, sol.x


def evaluate(a, mode):
    stuff = matrix(a, mode)
    results = []
    for h in range(1, 4):
        cache = {}
        for t, w in [(t, 14) for t in range(2011 + h, 2026)] + [(2025, 17), (2026, 15)]:
            fitrow = fit(a, stuff, h, t, w)
            b, grid, y, dollars = fitrow
            j, pars = select([v for year, v in cache.items() if year + h < t], mode)
            if w == 14:
                cache[t] = fitrow
            if t < 2016:
                continue
            q = a[(a.t == t) & (a.week == w)]
            z = q[
                [
                    "t",
                    "week",
                    "player_id",
                    "name",
                    "carries",
                    "carry",
                    "ypc",
                    "other",
                    "mates",
                    "ex",
                    "dd",
                    "rd",
                    "hybrid",
                    "context",
                    "blocking",
                    "boxes",
                    "yprr",
                    "tprr",
                    "ngs",
                    "tracked",
                ]
            ].copy()
            z["h"] = h
            z["k"], z["strength"], z["rush"], z["rec"] = np.exp(pars[0]), *pars[1:]
            z["pen"] = PEN[j]
            d = change(grid[:, :, j], pars)
            base = b[j]
            new = (base + d.sum(1)).clip(0, LIMIT)
            for idx, key in enumerate(ROLE):
                z[key + "0"] = base[:, idx]
                z[key + "1"] = new[:, idx]
                z[key + "Truth"] = y[:, idx]
            for label, part in [
                ("chosen", d.sum(1)),
                ("zero", change(grid[:, :, j], [pars[0], 0, *pars[2:]]).sum(1)),
                ("full", change(grid[:, :, j], [pars[0], 1, *pars[2:]]).sum(1)),
            ] + [(key, d.sum(1) - d[:, idx]) for idx, key in enumerate(FEATURES)]:
                z["err_" + label] = np.mean(
                    (((base + part).clip(0, LIMIT) - y) / SCALE) ** 2, 1
                )
            for col, lg in enumerate(PAR):
                z[lg + "Delta"] = ((new - base) @ dollars)[:, col]
            results.append(z)
    return pd.concat(results, ignore_index=True)


def main():
    a = pd.read_parquet(TMP / "input.parquet")
    frames = {}
    for m in MODES:
        frames[m] = evaluate(a, m)
        frames[m].to_parquet(TMP / (m + ".parquet"))
        print(m, frames[m].err_chosen.mean(), flush=True)
    # Common family chosen on closed workload predictions only, never career outcomes.
    stack = pd.concat(frames, names=["mode"]).reset_index(level=0)
    out = []
    for (t, w, h), v in stack.groupby(["t", "week", "h"]):
        earlier = stack[(stack.t + stack.h < t) & (stack.week == 14)]
        method = (
            earlier.groupby("mode").err_chosen.mean().idxmin()
            if len(earlier)
            else "role"
        )
        out.append(v[v["mode"] == method])
    final = pd.concat(out)
    final.to_parquet(TMP / "selected.parquet")
    frames["selected"] = final
    summary = []
    effects = []
    tuning = []
    for method, z in frames.items():
        for h, g in z[z.err_chosen.notna()].groupby("h"):
            for key in ROLE:
                e = g[key + "Truth"]
                r0 = g[key + "0"] - e
                r1 = g[key + "1"] - e
                summary.append(
                    dict(
                        method=method,
                        h=h,
                        target=key,
                        n=len(e),
                        rmse0=np.sqrt((r0**2).mean()),
                        rmse1=np.sqrt((r1**2).mean()),
                        bias0=r0.mean(),
                        bias1=r1.mean(),
                        k=g.k.median(),
                        context=g.strength.mean(),
                    )
                )
            for key in ["zero", "full"] + FEATURES:
                effects.append(
                    dict(
                        method=method,
                        h=h,
                        ablate=key,
                        loss_added=(g["err_" + key] - g.err_chosen).mean(),
                    )
                )
        tuning.append(
            z.assign(source=method)[
                ["source", "t", "week", "h", "pen", "k", "strength", "rush", "rec"]
            ].drop_duplicates()
        )
    for table, file in [
        (pd.DataFrame(summary), "roles"),
        (pd.DataFrame(effects), "ablate"),
        (pd.concat(tuning), "tuning"),
    ]:
        table.to_csv(OUT / (file + ".csv"), float_format="%.8f", index=False)


if __name__ == "__main__":
    main()
