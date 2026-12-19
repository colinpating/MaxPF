"""Run discover before confirm. Dollar effects are estimated within entry classes."""

import sys

import numpy as np
import pandas as pd
from scipy.stats import t

from panel import (
    LAST,
    LG,
    SEED,
    TIERS,
    B,
    bh,
    inputs,
    outcomes,
    payouts,
    production,
    save,
)


def build(d, yr, tiers=False):
    xcols = ["par", "pospar", "games", "age", "opp", "touch", "total"]
    if yr == 2:
        xcols += ["y1_par", "y1_games", "y1_opp"]
    # A positive-only sample has identical par and pospar columns.
    x = d[xcols].to_numpy(float)
    scale = np.maximum(x.std(axis=0), 1e-6)
    x = (x - x.mean(axis=0)) / scale
    if tiers:
        z = np.column_stack([d.tier == t for t in TIERS[:2]])
        pairs = {"R1-Late": [1, 0], "R2-3-Late": [0, 1], "R1-R2-3": [1, -1]}
    else:
        z = d[["high"]].to_numpy(float)
        pairs = {"High-Late": [1]}
    X = np.column_stack([z, x])
    C = np.pad(np.array(list(pairs.values()), float), [(0, 0), (0, x.shape[1])])
    return X, C, list(pairs)


def within(X, Y, groups):
    """Class fixed effects by within transformation. Return one moment block per class."""

    def block(j):
        u = X[j] - X[j].mean(axis=0)
        v = Y[j] - Y[j].mean(axis=0)
        return u.T @ np.column_stack((u, v))

    return np.array([block(groups == g) for g in np.unique(groups)])


def solve(m, C):
    k = m.shape[-2]
    A = m[..., :k]
    l = C @ np.linalg.pinv(A, hermitian=True, rcond=1.0e-10)
    valid = np.max(abs(l @ A - C), axis=-1) < 1.0e-6
    beta = l @ m[..., k:]
    return np.where(valid[..., None], beta, np.nan)


def interval(x):
    if not len(x):
        return np.nan, np.nan, 0
    n = int(np.isfinite(x).sum())
    if not n:
        return np.nan, np.nan, n
    return *np.nanpercentile(x, [2.5, 97.5]), n


def second(X, Y, d, n, rng, C):
    """Resample players within original class and capital tier, re-center each draw."""
    classes = []
    for _, a in d.groupby("entry"):
        ix = a.index.to_numpy()
        mat = np.column_stack((X[ix], Y[ix]))
        blocks = [np.flatnonzero((a.tier == j).to_numpy()) for j in a.tier.unique()]
        classes.append(
            (blocks, mat, (X[ix, :, None] * mat[:, None, :]).reshape(len(ix), -1))
        )
    out = []
    for lo in range(0, n, 500):
        h = min(500, n - lo)
        A = np.zeros((h, X.shape[1], X.shape[1] + Y.shape[1]))
        for blocks, mat, cross in classes:
            w = np.zeros((h, len(mat)))
            for ix in blocks:
                w[:, ix] = rng.multinomial(len(ix), np.ones(len(ix)) / len(ix), h)
            sums = w @ mat
            A += (w @ cross).reshape(A.shape) - sums[:, : X.shape[1], None] * sums[
                :, None, :
            ] / len(mat)
        out.append(solve(A, C))
    return np.concatenate(out)


def fits(d, yr, h, spec, rng, n=B):
    tiers = spec == "tiers"
    if spec == "strong":
        d = d[d.strong]
    if spec == "drafted":
        d = d[~d.undrafted]
    if spec == "disjoint":
        d = d[d.entry + yr - 1 + h < 2016 + yr]
    key = "tier" if tiers else "high"
    d = d[d.groupby("entry")[key].transform("nunique") > 1].reset_index(drop=True)
    labels = ["R1-Late", "R2-3-Late", "R1-R2-3"] if tiers else ["High-Late"]
    ns = {
        "n": len(d),
        "n_cls": d.entry.nunique(),
        "r1": d.tier.eq("R1").sum(),
        "r23": d.tier.eq("R2-3").sum(),
        "late": d.tier.eq("Late").sum(),
        "udfa": d.undrafted.sum(),
    }
    if not len(d):
        for label in labels:
            yield dict(spec=spec, contrast=label, **ns, p=1)
        return
    X, C, labels = build(d, yr, tiers)
    Y = d[[f"cash{h}", f"redraw{h}", "repeat"]].values
    blocks = within(X, Y, d.entry.values)
    m = blocks.sum(axis=0)
    estimate = solve(m, C)
    k = X.shape[1]
    rank = np.linalg.matrix_rank(m[:, :k], tol=1e-8)
    g = len(blocks)
    df = len(d) - g - rank
    score = blocks[:, :, k:] - blocks[:, :, :k] @ (
        np.linalg.pinv(m[:, :k], rcond=1e-10) @ m[:, k:]
    )
    eff = C @ np.linalg.pinv(m[:, :k], rcond=1e-10) @ score
    se = np.sqrt((eff**2).sum(axis=0) * g / max(1, g - 1) * (len(d) - 1) / max(1, df))
    draws = rng.integers(g, size=(n, g))
    counts = np.zeros((n, g))
    np.add.at(counts, (np.arange(n)[:, None], draws), 1)
    sims = solve((counts @ blocks.reshape(g, -1)).reshape(n, *m.shape), C)
    alt = second(X, Y, d, n, rng, C) if spec in ["main", "tiers", "strong"] else None
    loo = solve(m - blocks, C)
    for i, label in enumerate(labels):
        p = 1
        if g >= 2 and df > 0 and np.isfinite(estimate[i, 0]) and se[i, 0] > 1e-8:
            p = 2 * t.sf(abs(estimate[i, 0]) / se[i, 0], g - 1)
        row = dict(spec=spec, contrast=label, **ns, resid_df=df, p=p)
        for j, k2 in enumerate(["usd", "redraw", "repeat_pp"]):
            lo, hi, num = interval(sims[:, i, j])
            row.update({k2: estimate[i, j], k2 + "_lo": lo, k2 + "_hi": hi})
            if j == 0:
                row["valid_draws"] = num
                row["sparse"] = bool(g < 4 or num < 0.95 * n or df < 10)
                u = loo[:, i, j]
                if np.isfinite(u).any():
                    row.update(
                        omit_min=np.nanmin(u),
                        omit_max=np.nanmax(u),
                        omit_n=np.isfinite(u).sum(),
                    )
                if alt is not None:
                    row["within_lo"], row["within_hi"], row["within_n"] = interval(
                        alt[:, i, j]
                    )
        yield row


