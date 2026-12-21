"""Annual mechanism challenges on identical Week 14 universes."""

from evaluate import D, X, os, Path, pd, np, run, write, names
from nfl import T, panel
from itertools import product


def arr(d, k):
    return T.book.arr(d, k)


def money(a):
    return a @ T.W * 37


def read(stage, lg):
    v = panel(stage, lg).reset_index(drop=True)
    v["old"] = money(arr(v, "base"))
    v["earned"] = 37 * v.paidcash
    v["truth"] = v.earned + v.balance * 37
    return v


def annual_mask(d):
    return np.isfinite(arr(d, "cash"))


def info(v, stage, lg):
    d = v[v.kind.ne("pick")].copy()
    raw = T.RAW
    keys = ["t", "player_id"]
    jobs = (
        pd.read_parquet(Path(os.environ["Y"]) / f"roles-{stage}.parquet")
        .query("h==1")
        .set_index(keys)
    )
    d = d.join(jobs[["starter", "opener2", "unit35"]], on=keys).join(
        pd.read_pickle(X / f"pass-{stage}-{lg}.pkl").set_index(keys), on=keys
    )

    for t, g in d.groupby("t"):
        r = (
            T.table(t, 14, "roster_weekly", ["gsis_id", "week", "team"])
            .sort_values("week")
            .drop_duplicates("gsis_id", keep="last")
            .set_index("gsis_id")
        )
        teams = g.player_id.map(r.team)
        # A veteran ahead of him must have started at least six team games. No future depth charts.
        reg = g[g.pos.eq("QB") & g.exp.gt(0) & g.ns.ge(6)]
        d.loc[g.index, "blocked"] = teams.isin(
            teams.loc[reg.index].dropna()
        ) & ~g.index.isin(reg.index)
        a = pd.read_parquet(
            raw / f"stats_player_week_{t}.parquet",
            filters=[("season_type", "=", "REG"), ("week", "<=", 14)],
        )
        rb = a[a.position == "RB"].copy()
        rb["touch"] = rb.carries + rb.targets
        part = rb[rb.week.ge(10)].groupby("player_id").touch.mean()
        d.loc[g.index, "recent_work"] = g.player_id.map(part)
    return d.fillna(0)


def annual_exposure(d, tr, k):
    # Predict next-season RB opportunities conditional on live price, share, role, age,
    # availability and draft investment. Convert the partial change at each horizon
    # through the same fold's estimated marginal cash per additional opportunity.
    med = k == "A02"
    w = (d.opp / (d.g + 1)).values
    role = (
        np.minimum(1, d.prev / 12) * np.minimum(1, d.g / 6) * np.minimum(1, w / 8)
    ).values
    out = []
    for h in range(5):
        old = d["base" + str(h)].values * 37
        y = d["usage" + str(h)].values
        cash = d["cash" + str(h)].values * 37
        m = np.asarray(
            tr
            & (d.t + h + 1 <= 2015)
            & d.pos.eq("RB")
            & np.isfinite(y)
            & np.isfinite(cash)
        )
        if not med:
            m = m & d.exp.le(2).values
        # No yearly evidence beyond the training cutoff.
        if not m.any():
            out.append(np.zeros((len(d), 3)))
            continue
        b = np.c_[
            np.ones(len(d)),
            old / 80,
            np.sqrt(old.clip(0) / 80),
            d.share * 5,
            d.g / 12,
            d.prev / 12,
            w / 10,
            (d.age - 25) / 5,
            d.exp / 5,
            d.recent_work / 10,
        ]
        capital = np.log(105 / d.pick.clip(1, 300)).values
        medical = np.minimum(d.lost, 14 - d.g).values / 6
        if med:
            b = np.c_[b, capital]
            extra = medical
            restore = role * np.clip((30 - d.age.values) / 5, 0, 1)
        else:
            b = np.c_[b, medical]
            extra = capital
            restore = np.clip((3 - d.exp.values) / 3, 0, 1) * np.clip(
                (d.g.values + 1) / 5, 0, 1
            )

        def resid(x):
            return x[m] - b[m] @ np.linalg.lstsq(b[m], x[m], rcond=1.0e-6)[0]

        f = resid(extra)
        u = resid(y)
        target = resid(cash)
        dollars = np.clip(u @ target / (u @ u + 1e-5), 0, 3)
        delta = (np.maximum(0, f @ u) / (f @ f + np.array([10, 100, 500]))) * dollars
        out.append((extra * restore)[:, None] * delta)
    return np.stack(out, axis=1)


