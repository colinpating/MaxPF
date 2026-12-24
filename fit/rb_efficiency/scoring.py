"""Translate the incremental role to dollars, then replay the fixed decision book."""

import json
from fit.rb_efficiency.panel import os, pd, np, Path, EXTRA, PAR, ROLE, K, ID, FEATS

DW = Path(os.environ.get("DW", "/tmp/rbe/dw"))
D = Path(__file__).resolve().parent
W = 1.08 ** -np.arange(5)
SEED = 191219


def price(lg, pred, scratch=EXTRA):
    # Use the actual annual components. Change only years 1–3 of the NFL arm.
    arch = pd.read_pickle(DW / f"sfqb/{lg}-later.pkl").copy()
    arch["week"] = 14
    hist = pd.read_parquet(EXTRA / "base.parquet").query("lg==@lg")
    arch = arch.merge(hist[K + ["rate", "beta"]], on=K, how="left", validate="m:1")
    close = pd.read_pickle(DW / f"scoring/close-{lg}.pkl").assign(week=17)
    close["rate"] = close.k * 37
    current = pd.read_csv(
        D.parent
        / "ktc/current"
        / ("dynasty_title" + ("_1qb" if lg == "1qb" else "") + ".csv")
    )
    today = current.rename(
        columns={
            "prior_weight": "weight",
            "career_factor": "factor",
            **{f"t{2027+j}": f"base{j}" for j in range(5)},
        }
    )
    today["weight"] = today.weight.fillna(0)
    today = today.assign(
        t=2026,
        week=15,
        beta=0,
        rate=2.826129149767888 if lg == "sf" else 3.2010671201381937,
    )
    recent = pd.read_csv(D.parent / "ktc/current/prospect_recent.csv")
    shares = json.loads((D.parent / f"ktc/rookie_shares_{lg}.json").read_text())[
        "shares"
    ]["RB"]["share"]
    for i in range(3):

        def prior(r):
            h = int(2027 + i - r.draft_class)
            if h < 5:
                return r[f"title_points_{lg}_{h+1}"]
            return r[f"title_{lg}"] * shares[h] if h < len(shares) else 0.0

        priors = recent[recent.pos.eq("RB")].set_index(ID).apply(prior, axis=1)
        today[f"p{i}"] = today.player_id.map(priors).fillna(0)
    # Both the candidate and the current quote must retain the entire
    # prospect leg, including when the NFL component reaches zero.
    for part in [today, close]:
        for i in range(3):
            part[f"n{i}"] = (
                part[f"base{i}"] - part.weight * part[f"p{i}"].fillna(0)
            ) / (1 - part.weight).clip(lower=1e-12)
            assert part.loc[part.pos.eq("RB"), f"n{i}"].min() >= -1e-8
    v = pd.concat([arch, close, today], ignore_index=True)
    c = pred[(pred.t >= 2016) & ~((pred.t == 2025) & (pred.week != 17))]
    u = (
        c.pivot(index=K, columns="h", values=lg + "Delta")
        .reset_index()
        .rename(columns={h: "delta" + str(h) for h in (1, 2, 3)})
    )
    v = v.merge(u, on=K, how="left", validate="1:1")
    mask = v.delta1.notna() & v.pos.eq("RB")
    assert v.loc[mask, ["weight", "factor", "rate"]].notna().all().all()
    assert (v.loc[mask, "beta"] == 0).all()
    v["old"] = v[[f"base{i}" for i in range(5)]].values @ W * 37
    change = np.zeros(len(v))
    for i in range(3):
        # Historical n is the NFL component before blending.
        b = v[f"base{i}"] * 37
        floor = ((1 - v.weight) * v[f"n{i}"] * 37).fillna(b).clip(upper=b)
        amt = v["delta" + str(i + 1)] * v.rate * v.factor * (1 - v.weight)
        change += np.where(mask, np.maximum(-floor, amt), 0) * W[i]
    v["shift"] = change
    v["new"] = v.old + change
    v["anchor"] = mask
    assert v.loc[~mask, "shift"].eq(0).all() and v.new.min() >= -1e-8
    now = v[(v.t == 2026) & mask].copy()
    now[["name", ID, "old", "new", "shift", "weight"]].to_csv(
        scratch / f"current-{lg}.csv", index=False
    )
    end = v[v.t == 2025].set_index(ID)
    market = pd.read_pickle(DW / f"scoring/mark-{lg}.pkl").set_index("pid")
    a = v[v.t <= 2024].copy()
    # Picks settle through the actual draftee. Unmatched exits are zero.
    discount = 1.08 ** (a.t - 2025)
    cash = pd.read_csv(D.parent / f"ktc/replay_payout_{lg}.csv").pivot(
        index="pid", columns="season", values="cash"
    )
    for t, g in a.groupby("t"):
        paid = cash.loc[:, t + 1 : 2025].reindex(g.pid).fillna(0).values @ (
            1.08 ** -np.arange(2025 - t)
        )
        np.testing.assert_allclose(g.paidcash * 37, paid, atol=1e-6)
    a["earned"] = a.paidcash * 37
    a["blend"] = (
        a.earned + a.balance * 37 + 0.5 * discount * a.pid.map(end["shift"]).fillna(0)
    )
    a["market"] = a.earned + discount * a.pid.map(market.market).fillna(0)
    assert a[a.anchor].kind.eq("young").all()
    return a


