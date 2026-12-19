"""Forward-only continuous draft position updates for test 4."""

import itertools
import json
import sys

import numpy as np
import pandas as pd
from scipy.optimize import nnls
from scipy.special import expit

from ordered import bounded
from study import HOME, LG, E, W, aggregate, arr, load

sys.path.insert(0, str(HOME.parent / "ktc"))

GRID = list(
    itertools.product(
        "AB",
        [1, 3],
        ["flat", "fade"],
        [2, 4, 8, 0],
        [1, 10, 50, 200],
        [0.25, 0.5, 0.75, 1.0],
    )
)
KEY = ["t", "player_id"]


def rookie(d, w):
    # Use only the first 14 weeks of the rookie season, also after year two.
    a = d.copy()
    a["entry"] = a.t - a.year + 1
    idx = pd.MultiIndex.from_frame(a[["player_id", "entry"]])
    r = w.reindex(idx)
    a["prod"] = (r.points - r.games * a.level.values).fillna(0).values
    a["games1"] = r.games.fillna(0).values
    return a


def prepare(stage, lg, w):
    from one_method import LV, RULE

    level = LV[RULE[lg][0]]["RB"]
    d, v = load(stage)
    d = d[d.lg.eq(lg)].reset_index(drop=True)
    v = v[v.lg.eq(lg)].copy()
    last = 2015 if stage == "early" else 2025
    y = pd.concat(
        [
            pd.read_parquet(E / f"peer4-{last}-{pos}.parquet")
            for pos in ["QB", "RB", "WR", "TE"]
        ],
        ignore_index=True,
    )
    y = y[y.lg.eq(lg)].copy()
    y[[f"base{i}" for i in range(5)]] = arr(y, "n") + y.weight.values[:, None] * (
        arr(y, "p") - arr(y, "n")
    )
    # Validate exact original anchor quotes before admitting additional peers.
    ix = pd.MultiIndex.from_frame(d[KEY])
    yy = y.set_index(KEY).loc[ix]
    np.testing.assert_array_equal(arr(d, "base"), arr(yy, "base"))
    np.testing.assert_array_equal(arr(d, "cash"), arr(yy, "cash"))
    picks = pd.read_parquet(E / f"picks4-{stage}.parquet")
    peers = pd.concat(
        [
            v.assign(kind="vet"),
            y.assign(kind="young"),
            picks[picks.lg.eq(lg)].assign(kind="pick"),
        ],
        ignore_index=True,
    )
    assert not peers.duplicated(KEY).any()
    train = d
    if stage == "later":
        older = pd.read_parquet(E / "bridge4.parquet")
        train = pd.concat([older[older.lg.eq(lg)], d], ignore_index=True)
    assert not train.duplicated(KEY).any()
    train = rookie(train.assign(level=level), w)
    rby = y[y.pos.eq("RB") & y.year.le(2)].copy()
    target = rookie(rby.assign(level=level).reset_index(drop=True), w)
    assert (target.entry == rby.entry.values).all()
    np.testing.assert_allclose(
        (target.g * target.pg)[target.year == 1],
        target["prod"][target.year == 1],
        atol=1e-6,
    )
    return train, target, peers


def features(pick, prod, degree, family):
    x = np.log(300 / np.clip(np.nan_to_num(pick, nan=300.0), 1, 300)) / np.log(300)
    z = (
        x[:, None]
        if degree == 1
        else np.column_stack([1 - (1 - x) ** 3, 3 * x * x - 2 * x**3, x**3])
    )
    f = np.ones_like(z)
    if family == "B":
        f = np.column_stack([f, f * expit(np.asarray(prod)[:, None] / 25)])
        z = np.tile(z, 2)
    return z, f


def training(d, t, lg):
    # Require both completed seasons even for annual training labels.
    i, h = np.where(
        (d.entry.values[:, None] + 2 < t)
        & (d.year.values[:, None] + np.arange(1, 6) <= 5)
        & (d.t.values[:, None] + np.arange(1, 6) < t)
    )
    # Do not even carry unused future payout columns into the fitter.
    q = (
        d[["player_id", "entry", "t", "pick", "prod", "lg"]]
        .iloc[i]
        .reset_index(drop=True)
    )
    q["target"] = q.t + h + 1
    q["h"] = h + 1
    q["res"] = arr(d, "cash")[i, h] - arr(d, "base")[i, h]
    q["w"] = 1 / q.groupby(["player_id", "target"]).target.transform("size")
    assert len(q) and q.target.max() < t and (q.entry <= t - 3).all()
    assert np.isfinite(q.res).all() and q.lg.eq(lg).all()
    return q


