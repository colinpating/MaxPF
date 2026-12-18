"""Value units, calendar-matched prices and paired diagnostics shared with the prospect study."""

import numpy as np
import pandas as pd
from chain import K, W


def outcomes(folder, lg):
    base = folder / "vintage"
    check = pd.read_csv(base / f"{lg}_2015.csv").set_index("pid").d_title
    dl = [pd.read_csv(base / f"{lg}_{t}.csv") for t in range(2005, 2015)]
    dl.append(pd.read_csv(K / f"replay_title_odds_{lg}.csv"))
    ref = dl[-1].query("season==2015").set_index("pid").d_title
    assert len(ref) == len(check)
    np.testing.assert_allclose(check.reindex(ref.index), ref, atol=1e-10)
    v = pd.concat(dl).set_index(["pid", "season"]).d_title * 100
    assert v.index.is_unique
    return v


def value(p, k, b, pos):
    z = p * k
    coeff = np.asarray(pos.map(b))
    if p.ndim == 2:
        coeff = coeff[:, None]
    return z * (1 + coeff * np.maximum(0, 1 - z / 2))


def get(f, lg):
    d = pd.read_parquet(f)
    return d[d.lg == lg].reset_index(drop=True)


def history(folder, lg):
    return pd.concat([get(folder / f"week{y}.parquet", lg) for y in range(2006, 2025)], ignore_index=True)


def calibration(lg, truth, s, hist, before, omit=(), start=2005, horizon=5):
    # Match om.rate and om.discounts, using only completed seasons from this window.
    y = s.reset_index()
    y = y[(y.season >= start) & (y.season < before) & ~y.player_id.isin(omit)]
    from chain import om

    r = om.RULE[lg][0]
    p = np.maximum(0, y[r] - y.g * y.pos.map(om.LV[r])).values
    a = truth.reindex(pd.MultiIndex.from_arrays([y.player_id, y.season])).fillna(0).values
    k = (p @ a) / (p @ p)
    z = hist[
        (hist.t + hist.h < before)
        & (hist.t + hist.h >= start)
        & (hist.h <= horizon)
        & ~hist.player_id.isin(omit)
    ].copy()
    z["season"] = z.t + z.h
    z["v"] = truth.reindex(pd.MultiIndex.from_arrays([z.player_id, z.season])).fillna(0).values
    w = 1 / z.groupby(["player_id", "season"]).h.transform("size")
    f = z.par * k
    fade = (1 - f / 2).clip(lower=0)
    z["miss"], z["mass"] = w * fade * (z.v - f), w * fade**2 * f
    b = {}
    for pos, g in z.groupby("pos"):
        g = g.groupby("player_id")[["miss", "mass"]].sum()
        D = g.mass.sum()
        raw = g.miss.sum() / D
        var = ((g.miss - raw * g.mass) ** 2).sum() / D**2
        b[pos] = (
            float(np.clip(raw * (1 - 4 * var / raw**2) * D / (D + 10), -1, 1)) if raw**2 > 4 * var else 0.0
        )
    return k, b


def actual(d, truth, last, end, k, b):
    """End of year state at 'last'. Realized zeros for absences, continuation only after last."""
    assert d.start.max() <= last
    end = end.copy()
    assert end.t.eq(last).all()
    end["v"] = value(end.par, k, b, end.pos)
    forecast = end.set_index(["player_id", "h"]).v
    result = []
    for h in range(10):
        year = d.start + h
        real = truth.reindex(pd.MultiIndex.from_arrays([d.player_id, year])).fillna(0).values
        tail = forecast.reindex(pd.MultiIndex.from_arrays([d.player_id, year - last])).fillna(0).values
        result.append(np.where(year <= last, real, tail))
    return np.column_stack(result)


def boot(a, groups, player=False):
    """Vectorized paired bootstrap of RMSE change, keeps whole years or round-stratified players."""
    rng = np.random.default_rng(1218)
    arr = np.array(a)
    idx = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    if player:
        mass = sum(arr[rng.choice(g, (10000, len(g)))].sum(1) for g in idx) / len(arr)
    else:
        v = np.array([arr[g].sum(0) for g in idx])
        n = np.array([len(g) for g in idx])
        cnt = rng.multinomial(len(v), np.full(len(v), 1 / len(v)), size=10000)
        mass = (cnt @ v) / (cnt @ n)[:, None]
    change = np.sqrt(mass[:, 1:]) - np.sqrt(mass[:, :1])
    return np.percentile(change, [2.5, 97.5], axis=0).T.round(4)


