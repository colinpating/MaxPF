"""Frozen research grid. Inputs live outside both source repositories."""

import itertools
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

HOME = Path(__file__).resolve().parent
E = Path(os.environ.get("E", "/tmp/rb-retention"))
W = 1.08 ** -np.arange(5)
LG = ["sf", "1qb"]
FAMILIES = ["decay", "residual", "workload"]
SPEC = [
    ("decay", shape, 0, f)
    for shape in ["plain", "slot"]
    for f in [0, 0.125, 0.25, 0.5, 0.75]
]
SPEC += list(
    itertools.product(
        FAMILIES[1:],
        ["log", "tiers", "log_x", "tiers_x"],
        [1, 10, 50, 200],
        [0.25, 0.5, 0.75, 1.0],
    )
)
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


def slot(p):
    return np.log(301 / np.clip(p, 1, 300)) / np.log(301)


def slower(price, spread, w, pick, shape, f, progress=1.0):
    # Scale the evidence, keeping the normalized time path at every week.
    scale = f if shape == "plain" else 1 - (1 - f) * np.sqrt(slot(pick))
    shifted = w / (w + (1 - w) * scale + 1.0e-30)
    shifted = np.where(w == 0, 0, shifted)
    return price + spread * (progress * (shifted - w))[:, None]


def arrays(d, shape):
    a = arr(d, "base")
    i, h = np.where(d.year.values[:, None] + np.arange(1, 6) <= 5)
    q = d.iloc[i]
    p = a[i, h]
    x = np.column_stack(
        [
            p,
            np.sqrt(p),
            q.age,
            q.g,
            q.career,
            q.share,
            q.opp,
            q.pg,
            q.pg.clip(lower=0),
            q.year,
            h,
            h * p,
        ]
    )
    cap = (
        slot(q.pick.to_numpy())[:, None]
        if shape.startswith("log")
        else np.column_stack([q.tier == 1, q.tier == 2])
    )
    if shape.endswith("_x"):
        cap = np.column_stack(
            [cap, cap * np.sqrt(p[:, None]), cap * q.career.to_numpy()[:, None] / 16]
        )
    return i, h, x, cap.astype(float)


def scale(x, train):
    return (x - x[train].mean(0)) / np.maximum(x[train].std(0), 1.0e-6)


def ridge(z, y, w, lam):
    return np.linalg.solve(
        (z.T * w) @ z + np.diag([0] + [lam] * (z.shape[1] - 1)), (z.T * w) @ y
    )


def incremental(d, train, shape, penalty):
    i, h, x, c = arrays(d, shape)
    cash = arr(d, "cash")[i, h]
    use = train[i] & np.isfinite(cash)
    # Each target season counts once even if seen from both checkpoints.
    group = pd.MultiIndex.from_arrays(
        [d.player_id.values[i[use]], d.t.values[i[use]] + h[use]]
    )
    ix = group.factorize()[0]
    w = 1 / np.bincount(ix)[ix]
    y = arr(d, "usage")[i, h][use]
    value = cash[use]
    # Fitted cash per opportunity with a zero-volume exit anchored at zero.
    rate = (w * y) @ value / ((w * y) @ y)
    residual = value - x[use, 0]
    u = scale(x, use)
    v = scale(c, use)
    ctrl = np.column_stack([np.ones(len(u)), u])
    z = np.column_stack([ctrl, v])
    target = np.column_stack([residual, y])
    fit = ridge(z[use], target, w, penalty)
    capital = v - ctrl @ ridge(ctrl[use], v[use], w, penalty)
    delta = capital @ fit[-v.shape[1] :] * [1, rate]
    result = np.zeros((len(d), 5, 2))
    result[i, h] = delta
    return result


def scope(base, candidate, positions, years, week):
    """Restrict deltas to years 2–5. During rookie season use deployed progress knots."""
    if not 0 <= week <= 18:
        raise ValueError("Invalid checkpoint")
    progress = json.loads((HOME.parent / "blend/dated.json").read_text())
    p = np.interp(
        week, [0, *progress["weeks"], 14], [0, *progress["progress"]["RB"], 1]
    )
    use = (np.asarray(positions) == "RB") & np.isin(years, [1, 2])
    eligible = use[:, None] & (years[:, None] + np.arange(1, 6) <= 5)
    if p < 1:
        candidate = np.where(
            years[:, None] == 1, base + p * (candidate - base), candidate
        )
    return np.where(eligible, candidate, base)


