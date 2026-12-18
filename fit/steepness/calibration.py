"""Paired whole-year, within-round and band estimates. Output is aggregate only."""

import sys
from functools import lru_cache
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from annual import TABLES, W

KEY = ["player_id", "t"]
GRID = [1.0, 0.95, 1.05, 0.9, 1.1, 0.8, 1.2, 0.65, 1.35, 0.5, 1.5, 0.35, 1.75, 2.0]


@lru_cache(None)
def weights(n):
    if n <= 5:
        ix = np.array(list(product(range(n), repeat=n)))
        return np.stack([(ix == i).sum(1) for i in range(n)], axis=1)
    return np.random.default_rng(77).multinomial(n, np.full(n, 1 / n), size=50000)


def player_draws(a):
    rng = np.random.default_rng(745)
    w = np.zeros((10000, len(a)), dtype="int8")
    for _, g in a.reset_index(drop=True).groupby(
        pd.cut(a.draft_round.to_numpy(), [0, 1, 3, 7]), observed=True
    ):
        w[:, g.index] = rng.multinomial(len(g), np.full(len(g), 1 / len(g)), len(w))
    assert (w.sum(1) == len(a)).all()
    return w.astype(float)


def ci(z):
    return np.quantile(z, [0.025, 0.975], axis=0, method="inverted_cdf")


def summarize(a, cols):
    x = a[cols].mul(W[a.h - 1], axis=0)
    return x.groupby([a.player_id, a.t]).sum().reset_index()


def merge(prices, lg, kind):
    q = []
    for name in TABLES:
        a = pd.read_parquet(prices / f"{kind}_{lg}_{name}.parquet")
        b = summarize(a, ["v", "f"]).rename(columns={"f": name})
        if "price5" in a:
            b = b.merge(
                a[a.h == 1][KEY + ["exp", "price5"]].rename(
                    columns={"price5": name + "5"}
                ),
                on=KEY,
                validate="1:1",
            )
        if "draft_round" in a:
            b = b.merge(a[a.h == 1][KEY + ["draft_round"]], on=KEY, validate="1:1")
        q.append(b)
    shared = [k for k in q[0].columns if k in q[1].columns]
    pd.testing.assert_frame_equal(q[0][shared], q[1][shared])
    return q[0].join(q[1].drop(columns=shared))


def slopes(a):
    # Partial out year-specific means. Bootstrap both models with the same years.
    cols = [*TABLES, "v"]
    z = a[cols] - a.groupby("t")[cols].transform("mean")
    d = pd.DataFrame({k + i: z[k] * z[i] for k in TABLES for i in [k, "v"]})
    stats = d.groupby(a.t).sum()

    def slope(mat):
        return mat[:, [1, 3]] / mat[:, [0, 2]]

    value = slope(stats.sum().to_numpy()[None, :])[0]
    draws = slope(weights(len(stats)) @ stats.to_numpy())
    r = {}

    def bounds(draw, label):
        for k, (lo, hi) in zip(
            [*TABLES, "change"], ci(np.c_[draw, draw[:, 1] - draw[:, 0]]).T
        ):
            r[k + label + "lo"], r[k + label + "hi"] = lo, hi

    bounds(draws, "")
    if "draft_round" in a:
        # Re-estimate the fixed effects inside each stratified resample.
        w = player_draws(a)
        m = w @ d.values
        for idx in a.groupby("t").indices.values():
            den = w[:, idx].sum(1)
            x = w[:, idx] @ z.iloc[idx].values
            for j in range(2):
                m[:, 2 * j : 2 * j + 2] -= x[:, j, None] * x[:, [j, 2]] / den[:, None]
        bounds(slope(m), "p")
    for k, v in zip(TABLES, value):
        r[k] = v
        r[k + "pooled"] = np.polyfit(a[k], a.v, 1)[0]
    return dict(n=len(a), **r)


def tiers(a, k, order=None):
    d = a.sort_values(["t", order or k, "player_id"]).copy()
    d["dec"] = 1 + (
        10 * d.groupby("t").cumcount() // d.groupby("t").t.transform("size")
    )
    for label, g in [
        *d.groupby("dec"),
        ("bottom", d[d.dec <= 3]),
        ("middle", d[d.dec.between(4, 7)]),
        ("top", d[d.dec >= 8]),
        ("all", d),
    ]:
        e = g[k] - g.v
        c = pd.DataFrame({"e": e, "t": g.t}).groupby("t").e.agg(["sum", "size"]).values
        m = weights(len(c)) @ c
        lo, hi = ci(m[:, 0] / m[:, 1])
        yield {
            "level": k,
            "bin": label,
            "n": len(g),
            "forecast": g[k].mean(),
            "real": g.v.mean(),
            "bias": e.mean(),
            "lo": lo,
            "hi": hi,
            "sd": g.v.std(),
            "negative": (g.v <= 0).mean(),
            "after_three": e.drop(g.v.nlargest(3).index).mean(),
        }