def protect(base, prior, starts, eligible, slot, step):
    # Annual protection only. Positive floor cannot grow just from sitting longer.
    share = (
        step
        * eligible
        * np.clip(np.log(65 / slot) / 3, 0, 1)
        * (1 + 0.25 * np.clip(starts / 8, 0, 1))
    )
    return base + np.maximum(prior - base, 0) * share[:, None]


def select(d, k):
    # Outer development only. Drop each origin when estimating its workload effects.
    sel = d.t <= 2014
    q = np.zeros((len(d), 5, 3))
    for t in sorted(d.t[sel].unique()):
        te = d.t.eq(t)
        q[te] = annual_exposure(d, sel & ~te, k)[te]
    q[~sel] = annual_exposure(d, sel, k)[~sel]
    ans = {}
    base = arr(d, "base") * 37
    for i, step in product(range(3), [0.125, 0.25, 0.5, 1]):
        delta = np.maximum(-base, np.minimum(0.25 * (base + 5), step * q[:, :, i]))
        ans[f"{[10,100,500][i]}-{step}"] = delta @ T.W
    return ans


def tails(d, stage, lg):
    last = 2015 if stage == "early" else 2025
    g = d[d.t.le(2014) if stage == "early" else d.t.ge(2016)]

    def get(w):
        x = pd.concat(
            [
                pd.read_parquet(X / f"{lg}-{last}-{p}-{w}.parquet")
                for p in ["RB", "WR", "QB", "TE"]
            ]
        )
        return (
            x.set_index(["t", "player_id"])
            .loc[pd.MultiIndex.from_frame(g[["t", "player_id"]])]
            .reset_index()
        )

    b = get(0.75)
    np.testing.assert_allclose(g.factor, b.factor, atol=1e-7)
    weight = np.tile(g.weight.to_numpy()[:, None], (1, 5))
    # Use deployed TE exposure and job protection rather than stale archived blend weights.
    te = g.pos.eq("TE").values
    gap = arr(b, "p") - arr(b, "n")
    inferred = np.divide(
        arr(g, "base") - arr(b, "n"), gap, out=weight.copy(), where=abs(gap) > 1e-7
    )
    weight[te] = inferred[te]
    # After career season seven the "prior" column is a copy of the NFL leg.
    weight[g.exp.eq(2).values, 4] = 0
    assert weight.min() > -1e-5 and weight.max() < 1.00001
    for w in [0.5, 0.625, 0.875, 1]:
        alt = get(w)
        change = arr(alt, "n") - arr(b, "n")
        jobs = g.pos.eq("QB") & g.exp.le(2) & g["job" + str(w)].gt(0)
        # For young QBs apply the actual jobs-aware career ratio to the NFL dollars.
        part = arr(g, "base") - weight * arr(b, "p")
        effect = change * (1 - weight)
        effect[jobs] = part[jobs] * (g.loc[jobs, "job" + str(w)].values[:, None] - 1)
        yield w, g.index, money(effect + (arr(alt, "p") - arr(b, "p")) * weight)


