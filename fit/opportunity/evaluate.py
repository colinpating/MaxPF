"""Produce paired error tables with both year-block and player-block intervals."""

from itertools import product
import numpy as np
import pandas as pd
from build import OUT
from model import values
from live import ID

ARMS = ["live", "solo", "added"]
KEY = ["league", "pos", "t", "player_id"]


def panels(z):
    z = z.copy()
    assert not z.duplicated(["league", *ID]).any()
    m = z[z.h == 1].copy()
    assert np.allclose(m.gamehat * m.rate, m.live)
    rate = m[m.games > 0].copy()
    rate[ARMS] = rate[ARMS].div(rate.gamehat, axis=0)
    rate["truth"] = rate.truth / rate.games
    yield "PAR/g", rate.assign(weight=rate.games)
    yield "PAR", m.assign(weight=1.0)
    v = z.copy()
    v[ARMS] = values(v, v[ARMS].to_numpy())
    v["truth"] = v.title
    for name, d in [("trade", v), ("cumPAR", z)]:
        x = d.copy()
        cols = ARMS + ["truth"]
        x[cols] = x[cols].mul(1.08 ** (1 - x.h), axis=0)
        q = x.groupby(KEY, as_index=False)[cols].sum()
        yield name, q.assign(weight=1.0)


def interval(g, e, w, block):
    f = pd.DataFrame(e**2 * w).assign(n=w.ravel()).groupby(g[block].values).sum().values
    n = len(f)
    if block == "t":
        draws = np.asarray(list(product(range(n), repeat=n)))
        boot = f[draws].sum(1)
    else:
        rng = np.random.default_rng(216)
        boot = np.vstack([f[rng.integers(n, size=(100, n))].sum(1) for _ in range(50)])
    a = np.sqrt(boot[:, :-1] / boot[:, [-1]])
    return np.percentile(a - a[:, [0]], [2.5, 97.5], axis=0)


def scores(d, arms=ARMS, uncertainty=False):
    result = []
    for league, x in d.groupby("league"):
        for pos, grp in [("all", x), *x.groupby("pos")]:
            for year, g in [(0, grp), *grp.groupby("t")]:
                e = g[arms].to_numpy() - g.truth.to_numpy()[:, None]
                w = g.weight.to_numpy()[:, None]
                bias = (e * w).sum(0) / w.sum()
                rmse = np.sqrt((e**2 * w).sum(0) / w.sum())
                row = dict(league=league, pos=pos, base=year, n=len(g))
                for j, k in enumerate(arms):
                    row[k] = rmse[j]
                    row[k + "_bias"] = bias[j]
                if year == 0 and uncertainty:
                    for block in ["t", "player_id"]:
                        low, hi = interval(g, e, w, block)
                        for j, k in enumerate(arms):
                            row[k + "_" + block + "_lo"] = low[j]
                            row[k + "_" + block + "_hi"] = hi[j]
                result.append(row)
    return pd.DataFrame(result)


def summary(z, uncertainty=False):
    return pd.concat(
        [scores(d, uncertainty=uncertainty).assign(metric=label) for label, d in panels(z)], ignore_index=True
    )


def compact(tab):
    t = tab[tab.base == 0].copy()
    for arm in ARMS[1:]:
        wins = tab[(tab.base != 0) & (tab[arm] < tab.live)].groupby(["league", "pos", "metric"]).size()
        t[arm + "_wins"] = (
            wins.reindex(pd.MultiIndex.from_frame(t[["league", "pos", "metric"]])).fillna(0).to_numpy(int)
        )
    return t


def run():
    z = pd.read_parquet(OUT / "pred.parquet")
    roll = pd.read_parquet(OUT / "pred_rolling.parquet")
    assert np.allclose(z.solo / z.gamehat, roll.solo / roll.gamehat)
    dated = pd.read_parquet(OUT / "pred_dated.parquet")
    confirm = z[z.t >= 2021]
    for name, group in [
        ("primary", confirm),
        ("established", confirm[confirm.exp >= 2]),
        ("rolling", roll[roll.t >= 2021]),
        ("dated", dated[dated.t >= 2021]),
        ("full", z[z.t <= 2020]),
    ]:
        t = summary(group, name == "primary")
        t.to_csv(OUT / (name + ".csv"), index=False)
        if name == "primary":
            p = compact(t)
            p.to_csv(OUT / "combined.csv", index=False)
            print(
                p[
                    [
                        "league",
                        "pos",
                        "metric",
                        "n",
                        "live",
                        "solo",
                        "added",
                        "live_bias",
                        "solo_bias",
                        "added_bias",
                        "solo_wins",
                        "added_wins",
                    ]
                ]
                .round(4)
                .to_string(index=False)
            )
    horizon = []
    for h, g in confirm.groupby("h"):
        for label, d in panels(g.assign(h=1)):
            if label != "cumPAR":
                horizon.append(scores(d).assign(metric=label, horizon=h))
    pd.concat(horizon).to_csv(OUT / "horizons.csv", index=False)


if __name__ == "__main__":
    run()
