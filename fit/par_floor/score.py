"""Score measurements and forecasts separately. Dollars except for title percentage points."""

from common import check, gains, trades
from pricing import (
    LG,
    B,
    D,
    M,
    Path,
    W,
    adjust,
    annual,
    data,
    json,
    np,
    os,
    panel,
    pd,
    slopes,
)

cfg = json.loads((D / "rules.json").read_text())
direct = json.loads((D / "direct-rules.json").read_text())
logs = {}


def save(k, tab, **kw):
    logs.setdefault(k, []).append(tab.assign(**kw))


def dispersion(d, lg, stage, cols):
    pair = []
    for (j, pos), g in d.groupby(["start", "pos"]):
        g = g[g.played >= 8]
        avg = g.avg.to_numpy()
        h = g.played.to_numpy()
        sd = g.dev.to_numpy()
        a, b = np.where(
            (np.abs(avg[:, None] - avg) <= 1)
            & (np.abs(h[:, None] - h) <= 2)
            & (sd[:, None] - sd >= 2)
        )
        # Nearest without replacement. Players can repeat across years.
        cost = abs(avg[a] - avg[b]) + abs(h[a] - h[b]) * 0.5
        used = set()
        for k in cost.argsort(kind="stable"):
            x, y = a[k], b[k]
            if x in used or y in used:
                continue
            used.update([x, y])
            left, right = g.iloc[x], g.iloc[y]
            keys = ["avg", "dev", "played", "truth", *cols]
            r = {name: left[name] - right[name] for name in keys}
            for c in cols:
                r[c] -= r["truth"]
            pair.append(
                dict(
                    **r,
                    start=j,
                    pos=pos,
                    player_id=left.player_id,
                    peer=right.player_id,
                )
            )
    x = pd.DataFrame(pair)
    x.to_pickle(B / f"{lg}-{stage}-match.pkl")
    rows = []
    for pos, g in [("all", x), *x.groupby("pos")]:
        years = g.groupby("start")[["avg", "dev", "played", "truth", *cols]].mean()
        sample = (
            np.random.default_rng(7).choice(years.values, (5000, len(years))).mean(1)
        )
        for j, k in enumerate(years.columns):
            rows.append(
                dict(
                    pos=pos,
                    n=len(g),
                    metric=k,
                    diff=years[k].mean(),
                    lo=np.quantile(sample[:, j], 0.025),
                    hi=np.quantile(sample[:, j], 0.975),
                )
            )
    save("volatility", pd.DataFrame(rows), lg=lg, stage=stage)


def retrospective(d, lg):
    tr = d[d.season <= 2020]
    te = d[d.season > 2020].copy()
    fresh = pd.read_csv(
        Path(os.environ["DRAW"])
        / ("correct" if lg == "sf" else "clean")
        / f"{lg}_54000.csv"
    )
    te = te.merge(
        fresh[["pid", "season", "cash", "first"]].rename(
            columns={"cash": "redraw", "first": "title2"}
        ),
        validate="1:1",
    )
    assert len(te) == len(d[d.season > 2020])
    te["title2"] *= 100
    te["player_id"] = te.pid
    te["startbar"] = te.start
    for name in ["cash", "title"]:
        rates = cfg[lg][name]
        x = te.assign(start=te.season)
        cols = ["live"] + ["v_" + k for k in M]
        x["live"] = slopes(tr, te, "seasonal", name, 1e15)
        for k in M:
            x["v_" + k] = slopes(tr, te, k, name, rates[k])
            x["simple_" + k] = slopes(tr, te, k, name, 1e15)
        for label in [name, "redraw" if name == "cash" else "title2"]:
            x["truth"] = x[label]
            for group, z, by in [
                ("season", x, "start"),
                ("class", x[x.entry >= 2021], "entry"),
            ]:
                save(
                    "measurement",
                    check(z, cols + ["simple_" + k for k in M], by),
                    group=group,
                    lg=lg,
                    label=label,
                )
            if name == "cash":
                dispersion(
                    x.assign(played=x.g, avg=x.ppg, dev=x.sd),
                    lg,
                    label,
                    [
                        "live",
                        "v_weekly",
                        "v_signed",
                        "v_start",
                        "v_marginal",
                        "v_joint",
                    ],
                )
                if label == "cash":
                    x.to_pickle(B / f"{lg}-history.pkl")


def quoted(lg, d):
    v = panel(lg, 2024, True)
    a = annual(v, lg, d)
    v = v[v.t >= 2021].copy()
    cols = ["old"]
    for isdirect in [False, True]:
        opts = (direct if isdirect else cfg)["options"]
        variant = ["par_" + o[0] if not isdirect else "fit_" + o[0] for o in opts]
        cols += variant
        for t, g in v.groupby("t"):
            # No later classes used even to update coefficients at a later base.
            end = t if t == 2026 else 2021
            test, delta = adjust(
                a[a.t.le(2020) | a.t.eq(t)],
                d[d.season < end],
                t,
                cfg[lg]["cash"],
                opts,
                isdirect,
            )
            summed = (
                pd.DataFrame(delta * W[test.h.values - 1, None], index=test.row)
                .groupby(level=0)
                .sum()
            )
            v.loc[g.index, variant] = (
                g.old.to_numpy()[:, None]
                + summed.reindex(g.index, fill_value=0).to_numpy()
            )
    assert v[cols].min().min() > -1e-5
    v.to_pickle(B / f"{lg}-pred.pkl")
    return v, cols


def prospective(v, cols, lg):
    d = v[v.t <= 2024].reset_index(drop=True)
    d.loc[d.kind == "pick", "pos"] = "PICK"
    for label, y in [
        ("lifetime", d.truth),
        ("earned", d.paidcash * 37),
        ("redraw", (d.paidother + d.balance) * 37),
    ]:
        x = d.assign(truth=y)
        z = trades(x, cols)
        z["entry"] = x.entry
        x = x[x.kind != "pick"]
        if label == "lifetime":
            dispersion(x, lg, "lifetime", ["old", "par_start", "fit_joint"])
            z.to_pickle(B / f"{lg}-decisions.pkl")
        for group, g, by in [
            ("all", x, "start"),
            ("class", x[x.entry >= 2021], "entry"),
            *[(p, s, "start") for p, s in x.groupby("pos")],
        ]:
            keys = (
                cols if group in ("all", "class") else ["old", "par_start", "fit_joint"]
            )
            save("forecast", check(g, keys, by), group=group, lg=lg, label=label)
            save(
                "decisions",
                gains(z.loc[g.index], keys[1:], by),
                group=group,
                lg=lg,
                label=label,
            )
            if group == "all" and label == "lifetime":
                save(
                    "by-base",
                    z[z.pairs > 0]
                    .loc[lambda q: q.pos != "PICK"]
                    .groupby("start")[keys[1:]]
                    .mean()
                    .reset_index(),
                    lg=lg,
                )


if __name__ == "__main__":
    for lg in LG:
        d = data(lg, 2025)
        retrospective(d, lg)
        v, cols = quoted(lg, d)
        prospective(v, cols, lg)
        print(lg, len(v), flush=True)
    for k, x in logs.items():
        pd.concat(x).to_csv(D / (k + ".csv"), index=False, float_format="%.6f")
