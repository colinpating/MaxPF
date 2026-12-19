"""Paired broad-book and two bootstrap estimators adapted from RB retention b371fac."""

import os
from pathlib import Path

import numpy as np
import pandas as pd

E = Path(os.environ.get("E", "/tmp/rbret"))
W = 1.08 ** -np.arange(5)
KEY = ["t", "player_id"]
SEED = 191219
B = 10000


def arr(d, s):
    return d[[s + str(j) for j in range(5)]].to_numpy(float)


def load(stage, prior="p"):
    d = pd.read_parquet(E / f"{stage}.parquet")
    assert not d.duplicated(["lg", "t", "player_id"]).any()
    assert (d.t <= (2014 if stage == "early" else 2024)).all()
    nfl = arr(d, "n")
    a = arr(d, prior)
    wt = d.weight.values[:, None]
    price = nfl + wt * (a - nfl)
    assert np.isfinite(price).all() and (price >= 0).all()
    assert (d.weight[d.peer] == 0).all()
    for j in range(5):
        d[f"base{j}"] = price[:, j]
        d[f"diff{j}"] = a[:, j] - nfl[:, j]
    return [d[d.peer.eq(peer)].reset_index(drop=True) for peer in [False, True]]


def prices(d, n):
    if np.ndim(n) == 0:
        n = np.full(len(d), n)
    return W * (np.arange(5) < np.asarray(n)[:, None])


def book4(d, peers, pred, n, truth="cash", validate=False):
    """d contains every affected young peer. Return all directed decisions by peer type."""
    weights = prices(d, n)
    base = arr(d, "base")
    b = (base * weights).sum(1)
    y = (np.nan_to_num(arr(d, truth)) * weights).sum(1) * 37
    assert np.isfinite(arr(d, truth)[weights > 0]).all()
    z = (pred * weights).sum(2).T
    idx = pd.MultiIndex.from_frame(d[KEY])
    assert idx.is_unique
    results = {}
    for kind, g in peers.groupby("kind"):
        p = g.reset_index(drop=True)
        post = pd.MultiIndex.from_frame(p[KEY])
        mapping = idx.get_indexer(post)
        coin = arr(p, "base")
        paid = arr(p, truth)
        amt = np.zeros(len(d), int)
        gain = np.zeros_like(z)
        flips = np.zeros_like(z, dtype=int)
        for t, rows in d.groupby("t"):
            jj = np.flatnonzero(p.t.values == t)
            for i in rows.index:
                w = weights[i]
                m = w > 0
                pb = coin[jj] @ w
                use = (abs(b[i] - pb) <= max(1, 0.25 * b[i])) & (mapping[jj] != i)
                j = jj[use]
                if not len(j):
                    continue
                op = pb[use]
                assert np.isfinite(paid[j][:, m]).all()
                dollars = 37 * (paid[j][:, m] @ w[m])
                new = np.tile(op, (len(pred), 1))
                changed = mapping[j] >= 0
                if changed.any():
                    new[:, changed] = pred[:, mapping[j][changed], :] @ w
                old = np.sign(b[i] - op)
                call = np.sign(z[i, :, None] - new)
                amt[i] = len(j)
                gain[i] = ((call - old) * (y[i] - dollars) / 2).sum(1)
                flips[i] = (call != old).sum(1)
                if validate:

                    def selected(s, i=i, dollars=dollars):
                        return np.where(
                            s > 0, y[i], np.where(s < 0, dollars, (y[i] + dollars) / 2)
                        )

                    np.testing.assert_allclose(
                        gain[i], (selected(call) - selected(old)).sum(1), atol=1e-7
                    )
        results[kind] = gain, amt, flips
    return results, (37 * b, 37 * z, y)


def combine(book, kinds=None):
    groups, rest = book
    items = [v for k, v in groups.items() if kinds is None or k in kinds]
    gain, n, flips = [sum(col) for col in zip(*items)]
    return (
        np.divide(
            gain, n[:, None], out=np.full_like(gain, np.nan), where=n[:, None] > 0
        ),
        n,
        flips,
        *rest,
    )


def widths(d, pred):
    allpred = np.concatenate([arr(d, "base")[None], pred])
    out = {}
    for label, n in [("one", 1), ("primary", 3 - d.year), ("five", 5)]:
        a = arr(d, "cash")
        w = prices(d, n) * np.isfinite(a)
        y = (np.nan_to_num(a) * w).sum(1)
        price = (allpred * w).sum(2)
        out[label] = np.quantile(abs(price - y) / np.sqrt(1 + price), 0.8, axis=1)
    return out


def weights(d):
    # First row is the point estimate. Subsequent rows are paired bootstrap draws.
    c, cix = np.unique(d.entry, return_inverse=True)
    u, ix, pi = np.unique(d.player_id, return_index=True, return_inverse=True)
    player = d.iloc[ix].reset_index(drop=True)
    assert (player.entry.values[pi] == d.entry.values).all()
    ns = len(c)
    rng = np.random.default_rng(SEED)
    wc = np.vstack([np.ones(ns), rng.multinomial(ns, np.ones(ns) / ns, B)])
    wp = np.ones((B + 1, len(u)))
    for _, g in player.groupby(["entry", "tier"]):
        wp[1:, g.index] = rng.multinomial(len(g), np.ones(len(g)) / len(g), B)
    denom = np.bincount(pi)[pi] * np.bincount(cix[ix])[cix] * ns
    return wc[:, cix] / denom, wp[:, pi] / denom


