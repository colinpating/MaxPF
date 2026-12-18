"""Research only. Post-fit annual replay calibration and shared scoring."""

import numpy as np
import pandas as pd
from chain import W
from score import bands, boot

# One point of each year always carries the same time weight on both sides.
METHODS = ["raw", "mass", "slope", "position", "decay", "pos_decay", "size", "balanced", "blend", "trend"]


def reprice(train, pos, pred):
    """Annual rates. Pool sparse cells, especially when few stars survived."""
    n, h = pred.shape
    test = pd.DataFrame(
        dict(pos=np.repeat(np.asarray(pos), h), h=np.tile(np.arange(1, h + 1), n), p=pred.ravel())
    )
    z = train.copy()
    z["x"] = z.p * z.w
    z["y"] = z.v * z.w
    z["xx"] = z.p * z.x
    z["xy"] = z.p * z.y

    def ratio(y, x):
        return np.clip(y / max(1e-10, x), 0.35, 1.4)

    mass = ratio(z.y.sum(), z.x.sum())
    slope = ratio(z.xy.sum(), z.xx.sum())
    rates = {"raw": 1.0, "mass": mass, "slope": slope}
    for frame in (test, z):
        frame["late"] = np.minimum(frame.h, 5)
        frame["band"] = np.searchsorted([0.5, 2, 5], frame.p)
    for key, cols in [
        ("position", ["pos"]),
        ("decay", ["late"]),
        ("pos_decay", ["pos", "late"]),
        ("size", ["pos", "band"]),
        ("balanced", ["pos"]),
    ]:
        g = z.groupby(cols, as_index=False)[["x", "y", "xx", "xy"]].sum()
        t = test[cols].merge(g, on=cols, how="left", sort=False).fillna(0)
        if key == "balanced":
            factor = (t.y + 100 * mass) / (t.x + 100)
        else:
            factor = (t.xy + 500 * slope) / (t.xx + 500)
        rates[key] = np.clip(factor.values.reshape(pred.shape), 0.35, 1.4)
    rates["blend"] = (rates["balanced"] + rates["position"]) / 2
    # Calendar drift control. Last four complete seasons, shrunk to the long run.
    recent = z[z.year >= z.year.max() - 3]
    rates["trend"] = ratio(recent.xy.sum() + 1000 * slope, recent.xx.sum() + 1000)
    return {key: pred * rates[key] for key in METHODS}


def actual_array(d, truth, h):
    return np.column_stack(
        [
            truth.reindex(pd.MultiIndex.from_arrays([d.player_id, d.start + j])).fillna(0).values
            for j in range(h)
        ]
    )


def add_prices(d, truth, first, calibrated, suffix, last=2025):
    """Compare truncated forecasts with common actuals. Prefixes use only completed labels."""
    a = actual_array(d, truth, 10)
    assert d.start.max() <= last
    obs = d.start.to_numpy()[:, None] + np.arange(10) <= last
    out = d.copy()
    for h in [3, 4, 5, 10]:
        out["y" + str(h)] = np.where(obs[:, h - 1], a[:, :h] @ W[:h], np.nan)
    mask = obs[:, :5] * W[:5]
    out["yp"] = (a[:, :5] * mask).sum(1)
    for name, v in calibrated.items():
        out[name] = (v[:, :5] * mask).sum(1)
    for name, v in [("v", first), ("c", calibrated[suffix])]:
        for h in [3, 4, 5, 10]:
            if h <= v.shape[1]:
                out[name + str(h)] = v[:, :h] @ W[:h]
    return out


def select(ds):
    assert all(g.start.max() <= 2013 for g in ds)
    z = pd.concat(ds, ignore_index=True)
    e = z[METHODS].values - z.yp.values[:, None]
    r = np.sqrt((e**2).mean(0))
    print("development", METHODS, r.round(4), e.mean(0).round(4), flush=True)
    return METHODS[r.argmin()]


def report(tag, d, cols, y, detail=False):
    assert d[y].notna().all() and len(d)

    def row(name, g):
        e = g[cols].values - g[y].values[:, None]
        print(tag, name, len(g), np.sqrt((e**2).mean(0)).round(4), e.mean(0).round(4))
        return e**2

    print(y, cols)
    a = row("all", d)
    print("95 year", boot(a, d.start.values).flatten())
    if "draft_round" in d:
        print("95 player", boot(a, bands(d), True).flatten())
    if detail:
        for c in ["pos", "start"]:
            for name, g in d.groupby(c):
                row(name, g)