def bands(a):
    d = a[a.t <= 2020].copy() if "draft_round" not in a else a.copy()
    q = summarize(d, ["f", "v"])
    full = q.merge(
        d.groupby(KEY)
        .agg({"hit": "max", "top": "max", "any_hit": "first", "any_top": "first"})
        .rename(columns={"any_hit": "phit", "any_top": "ptop"}),
        on=KEY,
    )
    assert full.notna().all().all()
    a = a.copy()
    if "price5" not in a:
        a["price5"] = (a.f * W[a.h - 1]).groupby([a.player_id, a.t]).transform("sum")
    tests = [("season", a), ("next", a[a.h == 1]), ("any5", full), ("by_total", a)]
    if "exp" in a:
        tests.append(("young", a[a.exp <= 1]))
    for mode, x in tests:
        price = x.price5 if mode == "by_total" else x.f
        bins = pd.cut(
            price,
            [-1, 0.25, 1, 2, 5, np.inf],
            right=False,
            labels=["under .25", ".25–1", "1–2", "2–5", "5+"],
        )
        for label, g in [*x.groupby(bins, observed=True), ("under 1", x[price < 1])]:
            row = {
                "mode": mode,
                "band": label,
                "n": len(g),
                "forecast": g.f.mean(),
                "actual": g.v.mean(),
                "bias": (g.f - g.v).mean(),
            }
            sums = g.assign(err=g.f - g.v).groupby("t").err.agg(["sum", "size"]).values
            m = weights(len(sums)) @ sums
            row["biaslo"], row["biashi"] = ci(m[:, 0] / m[:, 1])
            if "proxy" in g:
                row["proxy"] = g.proxy.mean()
            for y in ["hit", "top"]:
                p = g["p" + y]
                sums = (
                    g.assign(delta=p - g[y])
                    .groupby("t")
                    .delta.agg(["sum", "size"])
                    .values
                )
                m = weights(len(sums)) @ sums
                row["p" + y], row[y] = p.mean(), g[y].mean()
                row[y + "lo"], row[y + "hi"] = ci(m[:, 0] / m[:, 1])
                row[y + "brier"] = ((p - g[y]) ** 2).mean()
            yield row


def effect(a, old, new):
    err = a[[old, new]].to_numpy() - a[["v"]].to_numpy()
    data = pd.DataFrame(err**2).assign(n=1).groupby(a.t.values).sum().values

    def delta(m):
        return np.sqrt(m[:, 1] / m[:, 2]) - np.sqrt(m[:, 0] / m[:, 2])

    lo, hi = ci(delta(weights(len(data)) @ data))
    out = {
        "n": len(a),
        "old": np.mean(err[:, 0] ** 2) ** 0.5,
        "new": np.mean(err[:, 1] ** 2) ** 0.5,
        "old_bias": err[:, 0].mean(),
        "new_bias": err[:, 1].mean(),
        "lo": lo,
        "hi": hi,
    }
    if "draft_round" in a:
        w = player_draws(a)
        out["plo"], out["phi"] = ci(
            np.diff(np.sqrt(w @ (err**2) / len(a)), axis=1).ravel()
        )
    return out


def powers(train, hold, discount):
    """Every exponent keeps the same discounted development budget."""
    xp = hold[:, None] ** np.array(GRID)
    y = train[:, None] ** np.array(GRID)
    factors = (discount @ train) / (discount @ y)
    factors[0] = 1.0
    return xp * factors


def adjust(a):
    rookie = "draft_round" in a
    rows = []
    early = 2017 if rookie else 2020
    for t, g in a.groupby("t"):
        if rookie:
            y = g[["pow" + str(i) for i in range(len(GRID))]].values
        else:
            past = a[a.season < t]
            if len(past) == 0:
                continue
            y = powers(past.f.values, g.f.values, W[past.h - 1])
        q = g[KEY + ["h", "v", "season"]].copy()
        q[GRID] = y
        if not rookie and t <= early:
            q = q[q.season <= early]
        rows.append(summarize(q, ["v", *GRID]))
    z = pd.concat(rows, ignore_index=True)
    dev = z[z.t <= early]
    test = z[z.t > early].copy()
    loss = ((dev[GRID].sub(dev.v, axis=0)) ** 2).mean()
    best = loss.idxmin()
    if rookie:
        test = test.merge(a[a.h == 1][KEY + ["draft_round"]], on=KEY)
    test["new"] = test[best]
    return dict(
        power=best,
        dev_n=len(dev),
        dev_old=np.sqrt(loss[1.0]),
        dev_new=np.sqrt(loss[best]),
        **effect(test, 1.0, "new"),
    )


def run(path):
    report = {k: [] for k in ("slopes", "tiers", "bands", "adjust")}
    for lg in ["sf", "1qb"]:
        for kind in ["vet", "rook"]:
            both = merge(path, lg, kind)
            splits = [("all", both)]
            if kind == "vet":
                splits.extend(
                    [
                        ("full", both[both.t <= 2020]),
                        ("recent", both[both.t > 2020]),
                        ("young", both[both.exp <= 1]),
                        ("older", both[both.exp >= 2]),
                    ]
                )
                for k in TABLES:
                    report["tiers"].extend(
                        dict(lg=lg, kind=kind, part="rank5", **r)
                        for r in tiers(both, k, k + "5")
                    )
            for part, g in splits:
                meta = {"lg": lg, "kind": kind, "part": part}
                report["slopes"].append({**meta, **slopes(g)})
                for k in TABLES:
                    report["tiers"].extend({**meta, **r} for r in tiers(g, k))
            for k in TABLES:
                a = pd.read_parquet(path / f"{kind}_{lg}_{k}.parquet")
                meta = {"lg": lg, "kind": kind, "level": k}
                report["bands"].extend({**meta, **r} for r in bands(a))
                report["adjust"].append({**meta, "part": "all", **adjust(a)})
                if kind == "vet":
                    for group, subset in [
                        ("young", a[a.exp <= 1]),
                        ("older", a[a.exp >= 2]),
                    ]:
                        report["adjust"].append(
                            {**meta, "part": group, **adjust(subset)}
                        )
    for name, rows in report.items():
        pd.DataFrame(rows).to_csv(path / (name + ".csv"), index=False)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