def wrank(scores, w):
    # Weighted midranks for an exact player bootstrap including tied observations.
    _, ix = np.unique(scores, return_inverse=True)
    bins = np.eye(ix.max() + 1)[ix]
    freq = w @ bins
    return (np.cumsum(freq, axis=1) - 0.5 * freq)[:, ix]


def rank(d, preds, y, weights_pair):
    wc, wp = weights_pair
    # Price/error weights split a player's mass over checkpoints. Each
    # checkpoint has its own ranking, so undo only that split before normalizing.
    checkpoints = d.groupby("player_id").entry.transform("size").to_numpy()
    vals = []
    for _, g in d.groupby(["entry", "year"]):
        ix = g.index
        if len(ix) < 3:
            continue
        w = wp[:, ix] * checkpoints[ix]
        w /= np.maximum(w.sum(1, keepdims=True), 1e-30)

        def normalized(s, ix=ix, w=w):
            ranks = wrank(s[ix], w) - 0.5
            sd = np.sqrt((w * ranks**2).sum(1))
            return ranks / np.where(sd[:, None] > 1e-9, sd[:, None], np.nan)

        obs = normalized(y)
        rho = np.array([(obs * w * normalized(p)).sum(1) for p in preds.T]).T
        vals.append((g.entry.iat[0], rho))
    rows = []
    for entry in sorted(d.entry.unique()):
        corr = [r for e, r in vals if e == entry]
        if not corr:
            continue
        rows.append((wc[:, d.entry.eq(entry)].sum(1), np.nanmean(corr, 0)))
    if not rows:
        return []
    mass = np.array([m for m, _ in rows])
    a = np.array([r for _, r in rows])
    return [(mass.T @ a[:, 0]) / mass.sum(0)[:, None], np.nanmean(a, axis=0)]


def summary(d, lg, test, prior, n, gain, count, flips, b, z, y, width, *, rules=None):
    if rules is None:
        rules = ["protected"]
    header = {
        "lg": lg,
        "sample": test,
        "prior": prior,
        "h": n,
        "classes": d.entry.nunique(),
        "players": d.player_id.nunique(),
        "checkpoints": len(d),
        "pairs": count.sum(),
    }

    def row(metric, pair, j):
        u, v = pair
        diff = u[:, j + 1] - u[:, 0]
        sec = v[:, j + 1] - v[:, 0]
        lo, hi = (
            np.nanpercentile(diff[1:], [2.5, 97.5])
            if header["classes"] > 1
            else [np.nan] * 2
        )
        l2, h2 = np.nanpercentile(sec[1:], [2.5, 97.5])
        return {
            **header,
            "rule": rules[j],
            "metric": metric,
            "old": u[0, 0],
            "new": u[0, j + 1],
            "change": diff[0],
            "class_lo": lo,
            "class_hi": hi,
            "player_lo": l2,
            "player_hi": h2,
        }

    valid = count > 0
    if valid.any():
        m = d.loc[valid].reset_index(drop=True)
        agg = [w @ gain[valid] for w in weights(m)]
        for j in range(len(rules)):
            res = row(
                "decision", [np.column_stack([np.zeros(len(a)), a]) for a in agg], j
            )
            means = (
                pd.Series(gain[valid, j])
                .groupby([m.entry, m.player_id])
                .mean()
                .groupby(level=0)
                .mean()
            )
            omit = (
                (means.sum() - means) / (len(means) - 1)
                if len(means) > 1
                else pd.Series(dtype=float)
            )
            yield {
                **res,
                "omit_min": omit.min(),
                "omit_max": omit.max(),
                "flips": int(flips[:, j].sum()),
                "players": m.player_id.nunique(),
                "classes": len(means),
                "checkpoints": len(m),
            }
    if test.startswith("year_") or test == "redraw":
        return
    wts = weights(d)
    prices = np.column_stack([b, z])
    err = prices - y[:, None]
    radius = width * 37 * np.sqrt(1 + prices / 37)
    metrics = {}
    for w in wts:
        bias = w @ err
        mean = w @ prices
        var = w @ (prices**2) - mean**2
        slope = (w @ (prices * y[:, None]) - mean * (w @ y)[:, None]) / np.where(
            var > 1.0e-6, var, np.nan
        )
        cover = w @ (np.abs(err) <= radius)
        for key, val in [
            ("rmse", np.sqrt(w @ err**2)),
            ("bias", bias),
            ("abs_bias", abs(bias)),
            ("slope", slope),
            ("slope_error", abs(slope - 1)),
            ("coverage", cover),
            ("coverage_error", abs(cover - 0.8)),
            ("width", w @ (2 * radius)),
        ]:
            metrics.setdefault(key, []).append(val)
    if test in ["primary", "two", "one", "forward", "forward_two", "five", "recent"]:
        metrics["spearman"] = rank(d, prices, y, wts)
    for key, pair in metrics.items():
        if len(pair):
            for j in range(len(rules)):
                yield row(key, pair, j)
