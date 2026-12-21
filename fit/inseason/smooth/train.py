"""One age-constrained NFL surface per position, or a matched single-cut ablation."""

import json
from functools import lru_cache

import numpy as np
import pandas as pd

from fit.inseason.calendar_fit import K
from fit.inseason.smooth.panel import CUTS, S, om


@lru_cache
def truth():
    return pd.read_parquet(S / "truth.parquet").set_index(["player_id", "season"])


def lookup(z, years):
    return (
        truth()
        .reindex(pd.MultiIndex.from_arrays([z.player_id, years]))
        .fillna(0)
        .reset_index(drop=True)
    )


def annual(z):
    d = z.loc[z.index.repeat(5)].reset_index(drop=True)
    d["h"] = np.tile(np.arange(1, 6), len(z))
    d["finish"] = d.t + d.h
    return d


def levels(z, clock=None):
    """Decay as a function of actual exposure. Retain the incumbent stat definitions."""
    p = json.loads((K.parents[1] / "maxpf/next_params.json").read_text())
    cuts = sorted(p["cuts"].items(), key=lambda pair: pair[1])
    d = z.reset_index(drop=True).copy()
    if clock is not None:
        d["slates"] = np.where(clock >= 17, 18, clock)
    w = np.zeros(len(d))
    for pos, ix in d.groupby("pos").indices.items():
        w[ix] = np.interp(
            d.slates.values[ix],
            [v for _, v in cuts],
            [p["by_cut"][k]["level"][pos]["plain"]["d"] for k, _ in cuts],
        )
    prev, older = [lookup(d, d.t - j) for j in (1, 2)]
    # Recover current catches, independent of the old clock.
    old = np.zeros(len(d))
    for pos, ix in d.groupby("pos").indices.items():
        old[ix] = np.interp(
            np.where(d.w.values[ix] >= 17, 18, d.w.values[ix]),
            [v for _, v in cuts],
            [p["by_cut"][k]["level"][pos]["plain"]["d"] for k, _ in cuts],
        )
    rec = d.rec * d.n - old * prev.rec - old**2 * older.rec
    d["n"] = d.g + w * prev.g + w * w * older.g
    for k in ["rec", "100", "50"]:
        now = rec if k == "rec" else d["now" + k] * d.g
        d[k] = (now + w * prev[k] + w * w * older[k]) / d.n.clip(lower=0.01)
    d["avail"] = (d.g + d.prev) / (
        d.slates.clip(upper=16) + 16 * ((d.exp > 0) | (d.prev > 0))
    ).clip(lower=1)
    if clock is not None:
        d["w"] = clock
    return d


def design(d, pos, rule, model):
    x = om.design(d, rule, pos)
    if model == "cut":
        return x
    # Continuous evidence instead of a binary no-line jump.
    g, miss = d.g.to_numpy(), (d.slates - d.g).clip(lower=0).to_numpy()
    x[:, 6] = np.log1p(miss) / 3
    x[:, 17] = x[:, 6] * x[:, 14]
    time = d.slates.to_numpy() / 16
    more = [time, time * x[:, 1], np.sqrt(g / 16), np.log1p(g) / 3]
    if model in ("rich", "roster"):
        prior = np.minimum(d.prev.to_numpy() / 12, 1)
        age = d.exp.to_numpy()
        new = np.exp(-age / 2)
        quality = (
            np.clip((d["now" + rule].to_numpy() - om.TYPICAL[pos]) / 6, -2, 2)
            * g
            / (4 + g)
        )
        more.extend(
            [
                quality,
                quality * new,
                prior * x[:, 6],
                x[:, 1] * x[:, 6],
                new * x[:, 6],
                x[:, 10] * x[:, 6],
                x[:, 10] * np.sqrt(g / 16),
                x[:, 1] * new,
                np.log1p(miss),
                np.exp(-g / 2),
                np.sqrt((g + miss) / 16),
            ]
        )
    if model == "roster":
        off = np.log1p(d.off.values)
        more.extend([off, off * x[:, 1], off * new, off * prior, quality * x[:, 1]])
    return np.column_stack([x[:, : -len(om.KNOTS)], *more, x[:, -len(om.KNOTS) :]])


def mass(games, soft):
    if soft == 0:
        return (games >= 4).astype(float)
    return 1 - (1 - 0.5 / soft) * np.exp(-games / soft)


def weights(d, soft):
    # Normalize across horizons and cut dates. Do not divide away the
    # shrinkage for a lone short history.
    counts = d.groupby(["player_id", "finish", "w"]).h.transform("size")
    games = d["old_count"] if "old_count" in d else d.g + d.prev
    return mass(games, soft).to_numpy() / counts.values


def train(data, model, softs, tag):
    for pos in om.POS:
        z = data[(data.pos == pos) & (data.t < 2025)].copy()
        d = annual(z)
        d = d[d.finish < 2026].reset_index(drop=True)
        labels = lookup(d, d.finish)
        g = labels.g.to_numpy()
        store = {}
        weights_by_mass = {
            s: weights(d[d.g + d.prev >= 4] if not s else d, s) for s in softs
        }
        for lg in om.RULE:
            r = om.RULE[lg][0]
            m = labels[r].to_numpy() / np.maximum(g, 1) - om.LV[r][pos]
            x = design(d, pos, r, model)
            for soft in softs:
                ix = np.flatnonzero(
                    (d.g + d.prev >= 4) if soft == 0 else np.ones(len(d), bool)
                )
                u = weights_by_mass[soft] / data.w.nunique()
                for t in range(2015, 2027):
                    a = d.finish.values[ix] < t
                    key = f"{lg}-{t}-{soft}"
                    j = ix[a]
                    cap = max(24.0, m[j].max() + 1)
                    v = g[j]
                    f = m[j]
                    jobs = [(v > 0, 1, 4), ((v - 1) / 16, v > 0, 3)]
                    tasks = jobs + [
                        (f > 0, v / 12, 3),
                        (np.maximum(f, 0) / cap, (v / 12) * (f > 0), 1),
                    ]
                    X = x[j]
                    fit = [
                        om.fit(X, y.astype(float), u[a] * w, pen) for y, w, pen in tasks
                    ]
                    store[key] = np.stack(fit)
                    store[key + "cap"] = cap
        np.savez(S / f"{tag}-{pos}.npz", **store)
        print(tag, pos, flush=True)


def read(w):
    q = pd.read_parquet(S / f"panel{w}.parquet")

    return q


if __name__ == "__main__":
    data = levels(pd.concat([read(w) for w in CUTS], ignore_index=True))
    train(data, "plain", [0, 2], "plain")
    train(data, "rich", [0, 2, 5], "rich")
    for w in range(19):
        train(read(w), "cut", [2, 5], f"cut{w}")
