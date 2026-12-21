"""Frozen Week 14 books, only publicly observable features, no live writes."""

import os, sys
from pathlib import Path
from score import np, pd, paired, review, save, D, weights

sys.path.insert(0, str(D.parent / "shortlist"))
from medical import T, panel
from lightgbm import LGBMRegressor

raw = T.RAW


def features():
    ids = pd.read_parquet(raw / "players.parquet").drop_duplicates("gsis_id")
    sid = ids.set_index("pfr_id").gsis_id
    assert sid.dropna().index.dropna().is_unique
    sid = sid[~sid.index.isna()]
    cont = pd.read_parquet(raw / "contracts.parquet")
    rows = []
    for t in range(2008, 2025):
        a = pd.read_parquet(
            raw / f"stats_player_week_{t}.parquet",
            filters=[("season_type", "=", "REG"), ("week", "<=", 14)],
        )
        a = a[a.position.isin(["QB", "RB", "WR", "TE"])].sort_values("week")
        a["p"] = a.fantasy_points_ppr.fillna(0) - a.receptions.fillna(0) * 0.5
        a["op"] = a.carries + a.targets
        a["teamop"] = a.groupby(["team", "position", "week"]).op.transform("sum")
        a["qa"] = a.groupby(["team", "week"]).attempts.transform("sum")
        a["qy"] = a.groupby(["team", "week"]).passing_yards.transform("sum")
        a["recent"] = a.p.where(a.week > 10)
        a["earlier"] = a.p.where(a.week <= 10)
        a["lately"] = a.op.where(a.week > 10)
        s = a.groupby("player_id")
        v = s.agg(
            ppg=("p", "mean"),
            sd=("p", "std"),
            work=("op", "mean"),
            last=("recent", "mean"),
            first=("earlier", "mean"),
            latestop=("lately", "mean"),
            rush=("carries", "mean"),
            targets=("targets", "mean"),
            air=("receiving_air_yards", "mean"),
            nstat=("p", "size"),
            yards=("rushing_yards", "mean"),
            yd=("receiving_yards", "mean"),
        )
        v["qa"] = s.qa.mean()
        v["ypa"] = s.qy.sum() / s.qa.sum().clip(lower=1)
        v["workshare"] = s.op.sum() / s.teamop.sum().clip(lower=1)
        v["eff"] = (v.yards + v.yd) / (v.work + 1)
        v["relative"] = v.ppg - v.ppg.groupby(s.position.last()).transform("mean")
        e = pd.read_parquet(
            raw / f"ep_weekly_{t}.parquet", filters=[("week", "<=", 14)]
        )
        v["expected"] = (
            (e.total_fantasy_points_exp - e.receptions_exp * 0.5)
            .groupby(e.player_id)
            .mean()
        )
        if t >= 2012:
            z = pd.read_parquet(
                raw / f"snap_counts_{t}.parquet",
                filters=[("week", "<=", 14), ("game_type", "=", "REG")],
            )
            v["snap"] = z.offense_pct.groupby(z.pfr_player_id.map(sid)).mean()
        # Only earlier signed deals. Do not use active status, realized pay or current team.
        f = (
            cont[cont.year_signed.between(t - 4, t - 1)]
            .sort_values("year_signed")
            .drop_duplicates("gsis_id", keep="last")
            .set_index("gsis_id")
        )
        v["pay"] = np.log1p(f.guaranteed.clip(lower=0))
        v["term"] = (f.year_signed + f.years - t).clip(0, 5)
        rows.append(v.assign(t=t).reset_index())
    a = pd.concat(rows)
    a["snap"] = a.snap.fillna(0)
    for j in range(1, 5):
        a = a.merge(
            a[["player_id", "t", "ppg", "nstat"]]
            .assign(t=a.t + j)
            .rename(columns={"ppg": f"lag{j}", "nstat": f"ng{j}"}),
            how="left",
            on=["player_id", "t"],
        )
    return a, ids.set_index("gsis_id").display_name


def load(lg, feat):
    v = pd.concat([panel(k, lg) for k in ["early", "later"]], ignore_index=True)
    v["old"] = T.book.arr(v, "base") @ T.W * 37
    v["truth"] = (v.paidcash + v.balance) * 37
    v["earned"] = v.paidcash * 37
    a, names = feat
    v = v.merge(a, on=["player_id", "t"], how="left", validate="m:1")
    v["name"] = v.player_id.map(names)
    return v


