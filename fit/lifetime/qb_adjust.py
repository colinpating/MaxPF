"""Frozen QB corrections. Development inputs and outcomes end before the 2013 base."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from chain import LG, W
from horizon import exact
from reprice import actual_array
from score import calibration, get, history, outcomes
from vet_cal import matrix, train


def ratio(y, x, prior, base):
    return np.clip(
        (y + prior * base) / (x + prior) if x + prior > 0 else base, 0.35, 1.4
    )


def recipes(a):
    q = a[a.pos == "QB"]

    def totals(g):
        return (g.w @ g.v, g.w @ g.p, (g.p * g.w) @ g.v, (g.w * g.p) @ g.p)

    y, x, yx, xx = totals(a)
    m, s = ratio(y, x, 0, 1), ratio(yx, xx, 0, 1)
    y, x, yx, xx = totals(q)
    result = {}
    for k in [0, 0.25, 1, 4]:
        mass = ratio(y, x, 100 * k, m)
        slope = ratio(yx, xx, 500 * k, s)
        for key, r in [("mass", mass), ("slope", slope), ("blend", (slope + mass) / 2)]:
            result[f"{key}_{k}"] = np.full((5, 4), r)
        for key, ix in [
            ("horizon", q.h - 1),
            ("size", np.searchsorted([0.5, 2, 5], q.p)),
        ]:
            for prior in [100, 500, 2000]:
                z = np.full((5, 4), slope, dtype=float)
                for i, g in q.groupby(ix):
                    _, _, xy, den = totals(g)
                    z[i, :] = (
                        ratio(xy, den, prior, slope) if key == "horizon" else z[i, :]
                    )
                    if key == "size":
                        z[:, i] = ratio(xy, den, prior, slope)
                result[f"{key}_{k}_{prior}"] = z
    return result


def adjust(p, r):
    return p * np.minimum(1, r[np.arange(p.shape[1]), np.searchsorted([0.5, 2, 5], p)])


def fold(folder, lg, prod=False):
    truth = outcomes(folder, lg)
    hist = get(folder / "production.parquet", lg) if prod else history(folder, lg)
    s = pd.read_parquet(folder / "season.parquet")

    def year(t):
        k, b = calibration(lg, truth, s, hist, t, start=2015 if prod else 2005)
        tr = train(hist, truth, k, b, t)
        assert tr.year.max() < t
        return recipes(tr), k, b

    def forecast(t, last):
        params, k, b = year(t)
        q = hist[hist.t == t]
        z = q[q.h == 1][["player_id", "pos"]].assign(start=t + 1)
        n = min(5, last - t)
        return params, z, matrix(q, z, k, b)[:, :n], actual_array(z, truth, n) @ W[:n]

    return year, forecast


def select(folder):
    metrics = []
    fit = {}
    for lg in LG:
        year, forecast = fold(folder, lg)
        blocks = []
        for t in range(2009, 2012):
            params, z, p, y = forecast(t, 2012)
            mask = z.pos == "QB"
            p = p[mask]
            w = W[: p.shape[1]]
            baseline = p @ w
            blocks.append(
                pd.DataFrame(
                    {
                        "err": baseline - y[mask],
                        **{
                            k: (
                                p
                                * r[
                                    np.arange(p.shape[1]),
                                    np.searchsorted([0.5, 2, 5], p),
                                ]
                            )
                            @ w
                            - baseline
                            for k, r in params.items()
                        },
                    }
                )
            )
        d = pd.concat(blocks)
        e = d.pop("err")
        metrics.append(
            pd.DataFrame(
                dict(linear=d.T @ e.values / (e @ e), quadratic=(d**2).sum() / (e @ e))
            )
        )
        fit[lg] = year(2013)[0]
    score = sum(metrics) / len(metrics)
    score["fraction"] = (-score.linear / score.quadratic).fillna(0).clip(0, 1)
    score["loss"] = (
        1 + 2 * score.linear * score.fraction + score.quadratic * score.fraction**2
    )
    key = score.loss.idxmin()
    strength = float(score.loc[key, "fraction"])
    print(score.nsmallest(6, "loss"))
    return dict(
        recipe=key,
        strength=strength,
        rates={
            lg: (1 + strength * np.minimum(0, fit[lg][key] - 1)).tolist() for lg in LG
        },
    )


def frozen(folder, lg, prod=False):
    frozen = json.loads(Path(__file__).with_name("qb-frozen.json").read_text())
    r = np.array(frozen["rates"][lg])
    _, forecast = fold(folder, lg, prod)
    rows = []
    for t in range(2016, 2025) if prod else range(2013, 2016):
        params, z, p, y = forecast(t, 2025)
        w = W[: p.shape[1]]
        mask = z.pos == "QB"
        old = p @ w
        prior = (p + adjust(p, params["blend_1"])) / 2
        rows.append(
            z.assign(
                y=y,
                live=old,
                qb=np.where(
                    mask,
                    (p * r[np.arange(p.shape[1]), np.searchsorted([0.5, 2, 5], p)]) @ w,
                    old,
                ),
                rolling=np.where(mask, prior @ w, old),
            )
        )
    return pd.concat(rows, ignore_index=True)


def run(folder):
    for lg in LG:
        for prod in [False, True]:
            d = frozen(folder, lg, prod)
            for start, end in [(2017, 2021), (2022, 2025)] if prod else [(2014, 2016)]:
                for group in ["all", "QB"]:
                    q = d[d.start.between(start, end)]
                    if group == "QB":
                        q = q[q.pos == "QB"]
                    e = q[["qb", "rolling", "live"]].values - q[["y"]].values
                    ci = exact(e**2, q.start.values)
                    print(
                        lg,
                        start - 1,
                        group,
                        len(q),
                        "old,frozen,rolling",
                        np.round(np.sqrt((e**2).mean(0))[[2, 0, 1]], 5),
                        np.round(e.mean(0)[[2, 0, 1]], 5),
                        np.round(ci.ravel(), 5),
                    )


if __name__ == "__main__":
    if sys.argv[1] == "select":
        Path(sys.argv[3]).write_text(
            json.dumps(select(Path(sys.argv[2])), indent=2) + "\n"
        )
    else:
        run(Path(sys.argv[2]))
