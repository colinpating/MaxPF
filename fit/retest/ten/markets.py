"""Distinct decisions at Week 14, after the season, and at matched August prices."""

from evaluate import X, os, Path, pd, np, run, write
from football import read, T, arr
import market as archive
from scipy.optimize import brentq
from scipy.optimize import nnls


def recenter(b):
    # Use the completed-season population and ordering, at the common league-wide scale.
    u = b.close.values.clip(0)
    q = b.old.values
    target = (q @ q) / (q.sum() ** 2)

    def norm(z):
        z = u**z
        return z / z.sum()

    power = brentq(lambda a: (norm(a) @ norm(a)) - target, 0.1, 4)
    y = norm(power) * q.sum()
    np.testing.assert_allclose([y.mean(), y.std()], [q.mean(), q.std()])
    return pd.Series(y, index=b.index)


def closing(lg):
    v = read("later", lg)
    for t, g in v.groupby("t"):
        path = archive.BOOK / f"{lg}-{t+1}-open.pkl"
        if path.exists():
            v.loc[g.index, "close"] = g.player_id.map(
                pd.read_pickle(path).set_index("player_id").inc
            )
    m = v.close.notna()
    v["new"] = v.old
    for _, g in v[m].groupby("t"):
        v.loc[g.index, "new"] = recenter(g)
    yield run("A31", lg, v, m, "closed-scale")
    v["new"] = v.close.fillna(v.old)
    yield run("A31raw", lg, v, m, "raw-close", check=False)
    sm = pd.read_parquet(Path(os.environ["SM"]) / f"dated-{lg}.parquet")
    sm = sm[sm.t.between(2020, 2024) & sm.w.eq(np.where(sm.t.eq(2020), 15, 16))]
    # Assume the smoothed quote has already been received, change matching as well.
    w = v.merge(
        sm[["t", "player_id", "full"]],
        how="left",
        on=["player_id", "t"],
        validate="1:1",
    )
    ok = w.close.notna() & w.full.notna()
    w["old"] = w.full.fillna(w.old)
    w["new"] = w.old
    for _, g in w[ok].groupby("t"):
        w.loc[g.index, "new"] = recenter(g)
    yield run("after54", lg, w, ok, "smoothed-final-cut", check=False)


def consensus(lg):
    v = read("later", lg)
    v = v[v.kind.ne("pick") & v.t.ge(2020 if lg == "sf" else 2019)].copy()
    market = pd.read_parquet(archive.DP / f"published-{lg}.parquet")
    market = market[
        (market.kind == "published")
        & market.use
        & ~market.pick
        & (market.price > 0)
        & market.ok
    ]
    dates = (
        pd.read_parquet(
            T.RAW / "sched.parquet",
            filters=[("game_type", "=", "REG"), ("week", "=", 14)],
            columns=["season", "gameday"],
        )
        .groupby("season")
        .gameday.max()
    )
    for y, b in v.groupby("t"):
        end = pd.Timestamp(dates[y])
        r = market[market.date <= end]
        z = r[r.date == r.date.max()].drop_duplicates("id").set_index("id")
        px = b.player_id.map(z.price)
        v.loc[b.index, "board"] = px * b.old[px.notna()].sum() / px.sum()
        v.loc[b.index, "days"] = (end - r.date.max()).days
    v = v.dropna(subset=["board"])
    gap = v.board - v.old
    guard = (0.10 * 2 ** (-v.days / 28)).where(~v.absence, 0)
    cap = 0.10 * v.old.clip(lower=250)
    v["new"] = v.old + (gap * guard).clip(-cap, cap)
    yield run("A24", lg, v, v.board.gt(0), "guarded-10pct")
    for name, step in [("board", 1), ("mix", 0.1)]:
        yield run(
            name, lg, v.assign(new=v.old + step * gap), v.board.gt(0), name, check=False
        )
    v.to_pickle(X / f"crowd-{lg}.pkl")


def workload(q):
    # Annual opportunity data available at the decision. Return expected backfield control.
    w = q.work.clip(lower=0).values
    g = q.g.to_numpy()
    return np.c_[
        w / (g + 4) / 16,
        (w / (g + 4) / 16) ** 2,
        q.share.values * g / (g + 4),
        q.targets.values / (g + 4) / 6,
    ]


