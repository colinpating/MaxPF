"""Rolling, constrained workload models with an orthogonal efficiency update."""

from itertools import product
from scipy.optimize import nnls
from fit.rb_efficiency.panel import pd, np, FEATS, ROLE, VOLS, PAR, EXTRA

# Pseudo-attempts, teammate adjustment, weight of the prior season and ridge.
GRID = list(product([24, 80, 200], [0.0, 0.6], [0.0, 0.5], [25, 200, 1000]))
PEN = [12, 55, 200]
SCALE = np.array([0.16, 0.046, 6.0])
LIMIT = np.array([1.0, 1.0, 17.0])
STD = np.array([0.7, 0.08, 0.05, 0.65, 0.55, 2.0])
CONTEXT = ["mates", "qb", "pass", "pace"]
CONTROL = [
    "games",
    "games-1",
    "ppg",
    "ppg-1",
    "age",
    "exp",
    "cpg",
    "cpg-1",
    "carry",
    "target",
    "carry-1",
    "target-1",
    "work",
    "work-1",
    "short",
    "last",
    "goal",
    "shortyard",
    "logpick",
    "invest",
    "recency",
    "level",
    "recent",
    "top",
    "low",
    "runpg",
    "tarpg",
    "availability",
    "ngscov",
    "chartcov",
    *CONTEXT,
]


def controls(a):
    p = np.log(301 / a.pick)
    n = a.games + 0.5 * a["games-1"]
    level = (a.pts + 0.5 * a["ppg-1"] * a["games-1"] + 24) / (4 + n)
    return a.assign(
        logpick=p,
        invest=p * np.exp(-a.exp / 2),
        recency=a.ppg - a["ppg-1"],
        level=level,
        recent=a.short - a.work,
        top=(level - 11).clip(lower=0),
        low=(6 - level).clip(lower=0),
        runpg=a.carries / a.games,
        tarpg=a.targets / a.games,
        availability=n / (14 + 8 * a.exp.clip(upper=1)),
        ngscov=a.tracked / (20 + a.carries),
        chartcov=a.chart / (20 + a.carries),
    )[CONTROL].to_numpy(float)


# Each metric's denominator, prior, scale, teammate correction and relative pseudo-count.
PARAMS = dict(
    zip(
        FEATS,
        zip(
            VOLS,
            [4.2, 0.40, 0.10, 0, 1.85, 6.0],
            STD,
            [1.0, 0.045, 0.033, 0.0, 0.0, 0.0],
            [1.0, 1.0, 1.0, 1.0, 1.0, 0.3],
        ),
    )
)
PARAMS.update(
    yprr=("routes", 1.0, 0.6, 0.0, 1.5), tprr=("routes", 0.17, 0.07, 0.0, 1.5)
)


def setup(a, features=FEATS):
    # Earlier evidence is taken only from already observable checkpoints.
    lag = (
        a.loc[a.week.eq(14)]
        .set_index(["player_id", "t"])
        .reindex(pd.MultiIndex.from_arrays([a.player_id, a.t - 1]))
    )

    def expr(r):
        volumes, center, _, adjust, _ = zip(*(PARAMS[key] for key in features))
        count = r[list(volumes)].fillna(0).to_numpy(float)
        rates = r[list(features)].to_numpy(float)

        dev = np.nan_to_num(rates - center) * count
        teammate = (
            (r.mates.fillna(4.2).to_numpy() - 4.2)[:, None] * count * np.array(adjust)
        )
        return count, dev, teammate

    return controls(a), expr(a), expr(lag)


def residual(x, train, now, y, alpha):
    # Same ridge on both sides, with a free intercept.
    mean = x[train].mean(0)
    z = (x - mean) / x[train].std(0).clip(0.01)
    u = z[train]
    avg = y[train].mean(0)
    beta = np.linalg.solve(u.T @ u + alpha * np.eye(u.shape[1]), u.T @ (y[train] - avg))
    return y[train] - avg - u @ beta, avg + z[now] @ beta


