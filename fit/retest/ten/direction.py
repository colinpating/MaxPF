"""Reprice each young passer at nested histories of starts, holding scoring fixed."""

import sys
from football import X, D, T, pd, np, info, names, arr, money, protect, run, write

sys.modules.pop(
    "medical", None
)  # young_qb and shortlist each have their own medical.py
from qbs import r, pickle
from fit.young_qb import roles


def jobgrid(f, labels, t):
    # Previously observed starts, in reverse order from latest to earliest. Include the
    # next promotion for sitters and one through 13 consecutive starts for non-starters.
    test = f[f.t.eq(t) & f.e.between(0, 2)].copy()
    n = test.startcount
    total = (n / test.fraction.replace(0, np.nan)).fillna(13).clip(lower=13)
    append = []
    for j in range(14):
        # For a current starter: keep the most recent start first. For a sitter, give
        # him the job at the first opportunity. Benched passers are out of scope.
        s = np.minimum(j, total)
        r4 = np.where(
            n > 0, np.minimum(s, test.recent_n) + np.maximum(0, s - n), s
        ).clip(0, 4)
        tmp = test.assign(
            fraction=s / total,
            recent=r4 / 4,
            recent_n=r4,
            starter=float(j > 0),
            starts=test.starts - n + s,
            level=j,
        )
        append.append(tmp)
    # Reuse the original training indices. Only the prediction rows change.
    expanded = pd.concat([f, *append], ignore_index=True)
    z = roles.predict(expanded, labels, t, penalties=(2,))
    return z[z.level.notna()].set_index(["level", "player_id", "h"])


def permission(df):
    # One game worth of missing neutral production (12 points per 35 dropbacks)
    # exhausts the extra prior. QB runs count toward scoring. No charge for sitting.
    games = pd.read_parquet(
        T.RAW / f"stats_player_week_{df.t.iloc[0]}.parquet",
        filters=[
            ("season_type", "=", "REG"),
            ("week", "<=", 14),
            ("position", "=", "QB"),
        ],
    )
    off = (
        games.fantasy_points_ppr
        - 0.5 * games.receptions
        - (games.attempts + games.sacks_suffered) * 12 / 35
    )
    return (
        (1 + df.player_id.map(off.groupby(games.player_id).sum()).fillna(0) / 12)
        .clip(0, 1)
        .values
    )


def audit():
    ids = names()
    f, l = roles.features(2025)
    paths = {t: jobgrid(f, l, t) for t in range(2016, 2025)}
    orig = pd.read_parquet(r.Y / "roles-later.parquet").set_index(
        ["t", "player_id", "h"]
    )
    with open(r.Y / "later.pkl", "rb") as file:
        pars = pickle.load(file)
    train = r.grid(False)
    for lg in T.LG:
        v = pd.read_pickle(X / f"football-{lg}.pkl")
        d = info(v, "later", lg)
        young = d.pos.eq("QB") & d.exp.le(2) & d.pick.le(64)
        v["protected"] = v.old + v.A08
        v["guarded"] = v.protected
        grid = []
        for t, a in d[young].groupby("t"):
            hold = permission(a)
            v.loc[a.index, "guarded"] = a.old + hold * v.loc[a.index, "A08"]
            a = a[
                a.exp.eq(0)
                & (
                    a.starter.eq(1)
                    | ((a.blocked.astype(bool) | a.medical) & a.ns.eq(0))
                )
            ]
            a = a[a.player_id.isin(paths[t].index.get_level_values("player_id"))].copy()
            if a.empty:
                continue

            def val(job):
                return r.fit(
                    a,
                    train[train.t + train.h < t],
                    0,
                    r.om.RULE[lg][0],
                    t,
                    pars[lg, t],
                    job,
                )

            z = val(orig.loc[t])
            w = a.weight.values[:, None]
            slot = a.pick.values.clip(1)
            seq = []
            no_prior = []
            strength = permission(a)
            for j in range(14):
                job = paths[t].loc[j]
                base = np.maximum(0, arr(a, "base") + (1 - w) * (val(job) - z))
                prob = job.xs(1, level="h").reindex(a.player_id).opener2.values
                eligible = np.where(j > 0, True, a.blocked | a.medical)
                credit = protect(
                    base, arr(a, "p"), j, eligible * (prob + 0.25) / 1.25, slot, 0.5
                )
                no_prior.append(money(base))
                seq.append(money(credit))
            free = np.vstack(seq)
            bound = np.maximum.accumulate(free, axis=0)
            lower = np.minimum.accumulate(np.vstack(no_prior)[::-1], axis=0)[::-1]
            safe = (1 - strength) * lower + strength * bound
            assert np.diff(safe, axis=0).min() >= -1.0e-7
            assert np.diff(bound, axis=0).min() >= 0
            for i, (ix, row) in enumerate(a.iterrows()):
                j = int(min(13, row.startcount))
                if row.startcount <= 13 and row.ns == row.startcount:
                    np.testing.assert_allclose(
                        free[j, i], v.loc[ix, "protected"], atol=0.01
                    )
                    v.loc[ix, "protected"] = bound[j, i]
                    v.loc[ix, "guarded"] = safe[j, i]
                grid.append(
                    (
                        t,
                        ids.get(row.player_id),
                        j,
                        free[0, i],
                        free[1, i],
                        np.diff(free[:, i]).min(),
                        bound[0, i],
                        bound[1, i],
                        bound[3, i],
                        (bound - free)[:, i].max(),
                        strength[i],
                        safe[0, i],
                        safe[1, i],
                        safe[3, i],
                        safe[j, i],
                    )
                )
        z = pd.DataFrame(
            grid,
            columns="year name starts raw0 raw1 worst_step zero first third max_lift support safe0 safe1 safe3 quote".split(),
        )
        print(
            lg,
            len(z),
            z.worst_step.min(),
            (z.worst_step < 0).sum(),
            z[z.starts == 0].head(),
            flush=True,
        )
        z.to_csv(D / f"passer-{lg}.csv", index=False, float_format="%.4f")
        v["new"] = v.protected
        yield run(
            "envelope",
            lg,
            v,
            pd.Series(v.index.isin(d.index[young]), index=v.index),
            check=False,
        )
        demoted = d.index[young & d.ns.gt(0) & d.starter.eq(0) & ~d.medical]
        v.loc[demoted, "guarded"] = v.loc[demoted, "old"]
        assert v.loc[demoted, "guarded"].equals(v.loc[demoted, "old"])
        v["new"] = v.guarded
        yield run(
            "guarded",
            lg,
            v,
            pd.Series(v.index.isin(d.index[young]), index=v.index),
            check=False,
        )
        v["new"] = v.old
        for t, g in v.groupby("t"):
            mask = g.player_id.isin(r.removals(t, 14)[10].index)
            v.loc[g.index, "new"] += g.A13 * mask
        yield run("cameos", lg, v, T.mask(v, "starter"), check=False)
        mask = pd.Series(v.index.isin(d.index[young]), index=v.index) | T.mask(
            v, "starter"
        )
        v["new"] = np.where(v.new > v.old, np.maximum(v.new, v.guarded), v.guarded)
        yield run("guardPair", lg, v, mask, check=False)


if __name__ == "__main__":
    write(list(audit()), "direction")