def fit_role(lg, through=None):
    # Estimate how much early RB workload predicts next-two-season error relative
    # to same-price wideouts, holding the other seasons fixed.
    d = read("early" if through is None else "later", lg)
    d = d[
        d.t.le(2013 if through is None else through - 3)
        & d.kind.ne("pick")
        & d.pos.isin(["RB", "WR"])
    ].copy()
    d["work"] = d.opp
    for t, g in d.groupby("t"):
        a = pd.read_parquet(
            T.RAW / f"stats_player_week_{t}.parquet",
            filters=[("season_type", "=", "REG"), ("week", "<=", 14)],
        )
        d.loc[g.index, "targets"] = g.player_id.map(
            a.groupby("player_id").targets.sum()
        ).fillna(0)
    d["err"] = (arr(d, "cash")[:, :2] - arr(d, "base")[:, :2]) @ T.W[:2] * 37
    sets = []
    for _, h in d.groupby("t"):
        rb = h[h.pos.eq("RB")]
        wr = h[h.pos.eq("WR")]
        i, j = np.where(
            abs(rb.old.values[:, None] - wr.old.values)
            <= np.maximum(37, 0.25 * rb.old.values[:, None])
        )
        n = np.bincount(i)[i]
        sets.append(
            (
                workload(rb)[i] / np.sqrt(n[:, None]),
                (rb.err.values[i] - wr.err.values[j]) / np.sqrt(n),
            )
        )

    def learn(q, r):
        return nnls(
            np.vstack([a for a, b in q] + [np.eye(4) * np.sqrt(r)]),
            np.r_[np.concatenate([b for a, b in q]), np.zeros(4)],
        )[0]

    params = [0.1, 1, 5, 25]
    if len(sets) == 1:
        return learn(sets, 25), 25
    errors = [
        np.mean(
            [
                np.sum((a @ learn(sets[:i] + sets[i + 1 :], r) - b) ** 2) / np.sum(b**2)
                for i, (a, b) in enumerate(sets)
            ]
        )
        for r in params
    ]
    best = params[np.argmin(errors)]
    return learn(sets, best), best


def swaps(lg, extra=False):
    coef, reg = fit_role(lg)
    print(lg, reg, coef, flush=True)
    stamp = {}
    market = pd.read_parquet(archive.DP / f"published-{lg}.parquet")
    market = market[
        (market.kind == "published") & market.use & ~market.pick & (market.price > 0)
    ]
    mark = pd.read_parquet(
        Path(os.environ["T"]) / "week-17.parquet",
        filters=[("lg", "=", lg), ("t", "=", 2025)],
    ).set_index("player_id")
    assert mark.closed.all()
    residual = mark[archive.cols] @ T.W * 37
    boards = {}
    for y in range(2021 if lg == "sf" else 2019, 2026):
        w = 16 if y <= 2021 else 17
        old = (
            pd.read_pickle(archive.BOOK / f"{lg}-{y}-open.pkl")
            .set_index("player_id")
            .inc
        )
        allp = pd.read_parquet(
            archive.ROOT / ("100" if lg == "sf" else "50") / f"base-{w}-{y-1}.parquet"
        ).set_index("player_id")
        b = old.combine_first(allp[archive.cols] @ T.W * 37).to_frame("old")
        stats = pd.read_parquet(
            T.RAW / f"stats_player_week_{y-1}.parquet",
            filters=[("season_type", "=", "REG"), ("week", "<=", w)],
        ).copy()
        stats["work"] = stats.carries + stats.targets
        stats["total"] = stats.groupby(["team", "week"]).work.transform("sum")
        usage = stats.groupby("player_id").agg(
            g=("week", "size"),
            work=("work", "sum"),
            targets=("targets", "sum"),
            total=("total", "sum"),
        )
        usage["share"] = usage.work / usage.total.clip(lower=1)
        b = b.join(usage).fillna(0)
        b["plus"] = np.minimum(0.20 * b.old, workload(b) @ coef)
        if extra:
            rolling, pen = fit_role(lg, y)
            b["rolling"] = np.minimum(0.20 * b.old, workload(b) @ rolling)
            print(lg, y, pen, rolling, flush=True)
        boards[y] = b
        stamp[y] = market.loc[
            (market.date.dt.year == y) & (market.date.dt.month == 8), "date"
        ].max()
    for ratio, k in [("1.05", "A83"), ("1.025", "tight")]:
        a = (
            pd.read_parquet(archive.L / f"{lg}-swap-{ratio}.parquet")
            .dropna(subset=["paida", "paidb"])
            .copy()
        )
        for leg, name in [("a", "old"), ("b", "b0")]:
            a[name] = [boards[y].old.get(p, np.nan) for p, y in zip(a[leg], a.year)]
            a["y" if leg == "b" else "truth"] = a["paid" + leg] + a[leg].map(
                residual
            ).fillna(0) * 1.08 ** (
                -(pd.Timestamp("2026-08-28") - a.year.map(stamp)).dt.days / 365.25
            )
        a = a.dropna(subset=["old", "b0"]).rename(
            columns=dict(a="player_id", b="peer", year="t", paida="earned", paidb="e")
        )
        a["b1"] = a.b0
        if extra:
            for label, premium in [
                (
                    "modern",
                    [boards[y]["rolling"].get(p, 0) for p, y in zip(a.player_id, a.t)],
                ),
                ("flat", 0.10 * a.costa),
            ]:
                a["new"] = a.old + premium
                v = a.drop_duplicates(["t", "player_id"])[
                    ["t", "player_id", "old", "new", "earned", "truth"]
                ]
                yield run(label + k, lg, v, v.old.notna(), label, custom=a, check=False)
            continue
        a["new"] = a.old + [boards[y].plus.get(p, 0) for p, y in zip(a.player_id, a.t)]
        v = a.drop_duplicates(["t", "player_id"])[
            ["t", "player_id", "old", "new", "earned", "truth"]
        ]
        yield run(
            k, lg, v, v.old.notna(), f"early-ridge-{reg}", custom=a, check=k == "A83"
        )


if __name__ == "__main__":
    out = []
    for lg in T.LG:
        for f in [closing, consensus, swaps]:
            out.extend(f(lg))
    write(out, "market")
    write([r for lg in T.LG for r in swaps(lg, True)], "swaps")