def pairs(a, reference="old"):
    pieces = []
    for t, d in a.groupby("t"):
        q = d[d.anchor]
        gap = q.old.values[:, None] - d.old.values
        k, j = np.where(
            (abs(gap) <= np.maximum(37, 0.25 * q.old.values[:, None]))
            & (q.player_id.to_numpy()[:, None] != d.player_id.to_numpy())
        )
        x = q.iloc[k]
        y = d.iloc[j]
        act = (
            np.sign(x.new.values - y.new.values)
            - np.sign(x[reference].values - y[reference].values)
        ) / 2
        r = pd.DataFrame(
            dict(t=t, p=x.pid.values, q=y.pid.values, act=act, kind=y.kind.values)
        )
        for col in ("blend", "market", "earned"):
            r[col] = act * (x[col].values - y[col].values)
        pieces.append(r)
    r = pd.concat(pieces, ignore_index=True)
    r["flip"] = r.act.ne(0)
    return r


def boot(v):
    rng = np.random.default_rng(SEED)
    n = len(v)
    return rng.multinomial(n, np.ones(n) / n, 10000) @ np.asarray(v)


def bounds(z):
    return np.percentile(z, [2.5, 97.5]).tolist()


def dm(a):
    y = a.groupby("t")[["d", "w"]].sum()
    b = boot(y)
    r = b[:, 0] / b[:, 1].clip(1e-9)
    v = a.groupby("p")[["d", "w"]].sum()
    b = boot(v)
    return [
        a.d.sum() / a.w.sum(),
        *bounds(r),
        *bounds(b[:, 0] / b[:, 1].clip(1e-9)),
        2.8 * r.std(),
    ]


def decisions(r, key):
    # Never count a peer-rich anchor as an extra independent year.
    a = r.groupby(["t", "p"])[key].mean().reset_index()
    a["w"] = 1 / a.groupby("t").p.transform("size")
    a["d"] = a[key] * a.w
    byyear = a.groupby("t")["d"].sum()
    per = boot(byyear.values) / len(byyear)
    nz = r[r.flip]
    years = (
        r.assign(won=(r[key] > 0) + 0.5 * ((r[key] == 0) & r.flip))
        .groupby("t")[[key, "flip", "won"]]
        .sum()
    )
    b = boot(years)
    z = b[b[:, 1] > 0]
    flip = z[:, 0] / z[:, 1]
    # Leave each identity out across either side of every changing call.
    cols = pd.concat(
        [nz[["p", key]], nz.loc[nz.q != nz.p, ["q", key]].rename(columns={"q": "p"})]
    )
    influence = cols.groupby("p")[key].agg(["sum", "size"])
    drop = (nz[key].sum() - influence["sum"]) / (len(nz) - influence["size"])
    m = dm(a)
    np.testing.assert_allclose(m[0], byyear.mean())
    return [
        len(a),
        a.p.nunique(),
        len(r),
        len(nz),
        years.won.sum() / len(nz),
        nz[key].mean(),
        *bounds(flip),
        2.8 * flip.std(),
        *m[:5],
        2.8 * per.std(),
        drop.min(),
        drop.max(),
        drop.idxmin(),
        drop.idxmax(),
        byyear.min(),
        byyear.max(),
    ]


def metrics(a, key, y, b, c, cut, low=0, high=np.inf):
    # Intervals use only older out-of-fold predictions whose season finished
    # before the current cut. They measure marginal coverage, not player odds.
    a = a.dropna(subset=[y, b, c]).copy()
    out = []
    for label, name in [("old", b), ("new", c)]:
        res = a[name] - a[y]
        inside = []
        width = []
        for t, q in a[a.t >= cut].groupby("t"):
            ready = a.targetYear < t
            if ready.sum() < 30:
                continue
            radii = res[ready].abs().quantile(0.80)
            left = (q[name] - radii).clip(lower=low)
            right = (q[name] + radii).clip(upper=high)
            width.extend(right - left)
            inside.extend(q[y].between(left, right))
        g = a[a.t >= cut]
        err = g[name] - g[y]
        out.append(
            [
                key,
                label,
                len(g),
                np.sqrt((err**2).mean()),
                err.abs().mean(),
                err.mean(),
                np.polyfit(g[name], g[y], 1)[0],
                len(inside),
                np.mean(inside) if inside else np.nan,
                np.mean(width) if width else np.nan,
            ]
        )
    return out