def arms(lg):
    v = pd.concat([read(s, lg) for s in ["early", "later"]], ignore_index=True)
    d = pd.concat(
        [info(v[v.t <= 2014], "early", lg), info(v[v.t >= 2016], "later", lg)]
    )
    young = d.exp.le(2)
    qb = d.pos.eq("QB")
    rb = d.pos.eq("RB")
    test = {
        "A02": rb & d.absence & ((d.g >= 3) | (d.prev >= 3)),
        "A14": rb & young,
        "A08": qb & young & d.pick.le(64),
        "A13": qb & d.ns.ge(3),
        "A42": d.age > 0,
    }
    options = {k: select(d, k) for k in ["A02", "A14"]}
    base = arr(d, "base")
    prior = arr(d, "p")
    # Rookie blocked behind an established passer or documented rookie absence.
    # In year two only protect players who have not already had a long trial.
    eligible = (
        d.exp.eq(0) & (d.blocked.astype(bool) | d.medical | d.starter.eq(1))
    ) | (d.exp.eq(1) & d.medical & d.starter.eq(1))
    options["A08"] = {}
    for power, step in product([1, 2], [0.0625, 0.125, 0.25, 0.5]):
        merit = np.clip((d.opener2.values + 0.25) / 1.25, 0.2, 1) ** power
        value = lambda n: money(
            protect(
                base, prior, n, eligible.values * merit, d.pick.values.clip(1), step
            )
        )
        assert np.all(np.diff(np.array([value(i) for i in range(15)]), axis=0) >= -1e-7)
        options["A08"][f"{power}-{step}"] = value(d.ns.values) - d.old.values
    options["A13"] = {}
    threshold = 15.305364 if lg == "sf" else 17.644286
    for n, step in product([10, 20, 100], [0.125, 0.25, 0.5, 1]):
        trusted = (
            d.starter.eq(1)
            & ~d.medical
            & d.rate.gt(threshold)
            & d.recent_n.ge(2)
            & d.opener2.gt(0.35)
        )
        opportunity = np.clip((d.opener2 - 0.35) / 0.4, 0, 1) * np.clip(
            (d.rate - threshold) / 3, 0, 1
        )
        options["A13"][f"{n}-{step}"] = (
            trusted * opportunity * step * d["rel" + str(n)].clip(lower=0)
        ).to_numpy()
    options["A42"] = {}
    for stage in ["early", "later"]:
        for w, idx, m in tails(d, stage, lg):
            options["A42"].setdefault(str(w), pd.Series(0.0, index=d.index)).loc[
                idx
            ] = m
    return v, d, test, options


def main():
    ids = names()
    books = {lg: arms(lg) for lg in T.LG}
    rows = []
    log = []
    for k in books["sf"][2]:
        losses = []
        for lg, (v, d, test, opt) in books.items():
            m = test[k] & d.t.le(2014)
            diff = pd.DataFrame(opt[k], index=d.index)[m]
            err = d.old[m] - d.truth[m]
            loss = diff.add(err, axis=0) ** 2
            loss = (
                loss.groupby(d.t[m]).mean().mean()
                / (err**2).groupby(d.t[m]).mean().mean()
            )
            if k == "A42":
                # Also compare against cash actually observed in the short early book.
                target = d.earned[m]
                paid = diff.add(d.old[m] - target, axis=0) ** 2
                loss = (
                    loss
                    + paid.groupby(d.t[m]).mean().mean()
                    / ((d.old[m] - target) ** 2).groupby(d.t[m]).mean().mean()
                ) / 2
            losses.append(loss)
        cv = pd.concat(losses, axis=1).mean(axis=1)
        rule = cv.idxmin()
        log.extend(
            dict(id=k, rule=t, loss=s, selected=t == rule) for t, s in cv.items()
        )
        for lg, (v, d, test, opt) in books.items():
            v[k] = 0.0
            v.loc[d.index, k] = np.where(test[k], opt[k][rule], 0)
            v[k] = np.maximum(-v.old, v[k])
            v["new"] = v.old + v[k]
            rows.append(
                run(k, lg, v, v.index.isin(d.index[test[k]]) & v.t.gt(2015), rule)
            )
    for lg, (v, d, test, opt) in books.items():
        v = v[v.t >= 2016].copy()
        v.to_pickle(X / f"football-{lg}.pkl")
        print(
            d[d.pos.eq("QB") & d.t.ge(2016)]
            .assign(name=d.player_id.map(ids))
            .query(
                'name in ["Josh Rosen","Colt McCoy","Lamar Jackson","Patrick Mahomes","J.J. McCarthy"]'
            )
            .join(v[["A08", "A13"]])[["name", "t", "A08", "A13"]]
        )
    pd.DataFrame(log).to_csv(D / "choice.csv", index=False)
    write(rows, "football")


if __name__ == "__main__":
    main()
