"""Blocked paired inference for the three signed rules locked in DESIGN.md."""

import numpy as np
import pandas as pd
from scipy.stats import ttest_1samp

SEED = 191219
B = 20_000


def holm(pvalues):
    x = np.asarray(pvalues, dtype=float)
    order = x.argsort()
    result = np.empty_like(x)
    result[order] = np.minimum(
        1, np.maximum.accumulate(x[order] * np.arange(len(x), 0, -1))
    )
    return result


def ordered(d):
    return d.sort_values(["year", "root", "a", "b"], kind="stable").reset_index(
        drop=True
    )


def groups(d):
    # d sorted. One artificial root per season for board pairs.
    starts = np.flatnonzero(d.year.ne(d.year.shift()) | d.root.ne(d.root.shift()))
    years = d.year.to_numpy()[starts]
    first = np.r_[0, np.flatnonzero(np.diff(years)) + 1]
    return starts, first


def seasonal(d, value="net"):
    x = d.groupby(["year", "root"])[value].mean()
    return x.groupby(level="year").mean()


def cluster_means(d, mode, B=B):
    """Equal season weight after within-block normalization, cluster IDs across years."""
    rng = np.random.default_rng(SEED)
    starts, first = groups(d)
    orig = d.net.to_numpy()
    if mode == "players":
        ab, unique = pd.factorize(pd.concat([d.a, d.b]))
        ia, ib = np.split(ab, 2)
    elif mode == "roots":
        codes, unique = pd.factorize(d.root.iloc[starts])
    n = len(unique)
    out = []
    for k in range(0, B, 250):
        draws = rng.multinomial(n, np.full(n, 1 / n), size=min(250, B - k))
        if mode == "players":
            w = draws[:, ia] * draws[:, ib]
            mass = np.add.reduceat(w, starts, axis=1)
            x = np.add.reduceat(w * orig, starts, axis=1) / np.maximum(1, mass)
            weights = (mass > 0).astype(float)
        else:
            x = np.add.reduceat(orig, starts) / np.diff(np.r_[starts, len(orig)])
            weights = draws[:, codes]
        den = np.add.reduceat(weights, first, axis=1)
        v = np.add.reduceat(x * weights, first, axis=1)
        out.append((v / np.where(den, den, np.nan)).mean(axis=1))
    return np.concatenate(out)


def limits(x):
    if not np.isfinite(x).any():
        return [np.nan, np.nan]
    return np.nanquantile(x, [0.025, 0.975])


def whole(s):
    a = np.asarray(s, dtype=float)
    if len(a) < 2:
        return np.nan, np.nan
    return limits(np.random.default_rng(SEED).choice(a, (B, len(a))).mean(axis=1))


def player_influence(d):
    # Delete each player on either side, keeping all season weights unchanged.
    if d.groupby("year").root.nunique().max() == 1:
        s = d.groupby("year").net.agg(["sum", "size", "mean"])
        q = pd.concat(
            [d[["year", key, "net"]].rename(columns={key: "id"}) for key in ["a", "b"]]
        )
        v = q.groupby(["year", "id"]).net.agg(pts="sum", n="size").join(s, on="year")
        if (v["size"] == v.n).any():
            return np.nan, np.nan
        delta = (
            ((v["sum"] - v.pts) / (v["size"] - v.n) - v["mean"]).groupby(level=1).sum()
        )
        a = s["mean"].mean() + delta / len(s)
        return a.min(), a.max()
    a = []
    for key in set(d.a) | set(d.b):
        z = d[(d.a != key) & (d.b != key)]
        if z.year.nunique() == d.year.nunique():
            a.append(seasonal(z).mean())
    return (min(a), max(a)) if a else (np.nan, np.nan)


def stats(d, execution=False):
    d = ordered(d.dropna(subset="net"))
    if not len(d):
        return {"n": 0, "years": 0, "p": 1.0, "ids": 0}
    blocks = seasonal(d)
    mu = blocks.mean()
    n = len(blocks)
    lo, hi = whole(blocks)
    p = 1.0
    if n >= 2 and blocks.std() > 0:
        p = ttest_1samp(blocks, 0).pvalue
    ids = len(set(d.a) | set(d.b))
    omit = (blocks.sum() - blocks) / (n - 1) if n >= 2 else pd.Series(dtype=float)
    u, v = player_influence(d)
    z = {
        "n": len(d),
        "years": n,
        "ids": ids,
        "ids_a": d.a.nunique(),
        "ids_b": d.b.nunique(),
        "estimate": mu,
        "lo": lo,
        "hi": hi,
        "omit_lo": omit.min(),
        "omit_hi": omit.max(),
        "delete_lo": u,
        "delete_hi": v,
        "p": p,
        "positive": int((blocks > 0).sum()),
        "median": d.net.median(),
        "win": seasonal(
            d.assign(win=np.where(d.net > 0, 1.0, np.where(d.net < 0, 0.0, 0.5))), "win"
        ).mean(),
    }
    if execution:
        z["leagues"] = d.root.nunique()
    for mode in ["players", "roots"] if execution else ["players"]:
        draws = cluster_means(d, mode)
        z[mode + "_miss"] = np.isnan(draws).mean()
        if n >= 2 and len(d) > 2:
            z[mode + "_lo"], z[mode + "_hi"] = limits(draws)
    return z


def grade(x):
    if x.h == "H3" or x.years < 4 or x.ids < 20 or x.players_miss > 0.01:
        return "Provisional"
    if x.claim == "execution" and x.roots_miss > 0.01:
        return "Provisional"
    if x.claim != "winning" and (
        max(x.miss_a, x.miss_b) > 0.05
        or abs(x.miss_a - x.miss_b) > 0.02
        or x.adverse <= 0 < x.estimate
    ):
        return "Provisional"
    ok = (
        x.estimate > 0
        and x.holm <= 0.05
        and x.lo > 0
        and x.players_lo > 0
        and x.omit_lo > 0
        and not (x.tight_hi < 0)
        and x.pay_hi >= 0
    )
    if x.claim == "execution":
        ok = ok and x.roots_lo > 0
    if x.claim == "winning":
        ok = ok and x.redraw > 0
    # The data available on registration day cannot confer High.
    return "Medium" if ok else "Low"