def fit_fold(a, stuff, h, t, w, features=FEATS):
    _, _, scale, _, pseudo = zip(*(PARAMS[key] for key in features))
    train = (a.t + h < t) & a.week.eq(14)
    now = (a.t == t) & a.week.eq(w)
    target = a[[k + str(h) for k in ROLE]].values
    par = a[[k + str(h) for k in PAR]].values
    x, cur, prev = stuff
    assert np.isfinite(target[train]).all()
    # Nonnegative returns to additional work, controlling for simultaneous
    # increases in rushing, receiving and games. Do not credit efficiency twice.
    reg = target[train] / SCALE
    reg = reg - reg.mean(0)
    prices = (
        np.column_stack([nnls(reg, yy - yy.mean())[0] for yy in par[train].T])
        / SCALE[:, None]
    )
    err = []
    base = []
    for pen in PEN:
        e, b = residual(x, train, now, target, pen)
        err.append(e)
        base.append(np.clip(b, 0, LIMIT))
    cloud = []
    for k, context, prior in dict.fromkeys(g[:3] for g in GRID):
        n, tot, other = [c + prior * l for c, l in zip(cur, prev)]
        vol = n / (n + k * np.array(pseudo))
        # Fit expected efficiency from volume and production in earlier seasons.
        # Leave contextual correction explicit. Missing feeds get a zero update.
        rates = (tot - context * other) / n.clip(1) / np.array(scale)
        u = x[:, : -len(CONTEXT)]
        dev = []
        for j in range(len(features)):
            weight = vol[train, j]
            if weight.sum() <= 0:
                dev.append(np.zeros(len(a)))
                continue
            c = (u - u[train].mean(0)) / u[train].std(0).clip(0.01)
            q = np.column_stack([np.ones(len(a)), c])
            qt = q[train].T * weight
            penalty = np.diag([0.0] + [125.0] * (q.shape[1] - 1))
            beta = np.linalg.solve(qt @ q[train] + penalty, qt @ rates[train, j])
            dev.append(vol[:, j] * (rates[:, j] - q @ beta))
        z = np.column_stack(dev)
        # A fixed increment in one rate has a nonnegative effect in every fit.
        for pen in [25, 200, 1000]:
            xx = z[train].T @ z[train] + pen * np.eye(z.shape[1])
            root = np.linalg.cholesky(xx).T
            sets = []
            for e in err:
                xy = z[train].T @ e
                beta = np.column_stack(
                    [nnls(root, vec)[0] for vec in np.linalg.solve(root.T, xy).T]
                )
                solo = np.maximum(0, xy / np.diag(xx)[:, None])
                sets.append((beta, solo))
            cloud.append((z[now], sets))
    assert len(cloud) == len(GRID)
    return np.array(base), cloud, prices


def predictions(a, features=FEATS):
    stuff = setup(a, features)
    rec = []
    for h in range(1, 4):
        losses = {}
        for t, w in [(y, 14) for y in range(2011 + h, 2026)] + [(2025, 17), (2026, 15)]:
            m = (a.t == t) & (a.week == w)
            q = a.loc[m].copy()
            base, cloud, prices = fit_fold(a, stuff, h, t, w, features)
            # Only use previous predictions whose labels had actually closed.
            completed = [d for year, d in losses.items() if year + h < t]
            if completed:
                total = np.mean(completed, axis=0)
                j = total[:, 0].argmin()
                ix = total[j, 1:].argmin()
            else:
                j, ix = 1, 17
            y = q[[k + str(h) for k in ROLE]].values
            if t + h <= 2025 and w == 14:

                def mse(v):
                    return (((v - y) / SCALE) ** 2).mean()

                losses[t] = np.array(
                    [
                        [mse(b)]
                        + [
                            mse(np.clip(b + z @ fits[jj][0], 0, LIMIT))
                            for z, fits in cloud
                        ]
                        for jj, b in enumerate(base)
                    ]
                )
            b = base[j]
            z, fits = cloud[ix]
            beta, solo = fits[j]
            assert (beta >= 0).all() and (prices >= 0).all()
            new = np.clip(b + z @ beta, 0, LIMIT)
            d = q[
                [
                    "t",
                    "week",
                    "player_id",
                    "name",
                    "exp",
                    "pick",
                    "carries",
                    "targets",
                    "ngs",
                    "contact",
                ]
            ].copy()
            d["h"] = h
            d["pen"] = PEN[j]
            d["rule"] = str(GRID[ix])
            d["targetYear"] = t + h
            for n, k in enumerate(ROLE):
                d[k] = y[:, n]
                d[k + "0"] = b[:, n]
                d[k + "1"] = new[:, n]
                for i, key in enumerate(features):
                    d[k + "_" + key] = np.clip(
                        b[:, n] + z[:, i] * solo[i, n], 0, LIMIT[n]
                    )
                    d[k + "_joint_" + key] = z[:, i] * beta[i, n]
            change = (new - b) @ prices
            for n, k in enumerate(PAR):
                d[k] = q[k + str(h)]
                d[k + "Delta"] = change[:, n]
            rec.append(d)
    return pd.concat(rec, ignore_index=True)


if __name__ == "__main__":
    predictions(pd.read_parquet(EXTRA / "panel.parquet")).to_parquet(
        EXTRA / "pred.parquet", index=False
    )