def specs(d):
    g = d.g
    a = d.age
    p = d.old
    prior = T.book.arr(d, "p") @ T.W * 37
    rb = d.pos == "RB"
    te = d.pos == "TE"
    wr = d.pos == "WR"
    qb = d.pos == "QB"
    sk = ~qb
    young = d.exp <= 2
    tier = np.log(301 / d.pick.clip(1, 300))
    strength = g / (4 + g)
    ls = np.c_[d.ppg, d.lag1, d.lag2, d.lag3, d.lag4]
    ns = np.c_[g, d.ng1, d.ng2, d.ng3, d.ng4]
    peak = np.sort(ls[:, :3] * ns[:, :3] / (ns[:, :3] + 3), axis=1)[:, 1:].mean(1)
    rec = np.average(ls * ns / (ns + 3), axis=1, weights=[5, 4, 3, 2, 1])
    n = d.ns
    q = qb & (n >= 3)
    anypos = a > 0
    gap = prior - p

    def signed(mask, *cols):
        return mask, np.nan_to_num(np.column_stack(cols)), True

    def learn(mask, *cols):
        return mask, np.nan_to_num(np.column_stack(cols).astype(float)), False

    return {
        "wrup": signed(wr & young, (p + 37) / (1 + d.exp), 37 + prior),
        "tecut": signed(
            te & young & (g >= 3),
            -p * (1 - d.targets / 4).clip(0, 1),
            -p * (1 - d.workshare * 2).clip(0, 1),
        ),
        "qseat": signed(
            qb & young & (d.pick <= 64),
            gap * (1 - n / 10).clip(0, 1),
            gap * (1 - n / (g + 1)) * tier / 5,
        ),
        "qdur": signed(
            q & young, p * (n / 13) * (d.rate / 18).clip(0, 1), p * d.latest / 5
        ),
        "oldqb": signed(
            q & (a >= 30), -p * ((a - 30) / 6).clip(0, 1), -p * (1 - d.latest / 6)
        ),
        "rbuse": signed(
            rb & young,
            -gap * d.weight * (d.work / 15).clip(0, 1),
            -gap * d.weight * (d.opp / 120).clip(0, 1),
        ),
        "legs": signed(q, p * (d.ground / 5).clip(0, 1), 37 * d.rush / 5),
        "relief": signed(q, p * (d.dilution / 10).clip(0, 1), 37 * d.dilution / 4),
        "pedigree": signed(
            rb & young,
            (p + 37) * np.log(105 / d.pick.clip(1, 300)) / 4,
            (p + 37) * np.log(105 / d.pick.clip(1, 300)) / 4 * (1 + d.workshare),
        ),
        "touches": learn(
            rb, d.workshare, d.latestop, d.work, d.rush, d.targets, tier * d.workshare
        ),
        "blocked": signed(
            young & (d.exp < 2),
            gap * (d.lost / (g + 3)).clip(0, 1),
            gap * (1 - d.share * 4).clip(0, 1) * (1 - g / 18),
        ),
        "trees": learn(
            anypos,
            p,
            a,
            g,
            d.prev,
            d.ppg,
            d.lag1,
            d.lag2,
            d.work,
            d.workshare,
            tier,
            d.avail,
            d.sd,
            d.ns,
            d.rate,
            d.exp,
            d.targets,
            d.latestop,
            d.base0,
            d.base4,
        ),
        "rate": learn(
            anypos,
            d.ppg * strength,
            d.lag1,
            d.ppg * d.avail,
            d.avail,
            d.prev,
            g,
            d.age * d.avail,
        ),
        "usage": learn(
            sk,
            d.qa,
            d.ypa,
            d.rush,
            d.targets,
            d.eff,
            d.workshare,
            d.air,
            d.expected,
            d.yards,
            d.yd,
        ),
        "contract": learn(anypos, d.pay, d.term, d.term * d.pay),
        "snaps": learn(
            sk & (d.t >= 2012),
            d.snap,
            d.targets / (d.snap + 0.1),
            d.work / (d.snap + 0.1),
            d.snap * d.latestop,
        ),
        "exception": signed(
            wr & young & (d.pick.between(65, 105)) & (p < 150), 37 + p, 37 + prior
        ),
        "scale": learn(qb, d.relative, d.ppg - d.relative, d.rate - d.ppg + d.relative),
        "passer": learn(wr | te, d.ypa, d.qa, d.ypa * d.targets, d.qa * d.targets),
        "history": learn(anypos, rec, d.lag1, d.lag2, d.ppg - rec),
        "age": learn(
            anypos,
            a,
            np.maximum(0, a - 26),
            np.maximum(0, a - 30),
            np.maximum(0, a - 33),
        ),
        "peak": learn(
            anypos,
            peak,
            np.maximum(0, peak - d.ppg),
            np.sort(ls * ns, axis=1)[:, -3:].mean(1),
        ),
        "ceiling": signed(
            anypos, p * np.minimum(p / 600, 1.5), p * ((d.ppg - 12) / 12).clip(0, 1)
        ),
        "xf": learn(
            sk, d.expected - d.ppg, d.expected, (d.expected - d.ppg) * strength
        ),
        "trend": learn(
            anypos, d["last"] - d["first"], d.latestop - d.work, d.latest, d.lost
        ),
        "mean": signed(
            anypos,
            p.groupby([d.pos, d.t]).transform("mean") - p,
            (p.groupby([d.pos, d.t]).transform("mean") - p) * (1 - strength),
        ),
        "soph": signed(d.exp == 0, p + 37, prior + 37),
        "qgames": learn(
            qb, d.ns, d.latest, d.avail, d.rate, n * tier, d.latest * d.avail
        ),
        "flat": signed(anypos, np.sqrt(p) * 12 - p, (p + 10) * np.log(200 / (p + 10))),
        "qbprob": learn(
            wr,
            d.qa * d.workshare,
            d.workshare,
            d.ypa * d.targets,
            d.targets / (d.qa + 1),
        ),
        "soft": signed(
            q,
            37 * np.exp(-(((d.rate - 15) / 4) ** 2)),
            p * np.exp(-(((d.rate - 16) / 5) ** 2)),
        ),
        "cal": learn(anypos, p, d.base0, d.base1, d.base3, d.base4, np.log(1 + p)),
        "horizon": learn(
            anypos,
            37 * (d.base0 + d.base1 / 1.08 + d.base2 / 1.08**2),
            p - 37 * d.base4 / 1.08**4,
            p,
        ),
        "chain": signed(
            anypos, d.base4 * 37, d.base4 * 37 * ((34 - a) / 10).clip(0, 1)
        ),
        "guard": signed(anypos, p * (d.factor - 1), -p * (d.factor - 1)),
    }


