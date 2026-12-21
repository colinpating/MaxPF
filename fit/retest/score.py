"""Shared reporting. Never export offers, rosters or source rows."""

import numpy as np
import pandas as pd
from pathlib import Path
from functools import lru_cache

D = Path(__file__).resolve().parent


def paired(a, b=None):
    if b is None:
        b = a
    raw = []
    for y, x in a.groupby("t"):
        v = b[b.t == y]
        A = x.old.values[:, None]
        B = v.old.values
        ok = (abs(A - B) <= np.maximum(37, 0.25 * A)) & (
            x.player_id.to_numpy()[:, None] != v.player_id.to_numpy()
        )
        calls = 0.5 * (np.sign(x.new.values[:, None] - v.new.values) - np.sign(A - B))
        out = x.copy()
        out["pairs"] = ok.sum(1)
        out["flips"] = (ok & (calls != 0)).sum(1)
        for z, label in [("truth", "gain"), ("earned", "paid")]:
            out[label] = ((x[z].values[:, None] - v[z].values) * ok * calls).sum(
                1
            ) / out.pairs.clip(lower=1)
        raw.append(out)
    return pd.concat(raw, ignore_index=True)


def weights(g):
    return (1 / g.groupby("t").t.transform("size") / g.t.nunique()).to_numpy()


def stat(a):
    return np.stack(
        [
            np.sqrt(a[..., 0]),
            a[..., 1],
            (a[..., 5] - a[..., 3] * a[..., 4])
            / np.maximum(1e-9, a[..., 2] - a[..., 3] ** 2),
            *np.moveaxis(a[..., 6:], -1, 0),
        ],
        axis=-1,
    )


@lru_cache(maxsize=16)
def mw(n, seed, B):
    return np.random.default_rng(seed).multinomial(n, np.ones(n) / n, B) / n


def bounds(g, x, cls, seed, B):
    means = pd.DataFrame(x).groupby(g.t.to_numpy()).mean().values
    yr = mw(len(means), seed, B) @ means
    rng = np.random.default_rng(seed)
    if cls:
        pl = np.zeros_like(yr)
        tier = np.select([g.draft_round.eq(1), g.draft_round.le(3)], [1, 2], default=3)
        for ix in g.groupby(["t", tier]).indices.values():
            pl += (
                rng.multinomial(len(ix), np.ones(len(ix)) / len(ix), B)
                @ x[ix]
                / (g.t == g.t.iloc[ix[0]]).sum()
                / len(means)
            )
    else:
        pid, ids = pd.factorize(g.player_id)
        a = np.zeros((len(ids), x.shape[1] + 1))
        np.add.at(a, pid, np.c_[x, np.ones(len(g))] * weights(g)[:, None])
        p = np.vstack(
            [
                rng.multinomial(len(ids), np.ones(len(ids)) / len(ids), 250) @ a
                for _ in range(B // 250)
            ]
        )
        pl = p[:, :-1] / p[:, [-1]]
    return means.mean(0), yr, pl


def review(x, k, lg, rule, cls=False, seed=191219, B=10000):
    # Absolute residuals from all other classes in the same incumbent price band.
    # Descriptive only. Neither prices nor the selector see these interval estimates.
    assert np.isfinite(x[["old", "new", "truth", "earned"]]).all().all()
    a = x.reset_index(drop=True)
    c = a[a.pairs > 0].reset_index(drop=True)
    r = dict(
        id=k,
        lg=lg,
        rule=rule,
        n=len(a),
        matched=len(c),
        years=c.t.nunique(),
        pairs=c.pairs.sum(),
        flips=c.flips.sum(),
    )
    err = a[["old", "new"]].values - a.truth.values[:, None]
    band = np.digitize(a.old, [37, 150, 400])
    h = np.zeros_like(err)
    for (t, u), ix in a.groupby(["t", band]).indices.items():
        mask = (a.t != t) & (band == u)
        if mask.sum() < 15:
            mask = a.t != t
        h[ix] = np.quantile(abs(err[mask]), 0.8, axis=0)
    q = a[["old", "new"]].values
    y = a.truth.to_numpy()[:, None]
    d = np.stack(
        [
            err**2,
            err,
            q**2,
            q,
            y + q * 0,
            q * y,
            abs(err) <= h,
            2 * h,
            2 * h + 10 * np.maximum(0, abs(err) - h),
        ],
        axis=-1,
    )
    pts, u, v = bounds(a, d.reshape(len(a), -1), cls, seed, B)
    p = stat(pts.reshape(2, -1))
    for j, name in enumerate(["rmse", "bias", "slope", "cover", "width", "interval"]):
        r[name + "0"], r[name + "1"] = p[:, j]
    for lab, z in [("base", u), ("person", v)]:
        z = stat(z.reshape(B, 2, -1))
        for j, name in [(0, "error"), (2, "cal")]:
            d = z[:, :, j] if j == 0 else abs(z[:, :, j] - 1)
            r[lab + name + "lo"], r[lab + name + "hi"] = np.quantile(
                d[:, 1] - d[:, 0], [0.025, 0.975]
            )
    e, b, f = bounds(c, c[["gain", "paid"]].values, cls, seed, B)
    r["gain"], r["paid"] = e
    r["lo"], r["hi"] = np.quantile(b[:, 0], [0.025, 0.975])
    r["plo"], r["phi"] = np.quantile(f[:, 0], [0.025, 0.975])
    r["mde"] = (r["hi"] - r["lo"]) / 1.4
    return r


def save(results, examples, dest, tag):
    pd.DataFrame(results).to_csv(
        dest / (tag + ".csv"), index=False, float_format="%.6f"
    )
    z = pd.concat(examples, ignore_index=True)
    z = z.drop_duplicates(["id", "lg", "name", "t"])
    assert not z.duplicated(["id", "lg", "name", "t"]).any()
    b = z.pivot(index=["id", "name", "t"], columns="lg", values=["old", "new", "truth"])
    b.columns = ["_".join(x) for x in b.columns]
    b = b.dropna().reset_index()
    b["size"] = (b.new_sf - b.old_sf).abs() + (b.new_1qb - b.old_1qb).abs()
    b.sort_values("size", ascending=False).drop_duplicates(["id", "name"]).groupby(
        "id"
    ).head(5).sort_values(["id", "size"], ascending=[True, False]).to_csv(
        dest / (tag + "-examples.csv"), index=False, float_format="%.3f"
    )
