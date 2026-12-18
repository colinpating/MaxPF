"""Exact decomposition of mean discounted signed error. No survivorship filter."""

import sys
from itertools import permutations
from pathlib import Path

import numpy as np
import pandas as pd
from chain import LG, W, om
from score import calibration, get, history, outcomes, value


def split(g):
    # Weighted ratios telescope to cohort total. Shapley-average substitution orders.
    def ratios(a):
        totals = np.array([g.w.sum()] + [g.w @ z for z in a])
        return totals[1:] / np.maximum(totals[:-1], 1e-15)

    f = ratios([g.survival, g.n, g.good, g.par])
    a = ratios([g.active, g.g, g.ok, g.earned])
    diff = np.zeros(4)
    for order in permutations(range(4)):
        x = a.copy()
        for i in order:
            prev = x.prod()
            x[i] = f[i]
            diff[i] += x.prod() - prev
    p = diff * g.w.sum() / 24
    other = [g.w @ (g.price / g.k - g.par), g.w @ (g.earned - g.real / g.k)]
    return np.r_[p, other]


def measure(folder, lg, prod):
    hist = history(folder, lg)
    s = pd.read_parquet(folder / "season.parquet")
    truth = outcomes(folder, lg)
    if prod:
        hist = get(folder / "production.parquet", lg)
    z = hist.copy() if prod else get(folder / "stages.parquet", lg)
    z = z[(z.t >= (2016 if prod else 2013)) & (z.t + z.h <= 2025)].copy()
    keys = pd.MultiIndex.from_arrays([z.player_id, z.t + z.h])
    a = s.reindex(keys).fillna(0)
    z["g"] = a.g.values
    z["n"] = z.survival * z.games_if_active
    z["good"] = z.n * z.hit
    z["active"] = (z.g > 0).astype(float)
    z["earned"] = 0.0
    for h, r in enumerate(om.RULE[lg], 1):
        p = np.maximum(0, a[r].values - z.g * z.pos.map(om.LV[r]))
        z.loc[z.h == h, "earned"] = p[z.h == h]
    z["ok"] = z.g * (z.earned > 0)
    z["real"] = truth.reindex(keys).fillna(0).values
    for t, g in z.groupby("t"):
        k, b = calibration(lg, truth, s, hist, t, start=2015 if prod else 2005)
        z.loc[g.index, "k"] = k
        z.loc[g.index, "price"] = value(g.par, k, b, g.pos)
    z["w"] = W[z.h - 1] * z.k

    z["pv"] = z.price * W[z.h - 1]
    z["rank"] = z.groupby(["player_id", "t"]).pv.transform("sum")
    z["top"] = z.groupby(["t", "h"])["rank"].rank(ascending=False) <= 300
    z["bias"] = (z.price - z.real) * W[z.h - 1]
    print("rates", lg, z.groupby("t").k.first().values.round(4))
    for i, j in [(2013, 2015), (2016, 2020), (2021, 2024)]:
        d = z[z.t.between(i, j)]
        if d.empty:
            continue
        n = len(d[["t", "player_id"]].drop_duplicates())
        k = calibration(lg, truth, s, hist, 2026, start=2015)[0]
        print(
            lg,
            i,
            "production" if prod else "extended",
            "mean observed, predicted, before discount, fixed slope",
            (np.array([d.real, d.price, d.par * d.k, d.par * k]) @ W[d.h - 1] / n).round(4),
        )
        for label, q in [
            ("all", d),
            ("top300", d[d.top]),
            ("rest", d[~d.top]),
            *d.groupby("pos"),
            *d.groupby("h"),
        ]:
            n = len(q[["player_id", "t"]].drop_duplicates())
            parts = sum(split(g) for _, g in q.groupby(["t", "pos", "h"])) / n
            np.testing.assert_allclose(parts.sum(), q.bias.sum() / n, atol=1e-7)
            print(label, "bias", round(parts.sum(), 4), parts.round(4))
    return z.set_index(["player_id", "pos", "t", "h"])


def compare(prod, extended):
    """Hold prices fixed while swapping PAR, then switch rate and small-season correction."""
    q = prod.join(extended[["par", "k", "price"]].add_prefix("long_"), how="left", validate="1:1")
    assert q.long_par.notna().all()
    q["par_effect"] = (q.par - q.long_par) * q.long_k
    q["rate_effect"] = q.par * (q.k - q.long_k)
    q["discount_effect"] = (q.price - q.par * q.k) - (q.long_price - q.long_par * q.long_k)
    q = q.reset_index()
    for year, a in q.groupby(q.t >= 2021):
        diff = a[["par_effect", "rate_effect", "discount_effect"]].to_numpy()
        np.testing.assert_allclose(diff.sum(axis=1), a.price - a.long_price, atol=1e-10)
        print("change to production", a.t.min(), (W[a.h - 1] @ diff / len(a[a.h == 1])).round(4))


if __name__ == "__main__":
    for lg in LG:
        compare(measure(Path(sys.argv[1]), lg, True), measure(Path(sys.argv[1]), lg, False))
