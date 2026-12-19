"""Paired trade and forecast checks on whole held-out drafts."""

import json

import numpy as np
import pandas as pd

from study import HOME, SEED, B, W, arr, book, predictions

CHOICE = json.loads((HOME / "frozen.json").read_text())
OPTIONS = CHOICE["choices"]
WIN = CHOICE["winner"]


def bands():
    result = {}
    for lg, d, _, pred in predictions("early", "p", OPTIONS):
        obs = arr(d, "cash")
        allpred = np.concatenate([arr(d, "base")[None], pred])
        for n in (1, 2, 5):
            w = np.isfinite(obs[:, :n]) * W[:n]
            y = (np.nan_to_num(obs[:, :n]) * w).sum(1)
            quote = (allpred[:, :, :n] * w).sum(2)
            result[lg, n] = np.quantile(
                abs(quote - y) / np.sqrt(1 + quote), 0.8, axis=1
            )
    return result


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
        rules = [spec[0] for spec in OPTIONS]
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


def run():
    widths = bands()
    records = []
    for prior in ["p", "a"]:
        for lg, d, peers, pred in predictions("later", prior, OPTIONS):
            for case, n in [
                ("primary", 5),
                ("two", 2),
                ("one", 1),
                ("forward", 1),
                ("forward_two", 2),
                ("redraw", 5),
            ]:
                active = (
                    d.entry.between(2023, 2025)
                    if case.startswith("forward")
                    else d.entry.between(2016, 2022)
                )
                use = active & d.t.le(2025 - n)
                if prior == "a" and case not in ["primary", "two", "forward"]:
                    continue
                m = d[use].reset_index(drop=True)
                p = peers[peers.t.isin(m.t)]
                vals = book(
                    m, p, n, pred[:, use], truth="other" if case == "redraw" else "cash"
                )
                groups = {case: np.ones(len(m), bool)}
                if prior == "p" and case in ["primary", "two", "forward"]:
                    groups.update({f"{case}_tier{k}": m.tier == k for k in (1, 2, 4)})
                    groups.update(
                        {
                            f"{case}_y{k}": m.year == k
                            for k in (1, 2)
                            if m.year.eq(k).any()
                        }
                    )
                    groups.update(
                        {
                            f"year_{case}_{k}": m.entry == k
                            for k in sorted(m.entry.unique())
                        }
                    )
                    groups[case + "_eight"] = m.g >= 8
                for name, mask in groups.items():
                    records.extend(
                        summary(
                            m[mask].reset_index(drop=True),
                            lg,
                            name,
                            prior,
                            n,
                            *[v[mask] for v in vals],
                            widths[lg, n],
                        )
                    )
                print(prior, lg, case, len(m), flush=True)
    results = pd.DataFrame(records)
    results.to_csv(HOME / "checks.csv", index=False, float_format="%.8g")


if __name__ == "__main__":
    run()