def nearest(d, rng):
    L = d[~d.high].copy()
    R = d[d.high].copy()
    cols = ["age", "games", "par", "opp"]
    r = {"anchors": len(L), "candidates": len(R), "matched": 0}
    if L.empty or R.empty:
        return r
    gaps = R[cols].values[None, :, :] - L[cols].values[:, None, :]
    z = gaps / np.array([2, 3, 1.5, 3])
    good = (np.abs(z) <= 1).all(axis=2) & (
        abs(R.entry.values[None, :] - L.entry.values[:, None]) <= 2
    )
    dist = np.where(good, (z * z).sum(axis=2), np.inf)
    pairs = good & np.isclose(dist, dist.min(axis=1)[:, None], rtol=0, atol=1e-12)
    keep = good.any(axis=1)
    if not keep.any():
        return r
    w = pairs[keep] / pairs[keep].sum(axis=1, keepdims=True)
    r.update(
        matched=keep.sum(),
        peers=pairs.any(axis=0).sum(),
        classes=L.entry[keep].nunique(),
    )
    # Cluster on the class of the anchor. Peers can repeat across classes.
    for col in [*cols, "cash", "repeat"]:
        dif = w @ R[col].values - L.loc[keep, col].values
        r[col] = dif.mean()
        if col in cols:
            r["mae_" + col] = (w * np.abs(gaps[keep, :, cols.index(col)])).sum() / len(
                dif
            )
        if col == "cash":
            u = (
                pd.DataFrame({"d": dif, "y": L.entry[keep].values})
                .groupby("y")
                .d.agg(["sum", "size"])
                .values
            )
            if len(u) > 1:
                sample = u[rng.integers(len(u), size=(B, len(u)))].sum(axis=1)
                r["lo"], r["hi"] = np.percentile(
                    sample[:, 0] / sample[:, 1], [2.5, 97.5]
                )
    return r


def run(mode):
    assert mode in ("discover", "confirm")
    rng = np.random.default_rng(SEED)
    raw, _ = production()
    rows, matched, means = [], [], []
    for lg in LG:
        d = inputs(lg, raw)
        d = outcomes(d, payouts(lg))
        d = d[d.entry.between(*((2008, 2015) if mode == "discover" else (2016, 2022)))]
        for (pos, yr), a in d[d.year.isin([1, 2])].groupby(["pos", "year"]):
            for h in (2, 4):
                eligible = a[a.season + h <= LAST].copy()
                eligible["cash"] = eligible[f"cash{h}"]
                main = eligible[eligible.games >= 8]
                header = {
                    "split": mode,
                    "lg": lg,
                    "pos": pos,
                    "year": yr,
                    "h": h,
                    "first": int(main.entry.min()),
                    "last": int(main.entry.max()),
                }
                for name in ["main", "tiers", "strong", "drafted", "games4"] + (
                    ["disjoint"] if mode == "discover" else []
                ):
                    use = eligible[eligible.games >= 4] if name == "games4" else main
                    rows.extend(
                        dict(**header, **r) for r in fits(use, yr, h, name, rng)
                    )
                for name, u in [("all", main), ("strong", main[main.strong])]:
                    matched.append(dict(**header, group=name, **nearest(u, rng)))
                    for tier, j in u.groupby("tier"):
                        means.append(
                            dict(
                                **header,
                                group=name,
                                tier=tier,
                                n=len(j),
                                n_classes=j.entry.nunique(),
                                udfa=j.undrafted.sum(),
                                **{
                                    col: j[col].mean()
                                    for col in [
                                        "age",
                                        "games",
                                        "par",
                                        "opp",
                                        "touch",
                                        "cash",
                                        "repeat",
                                    ]
                                },
                            )
                        )
        print(mode, lg, flush=True)
    result = pd.DataFrame(rows)
    i = result.spec == "main"
    assert i.sum() == 24
    if mode == "discover":
        result.loc[i, "q"] = bh(result.loc[i, "p"])
    for name, g in [("effects", result), ("overlap", matched), ("raw", means)]:
        save(g, name + "-" + mode)


if __name__ == "__main__":
    run(sys.argv[1])
