"""Scale early annual price sums to real ten-season outcomes, then compare matched forecasts."""

from itertools import product
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from chain import LG, W
from score import outcomes, calibration, history, get, actual, boot, bands
from vet_cal import matrix
from reprice import actual_array

H = [3, 4, 5]
X = [f"v{i}" for i in H]
PRICE = [f"p{i}" for i in H]


def scale(train, test, exclude=False, penalty=None):
    """Least squares through zero. Optionally drop a player's entire history or pool position estimates."""
    assert train.start.max() < test.start.min()
    x = train[X].to_numpy()
    xy = x * train.y10.to_numpy()[:, None]
    xx = x * x

    def sums(a, group=False):
        if group:
            acc = pd.DataFrame(a).groupby(train.pos.to_numpy()).sum().reindex(test.pos).to_numpy()
        else:
            acc = a.sum(0)
        if exclude:
            own = pd.DataFrame(a).groupby(train.player_id.to_numpy()).sum()
            acc = acc - own.reindex(test.player_id, fill_value=0).to_numpy()
        return acc

    base = sums(xy) / sums(xx)
    if penalty is not None:
        # penalty is a multiple of the per-position mean energy at each horizon.
        ridge = penalty * sums(xx) / 4
        base = (sums(xy, True) + ridge * base) / (sums(xx, True) + ridge)
    assert np.isfinite(base).all()
    return np.maximum(0, base)


def price(d, factor):
    q = d.copy()
    q[PRICE] = q[X].to_numpy() * factor
    return q


def data(folder, lg):
    hist = history(folder, lg)
    s = pd.read_parquet(folder / "season.parquet")
    truth = outcomes(folder, lg)
    rows = []
    for t in range(2009, 2016):
        q = hist[hist.t == t]
        d = q[q.h == 1][["player_id", "pos"]].assign(start=t + 1)
        p = matrix(q, d, *calibration(lg, truth, s, hist, t))
        for h in H:
            d["v" + str(h)] = p[:, :h] @ W[:h]
        d["y10"] = actual_array(d, truth, 10) @ W[:10]
        rows.append(d)
    z = pd.concat(rows, ignore_index=True)
    ref = pd.read_parquet(folder / f"vet_{lg}.parquet").query("start<=2016")
    np.testing.assert_allclose(z[["v5", "y10"]], ref[["old", "y"]])
    assert z.start.max() + 9 <= 2025
    return z[z.start <= 2013].copy(), z[z.start > 2013].copy()


def truncate(folder, lg, dev, last):
    """For the dated check ONLY. Complete unfinished historical training targets at their last known state."""
    truth = outcomes(folder, lg)
    truth = truth[truth.index.get_level_values(1) <= last]
    k, b = calibration(lg, truth, pd.read_parquet(folder / "season.parquet"), history(folder, lg), last + 1)
    end = get(folder / f"end{last}.parquet", lg)
    return dev.assign(y10=actual(dev, truth, last, end, k, b) @ W[:10])


def stats(d):
    e = d[PRICE].to_numpy() - d.y10.to_numpy()[:, None]
    variance = d.var_y.to_numpy()[:, None] if "var_y" in d else 0
    return e**2 + variance, e


def exact(loss, groups, rmse=True, weights=None):
    """Paired resampling. Enumerate all n**n equally probable draws of n whole years."""
    n = len(np.unique(groups))
    assert 1 < n <= 6
    if weights is None:
        weights = np.ones(len(groups))
    ix = [np.flatnonzero(groups == t) for t in np.unique(groups)]
    v = np.array([weights[i] @ loss[i] for i in ix])
    size = np.array([weights[i].sum() for i in ix])
    take = np.array(list(product(range(n), repeat=n)))
    s = v[take].sum(1) / size[take].sum(1)[:, None]
    if rmse:
        s = np.sqrt(s)
    return np.percentile(s[:, :2] - s[:, 2:], [2.5, 97.5], axis=0, method="inverted_cdf").T


def report(name, d, detail=False, weights=None):
    loss, e = stats(d)
    ci = exact(loss, d.start.values, weights=weights)
    print(
        name,
        len(d),
        "RMSE",
        np.sqrt(np.average(loss, axis=0, weights=weights)).round(5),
        "bias",
        np.average(e, axis=0, weights=weights).round(4),
        "CI",
        ci.flatten().round(5),
    )
    if detail:
        if "draft_round" in d:
            print("players", boot(loss[:, [2, 0, 1]], bands(d), True).ravel())
        for key in ["pos", "start"]:
            for k, i in d.groupby(key).indices.items():
                print(k, len(i), np.sqrt(loss[i].mean(0)).round(4), e[i].mean(0).round(4))


def refit(train, test, exclude):
    """Paired year bootstrap allowing the fitted factors to vary as well as test composition."""
    rng = np.random.default_rng(1812)
    a, b = train.start.unique(), test.start.unique()
    mass = rng.multinomial(len(a), np.ones(len(a)) / len(a), 10000)
    count = rng.multinomial(len(b), np.ones(len(b)) / len(b), 10000)
    out = np.zeros((len(count), 3))
    for m in np.unique(mass, axis=0):
        tr = pd.concat([train[train.start == t] for t, n in zip(a, m) for _ in range(n)], ignore_index=True)
        loss, _ = stats(price(test, scale(tr, test, exclude)))
        j = (mass == m).all(axis=1)
        sums = np.array([loss[test.start == t].sum(0) for t in b])
        size = np.array([(test.start == t).sum() for t in b])
        out[j] = np.sqrt((count[j] @ sums) / (count[j] @ size)[:, None])
    print("refit 95", np.percentile(out[:, :2] - out[:, 2:], [2.5, 97.5], axis=0).T.ravel().round(5))


def run(folder, lg):
    tr, te = data(folder, lg)
    print(lg, len(tr), "scale", scale(tr, te).round(6))
    report("original", price(te, 1))
    report("common", price(te, scale(tr, te)))
    report("primary", price(te, scale(tr, te, True)), True)
    refit(tr, te, True)
    for penalty in [0, 1]:
        report(f"position {penalty}", price(te, scale(tr, te, True, penalty)))
    dates = []
    for t, g in te.groupby("start"):
        # 2013 base knows outcomes through 2012. No start in 2013 can contribute a real label yet.
        last = t - 2
        fit = truncate(folder, lg, tr[tr.start <= last], last)
        dates.append(price(g, scale(fit, g, True)))
    report("dated", pd.concat(dates), True)


if __name__ == "__main__":
    for lg in LG:
        run(Path(sys.argv[1]), lg)
