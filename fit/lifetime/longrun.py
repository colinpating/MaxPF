"""Empirical career extension, using realized five and ten only. No board inputs here."""

from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from chain import POS, W, panel
from mature_scale import earlier
from reprice import actual_array
from score import calibration, history
from vet_cal import matrix

WIDTHS = ("pos", "band", "1", "2", "4")
GRID = list(product(WIDTHS, (0, 50, 200, 800), ("raw", "relative")))


def kernel(width, age, other):
    if width == "band":
        return np.searchsorted([23, 26, 29, 32], age) == np.searchsorted(
            [23, 26, 29, 32], other
        )
    return np.exp(-0.5 * ((age - other) / int(width)) ** 2)


def ratio(total, parent, prior=0):
    """Shrink by realized five-season points, retaining signed replay outcomes."""
    a, b = total.T
    out = np.where(
        a > 0, (b + prior * parent) / np.where(a > 0, a + prior, 1.0), parent
    )
    return np.maximum(0.0, out)


def factors(tr, test):
    """All candidates at once. Drop every row for the priced player, including other ages."""
    assert tr[["player_id", "y5", "y10"]].notna().all().all()
    ages = np.arange(60)

    def index(d):
        p = pd.Index(POS).get_indexer(d.pos)
        age = np.floor(d.age.to_numpy()).astype(int)
        assert (p >= 0).all() and ((age >= 16) & (age < 60)).all()
        return p, age

    tp, ta = index(tr)
    p, a = index(test)
    totals = np.zeros((len(POS), 60, 2))
    y = tr[["y5", "y10"]].to_numpy()
    np.add.at(totals, (tp, ta), y)
    row = lambda x: x[["player_id"]].reset_index(drop=True).reset_index()
    same = row(test).merge(row(tr), on="player_id")
    i, j = same.index_x.to_numpy(), same.index_y.to_numpy()

    def remove(pool, w):
        own = np.zeros((len(a), 2))
        np.add.at(own, i, y[j] * np.asarray(w)[:, None])
        return pool - own

    league = ratio(remove(y.sum(0), np.ones(len(j))), 1.0)
    assert (league > 0).all()
    matches = p[i] == tp[j]
    pos = remove(totals.sum(1)[p], matches)
    result = {"league": league}
    for width in WIDTHS:
        if width != "pos":
            smoothed = np.einsum(
                "ab,pbc->pac", kernel(width, ages[:, None], ages), totals
            )
            local = remove(smoothed[p, a], matches * kernel(width, a[i], ta[j]))
        for prior in (0, 50, 200, 800):
            parent = ratio(pos, league, prior)
            raw = parent if width == "pos" else ratio(local, parent, prior)
            result[width, prior, "raw"] = raw
            result[width, prior, "relative"] = raw / league
    return result


def actuals(d, truth):
    assert d.start.max() + 9 <= 2025
    y = actual_array(d, truth, 10)
    for h in (5, 10):
        v = y[:, :h] @ W[:h]
        if f"y{h}" in d:
            np.testing.assert_allclose(d[f"y{h}"], v)
        d[f"y{h}"] = v
    return d


def vets(folder, lg, b, through):
    """Dated Week 14 control forecasts. 2001–05 supply labels only."""
    truth = earlier(folder, lg)
    s = pd.read_parquet(folder / "season.parquet")
    hist = history(folder, lg)
    out = []
    for t in range(2001, through + 1):
        q = b.loc[b.t == t, ["player_id", "age", "pos", "exp"]].copy()
        q["start"] = t + 1
        q["age"] += 1
        if t >= 2006:
            k, beta = calibration(lg, truth, s, hist, t)
            if not beta:
                beta = dict.fromkeys(POS, 0.0)
            h = hist[hist.t == t]
            m = matrix(h, q, k, beta)
            q["v5"] = m[:, :5] @ W[:5]
        out.append(q)
    v = actuals(pd.concat(out, ignore_index=True), truth)
    ref = pd.read_parquet(folder / f"vet_{lg}.parquet")
    check = v[v.start >= 2010].merge(
        ref, on=["player_id", "start", "pos"], validate="1:1"
    )
    assert len(check) == (v.start >= 2010).sum()
    np.testing.assert_allclose(check[["v5", "y5", "y10"]], check[["old", "first", "y"]])
    return v.assign(src="vet")


def dated_panel(folder):
    return panel(Path(folder))[0]