def review(pred, features=FEATS, folder=D, scratch=EXTRA):
    scores = []
    dec = []
    perf = []
    errors = []
    test = pred[(pred.week == 14) & (pred.targetYear <= 2025)].copy()
    for h in (1, 2, 3, 23):
        q = (
            test[test.h == h]
            if h != 23
            else test[test.h.isin([2, 3])]
            .groupby(K)
            .filter(lambda g: len(g) == 2)
            .groupby(K)
            .mean(numeric_only=True)
            .reset_index()
            .assign(targetYear=lambda z: z.t + 3)
        )
        for k, l in zip(ROLE, [1, 1, 17]):
            scores += metrics(q, f"{k}{h}", k, k + "0", k + "1", 2016, 0, l)
            d = q[q.t >= 2016]
            errors.append([f"{k}{h}", *rmse_change(d, k, k + "0", k + "1")])
            if h == 23:
                continue
            for f in ["joint"] + list(features):
                name = k + ("1" if f == "joint" else "_" + f)
                for cut in ("all", "measured"):
                    g = (
                        d
                        if cut == "all"
                        else (
                            d[d[f].notna()]
                            if f in ("contact", "ngs")
                            else d[d.t >= 2020]
                        )
                    )
                    perf.append(
                        [h, k, f, cut, len(g), *rmse_change(g, k, k + "0", name)]
                    )
    base = pd.read_parquet(EXTRA / "base.parquet")
    for lg in PAR:
        a = price(lg, pred, scratch)
        r = pairs(a)
        for group, sub in [
            ("all", r),
            ("mature", r[r.t <= 2019]),
            ("recent", r[r.t > 2019]),
        ]:
            for col in ["blend", "market", "earned"]:
                dec.append([lg, group, col, *decisions(sub, col)])
        g = a[a.anchor].rename(columns={"player_id": "p"})
        for key in ["blend", "market"]:
            scores += metrics(
                g.assign(targetYear=2025), lg + key, key, "old", "new", 2016, -np.inf
            )
            errors.append([lg + key, *rmse_change(g, key, "old", "new")])
        annual_rows = test.merge(base[base.lg.eq(lg)], on=K).merge(
            a[a.anchor][K + ["n0", "factor"]], on=K
        )
        z = annual_rows[annual_rows.h == 1]
        np.testing.assert_allclose(z.live1 * z.rate * z.factor, z.n0 * 37, atol=0.001)
        for h, d in annual_rows.groupby("h"):
            d = d.assign(live=d["live" + str(h)])
            d["change"] = (d.live + d[lg + "Delta"]).clip(lower=0)
            if lg == "sf":
                d["scheduled"] = d["g" + str(h)]
                d["changed"] = (d.scheduled + d.games1 - d.games0).clip(0, 17)
                scores += metrics(
                    d, "nflGames" + str(h), "games", "scheduled", "changed", 2016, 0, 17
                )
                errors.append(
                    [
                        "nflGames" + str(h),
                        *rmse_change(d, "games", "scheduled", "changed"),
                    ]
                )
            scores += metrics(d, lg + str(h), lg, "live", "change", 2016)
            errors.append([lg + str(h), *rmse_change(d, lg, "live", "change")])
    for name, rows, cols in [
        ("accuracy", scores, "target model n rmse mae bias slope bands coverage width"),
        ("families", perf, "h target family sample n base new delta lo hi"),
        ("changes", errors, "target base new delta lo hi"),
        (
            "decisions",
            dec,
            "league origins settle anchors players pairs flips win perflip flo fhi fmde book lo hi plo phi mde dropmin dropmax lowid highid worstyear bestyear",
        ),
    ]:
        pd.DataFrame(rows, columns=cols.split()).to_csv(
            folder / (name + ".csv"), index=False, float_format="%.7f"
        )


def rmse_change(a, y, b, c):
    e = pd.DataFrame({"t": a.t, "old": (a[b] - a[y]) ** 2, "new": (a[c] - a[y]) ** 2})
    m = np.sqrt(e[["old", "new"]].mean()).values
    z = boot(e.assign(n=1).groupby("t").sum())
    delta = np.sqrt(z[:, 1] / z[:, 2]) - np.sqrt(z[:, 0] / z[:, 2])
    return [*m, m[1] - m[0], *bounds(delta)]


if __name__ == "__main__":
    review(pd.read_parquet(EXTRA / "pred.parquet"))
