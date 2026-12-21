"""Development-only measurement rates and annual forecast corrections."""

import json
import sys
from itertools import product
from pathlib import Path

from common import LG, B, D, np, os, pd

K = D.parent / "ktc"
sys.path.insert(0, str(K))
import one_method as om

W = 1.08 ** -np.arange(5)
M = [
    "seasonal",
    "weekly",
    "signed",
    "start",
    "marginal",
    "start2",
    "marginal2",
    "joint",
]
KEY = ["pid", "season"]
RAW = Path(os.environ["RAW"])


def info():
    return (
        pd.read_parquet(
            RAW / "players.parquet",
            columns=["gsis_id", "display_name", "rookie_season"],
        )
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )


def data(lg, end):
    d = pd.concat(
        [pd.read_pickle(B / f"{lg}{y}.pkl") for y in range(2015, end + 1)],
        ignore_index=True,
    )
    d["title"] = 100 * d["first"]
    d["entry"] = d.pid.map(info().rookie_season)
    return d


def fields(g, m):
    names = {
        "joint": ["seasonal", "startreg", "startpost", "marginalreg", "marginalpost"],
        "start2": ["startreg", "startpost"],
        "marginal2": ["marginalreg", "marginalpost"],
    }
    return g[names.get(m, [m])].values


def slopes(tr, te, m, label, ridge):
    a, b = fields(tr, m), fields(te, m)

    # Shrink four position-specific deviations to a shared slope.
    def X(a, g):
        return np.column_stack(
            [a] + [a * g.pos.eq(p).to_numpy(float)[:, None] for p in om.POS]
        )

    x = X(a, tr)
    u = np.mean(a * a, axis=0).clip(1)
    gram = x.T @ x + np.diag(np.r_[u * 0.005, np.tile(u * ridge, 4)])
    return X(b, te) @ np.linalg.solve(gram, x.T @ tr[label].values)


def measurement(d, label):
    rows = {}
    for m in M:

        def loss(ridge):
            zs = []
            for y in range(max(2016, d.season.max() - 2), d.season.max() + 1):
                tr = d[d.season < y]
                te = d[d.season == y]
                zs.append(np.mean((slopes(tr, te, m, label, ridge) - te[label]) ** 2))
            return np.mean(zs)

        rows[m] = min([1e10, 2000, 500, 100, 20], key=loss)
    return rows


def prices(d, lg, year):
    # All current-class illustrations stop at Week 14. No later scores loaded.
    a = pd.read_parquet(
        RAW / f"stats_player_week_{year}.parquet",
        columns=["player_id", "position", "week", "receptions", "fantasy_points_ppr"],
        filters=[("season_type", "=", "REG"), ("week", "<=", 14)],
    )
    a["pts"] = (
        a.fantasy_points_ppr.fillna(0)
        - 0.5
        * a.receptions.fillna(0)
        * (1 - ((a.position == "TE") & (lg == "sf")).astype(float))
    ).clip(0)
    s = a.groupby("player_id").pts
    d = d.copy()
    d["dev"] = d.player_id.map(s.std(ddof=0)).fillna(0)
    d["avg"] = d.player_id.map(s.mean()).fillna(0)
    d["played"] = d.player_id.map(s.size()).fillna(0)
    return d