def bands(d):
    return np.select([d.draft_round == 1, d.draft_round <= 3], [1, 2], default=3)


def pairs(d):
    # Both sides use the midpoint of the two methods, not selections from just one.
    for p in ("WR", "QB", "TE"):
        z = d[d.pos == "RB"].merge(d[d.pos == p], on="start")
        x = (z.old_x + z.new_x) / 2
        y = (z.old_y + z.new_y) / 2
        q = z[((x - y).abs() <= np.maximum(1, 0.25 * (x + y) / 2)) & (z.y_x != z.y_y)].copy()
        for m in ("old", "new"):
            q[m] = 0.5 + 0.5 * np.sign((q[m + "_x"] - q[m + "_y"]) * (q.y_x - q.y_y))
        row = q.groupby("start")[["old", "new"]].mean()
        delta = (row.new - row.old).values
        ci = np.percentile(np.random.default_rng(17).choice(delta, (10000, len(delta))).mean(1), [2.5, 97.5])
        print("RB vs", p, len(q), (row.mean().values * 100).round(2), (ci * 100).round(2))


def describe(d, rook=False):
    cols = ["old", "new", "constant"]

    def summary(k, g):
        err = g[cols].values - g.y.values[:, None]
        print(
            k,
            len(g),
            "rmse",
            np.sqrt((err**2).mean(0)).round(4),
            "bias",
            err.mean(0).round(4),
            "price",
            g[cols].mean().values.round(3),
            "actual 5/10",
            g[["first", "y"]].mean().values.round(3),
        )

    summary("total", d)
    for col in ["pos", "start"]:
        for k, g in d.groupby(col):
            summary(k, g)
    losses = (d[cols].values - d.y.values[:, None]) ** 2
    if rook:
        print("players", boot(losses, bands(d), True).flatten())
    print("classes", boot(losses, d.start.values).flatten())
    pairs(d)
    # Skill relative to a generic tail, apart from the mechanical benefit of adding any points.
    tail = d[cols].values - d.old.values[:, None] - (d.y - d["first"]).values[:, None]
    print("tail rmse", np.sqrt((tail**2).mean(0)).round(4), boot(tail**2, d.start.values).flatten())
    if rook:
        print("tail player", boot(tail**2, bands(d), True).flatten())
    pair = []
    for _, g in d.groupby("start"):
        e = g[["old", "new"]].values - g.y.values[:, None]
        pair.append(2 * e.var(0) * len(g) / (len(g) - 1))
    print("difference RMSE", np.sqrt(np.mean(pair, 0)).round(4), boot(pair, np.arange(len(pair))).flatten())


def checkpoint(d, truth, folder, lg, s, hist):
    # Remove the final five real seasons at a fixed checkpoint. Forecast the remainder with no look-ahead.
    a = []
    for t, g in d.groupby("start"):
        end = t + 4
        k, b = calibration(lg, truth, s, hist, end + 1)
        q = actual(g, truth, end, get(folder / f"end{end}.parquet", lg), k, b)
        np.testing.assert_allclose(q[:, :5] @ W[:5], g["first"])
        a.append(g.assign(estimate=q @ W[:10]))
    z = pd.concat(a)
    for name, g in [("checkpoint", z), *z.groupby("pos")]:
        e = g[["first", "estimate"]].values - g.y.values[:, None]
        print(
            name,
            "year5 zero vs chain RMSE",
            np.sqrt((e**2).mean(0)).round(4),
            "bias",
            e.mean(0).round(4),
            boot(e**2, g.start.values).flatten(),
        )
        if "draft_round" in g:
            print("player", boot(e**2, bands(g), True).flatten())


def caps(d, truth):
    for n in [12, 15]:
        q = d[d.start <= 2026 - n].copy()
        if q.empty:
            continue
        q["rest"] = sum(
            W[j] * truth.reindex(pd.MultiIndex.from_arrays([q.player_id, q.start + j])).fillna(0).values
            for j in range(10, n)
        )
        print("observed cap", n, len(q), q.groupby("pos")[["y", "rest"]].mean().round(4).T.to_dict())