def update(d, folds, spec):
    """Every out-of-fold prediction uses other whole draft classes in that format."""
    base = arr(d, "base")
    eligible = d.year.values[:, None] + np.arange(1, 6) <= 5
    out = np.empty((len(spec), *base.shape))
    lookup = {}
    for j, (kind, shape, penalty, strength) in enumerate(spec):
        if kind == "decay":
            pred = slower(
                base,
                arr(d, "diff"),
                d.weight.values,
                d.pick.to_numpy(),
                shape,
                strength,
            )
        else:
            key = (shape, penalty)
            if key not in lookup:
                change = np.zeros((*base.shape, 2))
                for train, test in folds:
                    change[test] = incremental(d, train, shape, penalty)[test]
                lookup[key] = change
            delta = lookup[key][:, :, int(kind == "workload")] * strength
            bound = 0.5 * base + 0.25
            pred = np.maximum(0, base + np.clip(delta, -bound, bound))
        out[j] = scope(base, pred, d.pos, d.year.values, 14)
    assert np.isfinite(out).all() and (out >= 0).all()
    assert np.all(out[:, ~eligible] == base[~eligible])
    return out


def book(d, peers, n, price, truth="cash"):
    """Per-anchor change with fixed established peers, in dollars."""
    w = W[:n]
    a = arr(d, "base")[:, :n] @ w
    b = arr(peers, "base")[:, :n] @ w
    x = arr(d, truth)[:, :n] @ w * 37
    y = arr(peers, truth)[:, :n] @ w * 37
    assert np.isfinite(x).all() and np.isfinite(y).all()
    new = price[:, :, :n] @ w
    gain = np.full((len(d), len(new)), np.nan)
    amount = np.zeros(len(d), int)
    flips = np.zeros_like(gain)
    for i in range(len(d)):
        peer = (peers.t.values == d.t.iat[i]) & (
            np.abs(a[i] - b) <= max(1.0, a[i] * 0.25)
        )
        if not peer.any():
            continue
        amount[i] = peer.sum()
        old = np.sign(a[i] - b[peer])
        call = np.sign(new[:, i, None] - b[peer])
        gain[i] = ((call - old) * (x[i] - y[peer]) / 2).mean(axis=1)
        flips[i] = (call != old).sum(axis=1)
    return gain, amount, flips, a * 37, new.T * 37, x


def aggregate(d, x):
    return (
        pd.DataFrame(x)
        .groupby([d.entry.values, d.player_id.values])
        .mean()
        .groupby(level=0)
        .mean()
        .mean()
        .values
    )


def predictions(stage, prior, choices):
    early, _ = load("early")
    d, peers = load(stage, prior)
    for lg in LG:
        train = early[early.lg == lg].reset_index(drop=True)
        t = d[d.lg == lg].reset_index(drop=True)
        p = peers[peers.lg == lg].reset_index(drop=True)
        if stage == "early":
            folds = [
                (t.entry.values != k, t.entry.values == k)
                for k in sorted(t.entry.unique())
            ]
            pred = update(t, folds, choices)
        else:
            a = pd.concat([train, t], ignore_index=True)
            mask = np.arange(len(a)) < len(train)
            pred = update(a, [(mask, ~mask)], choices)[:, ~mask]
        yield lg, t, p, pred


def tune():
    scores = []
    for lg, d, p, pred in predictions("early", "p", SPEC):
        gain = np.full((len(d), len(SPEC)), np.nan)
        err = gain.copy()
        for t, g in d.groupby("t"):
            n = min(2015 - int(t), 5 - int(g.year.min()))
            for year, q in g.groupby("year"):
                h = min(n, 5 - int(year))
                ix = q.index
                a, _, _, b, z, y = book(q, p[p.t == t], h, pred[:, ix])
                gain[ix] = a
                err[ix] = (z - y[:, None]) ** 2 - (b - y)[:, None] ** 2
        scores.append(
            pd.DataFrame(
                {
                    "family": [x[0] for x in SPEC],
                    "lg": lg,
                    "idx": range(len(SPEC)),
                    "gain": aggregate(d, gain),
                    "dmse": aggregate(d, err),
                }
            )
        )
    grid = pd.concat(scores)
    totals = grid.groupby(["idx", "family"], as_index=False)[["gain", "dmse"]].mean()

    def choose(x):
        ok = x[x.dmse <= 0]
        if ok.empty:
            return int(x.sort_values(["dmse", "idx"]).iloc[0].idx)
        return int(
            ok.sort_values(["gain", "dmse", "idx"], ascending=[False, True, True])
            .iloc[0]
            .idx
        )

    chosen = [choose(totals[totals.family == f]) for f in FAMILIES]
    winner = choose(totals[totals.idx.isin(chosen)])
    grid["spec"] = grid.idx.map(lambda j: str(SPEC[j]))
    grid.to_csv(HOME / "early.csv", index=False)
    frozen = {"choices": [SPEC[i] for i in chosen], "winner": SPEC[winner][0]}
    (HOME / "frozen.json").write_text(json.dumps(frozen, indent=2) + "\n")
    print(frozen)
    print(grid[grid.idx.isin(chosen)].to_string(index=False))


if __name__ == "__main__":
    tune()