def panel(lg, end, now=False):
    v = pd.read_pickle(Path(os.environ["BOOK"]) / f"{lg}-later.pkl")
    v = v[v.t <= end].copy()
    # The saved peer book has the corrected TE forecast but the pre-update
    # weight field. Recover the effective blend using the unchanged TE legs.
    ix = (v.pos == "TE") & (v.kind == "young")

    def block(prefix):
        return v.loc[ix, [prefix + str(j) for j in range(5)]].values

    nfl = block("n")
    gap = block("p") - nfl
    step = block("base") - nfl
    w = np.divide(
        (gap * step).sum(1),
        (gap**2).sum(1),
        out=v.loc[ix, "weight"].to_numpy().copy(),
        where=(gap**2).sum(1) > 1e-15,
    )
    np.testing.assert_allclose(gap * w[:, None], step, atol=1e-7)
    assert ((w >= -1e-8) & (w <= v.loc[ix, "weight"] + 1e-8)).all()
    v.loc[ix, "weight"] = w.clip(0, 1)
    if now:
        o = pd.read_csv(
            K / "current" / ("dynasty_title" + ("_1qb" if lg == "1qb" else "") + ".csv")
        )
        a = o[o.method == "one"].copy()
        a["t"] = 2026
        a["weight"] = a.prior_weight.fillna(0)
        a["factor"] = a.career_factor
        a["age"] = a.age - 0.25
        a["kind"] = "now"
        board = pd.read_csv(K / "current/prospect_recent.csv").set_index("player_id")
        shares = json.load(open(K / f"rookie_shares_{lg}.json"))["shares"]
        from prospect_years import future

        for j in range(5):
            a["base" + str(j)] = a[om.YEARS[j]]
            a["p" + str(j)] = [
                (
                    future(board.loc[i], lg, 2027 + j, shares[pos]["share"])
                    if i in board.index
                    else 0
                )
                for i, pos in zip(a.player_id, a.pos)
            ]
        v = pd.concat([v, a], ignore_index=True)
    v = pd.concat([prices(g, lg, int(y)) for y, g in v.groupby("t")], ignore_index=True)
    v["start"] = v.t
    v["truth"] = (v.paidcash + v.balance) * 37
    v["old"] = v[[f"base{j}" for j in range(5)]].values @ W * 37
    return v


def annual(v, lg, d):
    # Retain the released blend, including the two provisional updates.
    p = v[v.kind != "pick"].copy()
    p["bar"] = p.pos.map(om.LV[om.RULE[lg][0]])
    prior = d.set_index(KEY)
    ix = pd.MultiIndex.from_arrays([p.player_id, p.t - 1])
    p["exposure"] = prior.starts.reindex(ix).fillna(0).values / 16
    out = []
    for j in range(5):
        w = p.weight
        base = p["base" + str(j)]
        nfl = (base - w * p["p" + str(j)].fillna(0)) / (1 - w)
        assert nfl.min() > -1e-6, nfl.min()
        out.append(
            p.assign(
                h=j + 1,
                row=p.index,
                season=p.t + j + 1,
                nfl=nfl.clip(0) * 37 / p.factor,
            )
        )
    return pd.concat(out, ignore_index=True)


def design(a, mode):
    # Shrink current volatility toward typical. Isolate dispersion from level.
    g = a.played.values
    level = ((a.avg - a.bar).values / 6).clip(-2, 2)
    sd = ((a.dev.values - 6) / 4).clip(-1.5, 3)
    h = (a.h.values - 1) / 4
    f = a.nfl.values / 80
    proof = g / (g + 5)
    vol = proof * (sd - 0.36 * level)
    shape = [vol, vol * f, vol * h, vol * level]
    if mode == "vol":
        x = np.column_stack(shape)
    else:
        x = np.column_stack(
            [
                np.ones(len(a)),
                f,
                np.minimum(f, 1),
                g / 12,
                proof * level,
                h,
                h * f,
                a.exposure.values,
                (a.age.values - 26) / 6,
                np.log(301 / a.pick.clip(1, 300)) / 4,
                *shape,
            ]
        )
    # shrink toward zero for fringe prospects, never erase option value on the bench
    x *= np.sqrt(np.minimum(1, f[:, None] * 3))
    return np.column_stack(
        [x] + [x * a.pos.eq(pos).to_numpy(float)[:, None] for pos in om.POS]
    )


def grid():
    return list(
        product(
            M + ["cash"], ["all", "vol"], [10, 100, 500], [0.125, 0.25, 0.5, 0.75, 1.0]
        )
    )