def fit(d, x, mask, sign, k):
    price = d.old.to_numpy()
    limit = 0.4 * (37 + price)
    y = d.truth.to_numpy()
    pos = pd.get_dummies(d.pos).to_numpy(float)
    mask = np.asarray(mask)
    years = d.t.to_numpy()
    tr = mask & (years <= 2014)
    assert tr.sum() > 10, (k, tr.sum())

    def estimate(i, j):
        if sign:
            return np.column_stack(
                [x[j] * s for s in [0.03125, 0.0625, 0.125, 0.25, 0.5]]
            )

        def scale(u):
            return ((u - u[i].mean(0)) / np.maximum(0.01, u[i].std(0))).clip(-4, 4)

        if k == "trees":
            preds = []
            for leaves in (5, 12):
                for offset in [0, 1]:
                    model = LGBMRegressor(
                        n_jobs=1,
                        n_estimators=90,
                        learning_rate=0.04,
                        num_leaves=leaves,
                        min_child_samples=35,
                        reg_lambda=15,
                        verbosity=-1,
                        random_state=191219,
                    )
                    a = np.c_[x, pos]
                    model.fit(a[i], (y - price * offset)[i])
                    delta = model.booster_.predict(a[j], num_threads=1) - price[j] * (
                        1 - offset
                    )
                    preds.extend(delta * s for s in [0.1, 0.25, 0.5, 1])
            return np.column_stack(preds)
        m = scale(x)
        base = np.c_[np.ones(len(y)), price / 150, pos, pos * price[:, None] / 150]
        preds = []
        for u in [
            m,
            np.c_[
                m,
                m**2,
                m * price[:, None] / 250,
                (m[:, :, None] * pos[:, None, :]).reshape(len(y), -1),
            ],
        ]:
            if k not in ["age", "cal", "horizon"]:
                u = u - base @ np.linalg.lstsq(base[i], u[i], rcond=1e-6)[0]
            else:
                u = np.c_[base, u]
            u = scale(u) if k not in ["cal", "horizon", "age"] else u
            for l in (25, 150, 1000):
                delta = u[j] @ np.linalg.solve(
                    u[i].T @ u[i] + np.eye(u.shape[1]) * l, u[i].T @ (y - price)[i]
                )
                preds.extend(delta * s for s in [0.125, 0.375, 1])
        return np.column_stack(preds)

    def clip(delta, j):
        return delta.clip(-np.minimum(price[j], limit[j])[:, None], limit[j, None])

    losses = []
    for yr in sorted(set(years[tr])):
        i = tr & (years != yr)
        j = tr & (years == yr)
        z = clip(estimate(i, j), j)
        losses.append(np.mean((price[j, None] + z - y[j, None]) ** 2, axis=0))
    sel = np.argmin(np.mean(losses, axis=0))
    j = mask & (years > 2015)
    result = price.copy()
    result[j] += clip(estimate(tr, j), j)[:, sel]
    assert np.isfinite(result).all()
    return result, int(sel)


def execute(lg, feat):
    v = load(lg, feat)
    d = v[v.kind.ne("pick")].fillna(0).copy()
    records = []
    examples = []
    for k, (mask, x, s) in specs(d).items():
        q, sel = fit(d, x, mask, s, k)
        v["new"] = v.old
        v.loc[d.index, "new"] = q
        anchors = d.index[mask & (d.t >= 2016)]
        a = paired(v.loc[anchors], v[v.t >= 2016])
        r = review(a, k, lg, sel)
        print(lg, k, sel, r["flips"], round(r["gain"], 3), flush=True)
        records.append(r)
        examples.append(a.assign(lg=lg, id=k))
    return records, examples


if __name__ == "__main__":
    feat = features()
    rs = []
    ex = []
    for lg in T.LG:
        r, x = execute(lg, feat)
        rs += r
        ex += x
    save(rs, ex, D, "nfl")
