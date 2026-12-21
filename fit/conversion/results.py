"""Identical decisions, matched relative bias and paired forecast checks."""

import os
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
NAMES = ["live", "shared", "separate", "flat", "half"]
OUT = Path(os.environ.get("OUT", "."))
SEED = 191219
N = 10000
logs = {}


def bootstrap(g, values, cluster=False):
    """Equal outer class weights. Never let a player with many matches dominate."""
    g = g.reset_index(drop=True)
    years, keys = pd.factorize(g.start)
    count = np.bincount(years)
    m = np.zeros((len(keys), values.shape[1]))
    np.add.at(m, years, values / count[years, None])
    rng = np.random.default_rng(SEED)
    classes = rng.choice(m, (N, len(m))).mean(axis=1)
    if cluster:
        pid, players = pd.factorize(g.player_id)
        z = np.zeros((len(players), values.shape[1] + 1))
        np.add.at(
            z, pid, np.column_stack([values, np.ones(len(g))]) / count[years, None]
        )
        weights = np.full(len(z), 1 / len(z))
        d = np.concatenate(
            [rng.multinomial(len(z), weights, 200) @ z for _ in range(N // 200)]
        )
        sampled = d[:, :-1] / d[:, [-1]]
    else:
        tier = np.select(
            [g.draft_round.eq(1), g.draft_round.between(2, 3)], [1, 2], default=3
        )
        sampled = np.zeros_like(classes)
        for idx in g.groupby(["start", tier]).indices.values():
            w = rng.multinomial(len(idx), np.full(len(idx), 1 / len(idx)), N)
            sampled += (w @ values[idx]) / count[years[idx[0]]] / len(keys)
    return m.mean(0, keepdims=True), classes, sampled


def records(g, values, stat, metrics, cluster=False):
    point, r1, r2 = [stat(a) for a in bootstrap(g, values, cluster)]

    def change(r, i, metric):
        u = r[:, :, i]
        if metric == "bias":
            u = abs(u)
        if metric == "slope":
            u = abs(u - 1)
        return u - u[:, [0]]

    for i, metric in enumerate(metrics):
        a, b = [change(r, i, metric) for r in [r1, r2]]
        for j, name in enumerate(NAMES[1:], 1):
            lo, hi = np.quantile(a[:, j], [0.025, 0.975])
            l, h = np.quantile(b[:, j], [0.025, 0.975])
            yield {
                "metric": metric,
                "model": name,
                "old": point[0, 0, i],
                "new": point[0, j, i],
                "lo": lo,
                "hi": hi,
                "plo": l,
                "phi": h,
            }


def errors(g, src, lg, mode):
    p = g[NAMES].values
    y = g.truth.values[:, None]
    err = p - y
    m = np.c_[err**2, err, p, p**2, p * y, np.broadcast_to(y, p.shape)]

    def stats(a):
        mse, bias, x, xx, xy, y = np.split(a, 6, axis=1)
        slope = (xy - x * y) / (xx - x * x)
        return np.stack([np.sqrt(mse), bias, slope], axis=2)

    for row in records(g, m, stats, ["rmse", "bias", "slope"], src != "rook"):
        logs.setdefault("errors", []).append(
            dict(lg=lg, book=mode, source=src, n=len(g), **row)
        )


def pair(r, v, segment, ref="live"):
    left = r[ref].values[:, None]
    right = v[ref].values[None, :]
    ok = abs(left - right) <= np.maximum(37, 0.25 * left)
    if segment == "wrqb":
        rank = v[ref].where(v.pos.eq("QB")).rank(method="first", ascending=False)
        ok &= r.pos.eq("WR").values[:, None] & rank.between(13, 24).values[None, :]
    if segment == "established":
        ok &= v.exp.ge(4).values[None, :]
    i, j = np.where(ok)
    assert not (r.player_id.values[i] == v.player_id.values[j]).any()
    diff = r[NAMES].values[i] - v[NAMES].values[j]
    n = np.bincount(i, minlength=len(r))
    a = r[["start", "player_id", "draft_round", "pos"]].copy()
    a["pairs"] = n

    def reduce(q):
        mat = np.zeros((len(r), q.shape[1]))
        np.add.at(mat, i, q)
        return mat / np.maximum(n[:, None], 1)

    change = (np.sign(diff) - np.sign(diff[:, [0]])) * 0.5
    for name in ["truth", "earned", "five", "redraw"]:
        spread = r[name].values[i] - v[name].values[j]
        gain = reduce(change * spread[:, None])
        if name == "truth":
            data = {
                "bias": reduce(diff - spread[:, None]),
                "flip": reduce((change != 0) * 1) * n[:, None],
            }
        data[name] = gain
    for k, g in data.items():
        a[[k + "_" + c for c in NAMES]] = g
    return a[n > 0]


def decisions(r, v, lg, mode, segment):
    ref = "archive" if segment == "archive" else "live"
    if segment == "nfl":
        v = v.copy()
        v[NAMES] = v[["nfl_" + k for k in NAMES]].values
    d = pd.concat(
        [pair(a, v[v.start == y], segment, ref) for y, a in r.groupby("start")],
        ignore_index=True,
    )
    metrics = ["truth", "bias", "earned", "redraw"]
    if mode == "archive":
        metrics.append("five")
    data = d[[k + "_" + c for k in metrics for c in NAMES]].values

    def stats(m):
        return np.stack(np.split(m, len(metrics), axis=1), axis=2)

    info = {"lg": lg, "book": mode, "segment": segment}
    for row in records(d, data, stats, metrics):
        logs.setdefault("trades", []).append(
            dict(
                **info,
                classes=d.start.nunique(),
                n=len(d),
                pairs=d.pairs.sum(),
                flips=round(d["flip_" + row["model"]].sum()),
                **row,
            )
        )
    for y, g in d.groupby("start"):
        logs.setdefault("classes", []).append(
            dict(
                **info,
                start=y,
                n=len(g),
                pairs=g.pairs.sum(),
                bias=g.bias_live.mean(),
                shared_bias=g.bias_shared.mean(),
                **{k: g["truth_" + k].mean() for k in NAMES[1:]},
            )
        )
    if segment == "all":
        x = d[["truth_" + k for k in NAMES]].values
        scores = bootstrap(d, x)
        for contrast in ("separate", "flat", "half"):
            col = NAMES.index(contrast)
            p, u, w = [a[:, 1] - a[:, col] for a in scores]
            loo = d.groupby("start").truth_shared.mean()
            leave = (loo.sum() - loo) / (len(loo) - 1)
            logs.setdefault("contrasts", []).append(
                dict(
                    **info,
                    vs=contrast,
                    gain=p[0],
                    lo=np.quantile(u, 0.025),
                    hi=np.quantile(u, 0.975),
                    plo=np.quantile(w, 0.025),
                    phi=np.quantile(w, 0.975),
                    shared_vs_live_leave_min=leave.min(),
                    shared_vs_live_leave_max=leave.max(),
                )
            )


def main():
    for lg in ["sf", "1qb"]:
        for mode in ["archive", "dated"]:
            r, v = [
                pd.read_pickle(OUT / f"{lg}-{mode}-{src}.pkl")
                for src in ["rook", "vet"]
            ]
            for src, g in [("rook", r), ("vet", v), ("established", v[v.exp >= 4])]:
                errors(g, src, lg, mode)
                if mode == "archive" and src != "established":
                    # Post-hoc scale check. Undo the common population normalization
                    # on both opening price and residual. Forecast scores only.
                    train = pd.read_parquet(
                        Path(os.environ["ADJ"]) / f"{lg}-train.parquet"
                    )
                    scale = train.y10.sum() / train.y5.sum()
                    absolute = g.copy()
                    absolute[NAMES] = absolute[NAMES] * scale
                    absolute["truth"] = absolute.earned + absolute.residual * scale
                    errors(absolute, src, lg, "scale-check")
            for segment in ["all", "wrqb", "established", "nfl"] + (
                ["archive"] if mode == "archive" else []
            ):
                decisions(r, v, lg, mode, segment)
            print(lg, mode, flush=True)
    for k, rows in logs.items():
        pd.DataFrame(rows).to_csv(D / f"{k}.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