def adjust(a, d, t, rates, opts, standalone=False):
    # Use only complete years prior to t. Repeated outcomes share one vote.
    d = d[d.season < t].copy()
    # Confirmation uses a fixed replay window even as the forecast origin
    # advances. A missing player inside a replay year earned zero. A season
    # outside the label window supplies no observations, even for older bases.
    tr = a[a.season.isin(d.season)].copy()
    te = a[a.t == t].copy()
    tr["mass"] = 1 / tr.groupby(["player_id", "season"]).h.transform("size")
    key = pd.MultiIndex.from_arrays([tr.player_id, tr.season])
    live = slopes(d, d, "seasonal", "cash", 1e10)
    y = {}
    for m in sorted(set(o[0] for o in opts)):
        value = d.cash if m == "cash" else slopes(d, d, m, "cash", rates[m])
        delta = (
            pd.Series(np.asarray(value) - live, index=pd.MultiIndex.from_frame(d[KEY]))
            .reindex(key)
            .fillna(0)
            .to_numpy()
        )
        if standalone:
            # Predict the rate-converted target with the incumbent as offset.
            target = (
                pd.Series(np.asarray(value), index=pd.MultiIndex.from_frame(d[KEY]))
                .reindex(key)
                .fillna(0)
                .to_numpy()
            )
            delta = target - tr.nfl.to_numpy()
        y[m] = delta
    # Forecast changes of target at identical game odds, not raw replay returns.
    Y = np.column_stack(list(y.values()))
    rules = {}
    for mode, ridge in sorted(set((o[1], o[2]) for o in opts)):
        X = design(tr, mode)
        V = design(te, mode)
        w = tr.mass.to_numpy()
        z = V @ np.linalg.solve(
            X.T @ (w[:, None] * X) + np.eye(X.shape[1]) * ridge, X.T @ (w[:, None] * Y)
        )
        for i, k in enumerate(y):
            rules[k, mode, ridge] = z[:, i]
    change = np.column_stack([rules[m, mode, r] * step for m, mode, r, step in opts])
    # Portion of the remaining price supplied by the veteran estimate.
    delta = (
        np.maximum(-te.nfl.to_numpy()[:, None], change)
        * (te.factor * (1 - te.weight)).to_numpy()[:, None]
    )
    assert np.isfinite(delta).all()
    return te, delta


def select(standalone=False):
    opts = [o for o in grid() if not standalone or o[1] == "all"]
    scores = []
    cfg = {}
    for lg in LG:
        d = data(lg, 2020)
        cfg[lg] = {k: measurement(d, k) for k in ["cash", "title"]}
        v = panel(lg, 2019)
        a = annual(v, lg, d)
        for t in [2018, 2019]:
            test, delta = adjust(
                a, d, t, measurement(d[d.season < t], "cash"), opts, standalone
            )
            use = (test.season <= 2020).values
            y = (
                d.set_index(KEY)
                .cash.reindex(pd.MultiIndex.from_arrays([test.player_id, test.season]))
                .fillna(0)
                .values
            )
            live = (
                np.choose(test.h - 1, [test["base" + str(j)].values for j in range(5)])
                * 37
            )
            err = (live - y)[use, None]
            scores.append(((err + delta[use]) ** 2).mean(0) / (err**2).mean())
    x = pd.DataFrame(opts, columns=["target", "design", "ridge", "step"])
    x["relative"] = np.mean(scores, axis=0)
    best = x.sort_values("relative").drop_duplicates("target")
    print(best)
    cfg["options"] = [opts[i] for i in best.index]
    prefix = "direct-" if standalone else ""
    (D / (prefix + "rules.json")).write_text(json.dumps(cfg, indent=2) + "\n")
    x.to_csv(D / (prefix + "tuning.csv"), index=False)


if __name__ == "__main__":
    select("--standalone" in sys.argv)