def fitted(q, spec):
    family, degree, path, halflife, penalty, _strength = spec
    z, f = features(q.pick.values, q["prod"].values, degree, family)
    wt = q.w.values.copy()
    if halflife:
        wt *= 2.0 ** ((q.entry.values - q.entry.max()) / halflife)
    center = (
        np.average(z, axis=0, weights=wt)
        if family == "A"
        else ((wt[:, None] * f * z).sum(0) / (wt @ f))
    )
    a = f * (z - center)
    if path == "fade":
        a /= np.sqrt(q.h.values[:, None])
    scale = np.maximum(np.sqrt(np.average(a * a, weights=wt, axis=0)), 1.0e-10)
    mat = np.sqrt(wt[:, None]) * a / scale
    beta = (
        nnls(
            np.vstack([mat, np.eye(len(scale)) * np.sqrt(penalty)]),
            np.r_[np.sqrt(wt) * q.res.values, np.zeros(len(scale))],
        )[0]
        / scale
    )
    return {
        "spec": list(spec),
        "center": center.tolist(),
        "beta": beta.tolist(),
        "last": int(q.target.max()),
        "entries": int(q.entry.nunique()),
    }


def change(pick, prod, model):
    family, degree, path, _, _, strength = model["spec"]
    x, f = features(pick, prod, degree, family)
    slope = (f * (x - model["center"])) @ model["beta"]
    return (
        slope[:, None]
        * strength
        / (np.sqrt(np.arange(1, 6)) if path == "fade" else np.ones(5))
    )


def apply(d, model, week=14):
    return bounded(d, change(d.pick.values, d["prod"].values, model), week)


def forward(train, target, lg, grid):
    pred = np.empty((len(grid), len(target), 5))
    records = {}
    for t, g in target.groupby("t"):
        q = training(train, t, lg)
        records[int(t)] = []
        cache = {}
        for j, spec in enumerate(grid):
            key = tuple(spec[:-1])
            if key not in cache:
                cache[key] = fitted(q, spec)
            model = dict(cache[key], spec=list(spec))
            pred[j, g.index] = apply(g, model)
            records[int(t)].append(model)
    assert np.isfinite(pred).all() and (pred >= 0).all()
    return pred, records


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


def select():
    from era2 import weekly

    w, _ = weekly(2015)
    scores = pd.DataFrame(
        GRID, columns=["family", "degree", "path", "half", "ridge", "fraction"]
    )
    ranges = {}
    for lg in LG:
        tr, d, p = prepare("early", lg, w)
        d = d[d.t.ge(2011)].reset_index(drop=True)
        pred, _ = forward(tr, d, lg, GRID)
        n = np.minimum(3 - d.year, 2015 - d.t)
        gain, count, _, b, z, y = combine(book4(d, p, pred, n))
        scores[lg + "_gain"] = aggregate(d, gain)
        scores[lg + "_mse"] = aggregate(
            d, (z - y[:, None]) ** 2 - ((b - y) ** 2)[:, None]
        )
        scores[lg + "_move"] = np.abs(z - b[:, None]).max(0)
        print(lg, len(d), count.sum(), flush=True)
        ranges[lg] = widths(d, pred)
    scores["mse"] = (scores.sf_mse + scores["1qb_mse"]) / 2
    scores["gain"] = (scores.sf_gain + scores["1qb_gain"]) / 2
    scores["active"] = scores.sf_move + scores["1qb_move"] > 1.0e-8
    scores["ok"] = scores.active & scores.mse.le(1.0e-9)

    def best(s):
        use = s[s.ok]
        if len(use):
            return int(
                use.sort_values(
                    ["gain", "mse"], ascending=[False, True], kind="stable"
                ).index[0]
            )
        return int(s[s.active].mse.idxmin())

    ab = [best(s) for _, s in scores.groupby("family")]
    stress = [int(s.gain.idxmax()) for _, s in scores.groupby("family")]
    winner = best(scores)
    assert winner in ab
    info = {
        "finalists": [GRID[j] for j in ab],
        "stress": [GRID[j] for j in stress],
        "win": ab.index(winner),
        "eligible": bool(scores.ok[winner]),
        "widths": {
            lg: {
                k: v[[0] + [i + 1 for i in ab + stress]].tolist()
                for k, v in val.items()
            }
            for lg, val in ranges.items()
        },
    }
    print(scores.loc[ab].to_string(), info["win"])
    scores.to_csv(HOME / "grid4.csv", index=False, float_format="%.10g")
    (HOME / "frozen4.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    select()
