"""Title relation on the exact simulation rows, and paired forward forecast results."""

import json
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from thresholds import SETS, K, om

NAMES = list(SETS)


def interval(loss, years, root=True):
    a = np.unique(years)
    n = len(a)
    count = np.array([(years == t).sum() for t in a])
    total = np.stack([loss[years == t].sum(axis=0) for t in a])
    # Exact multinomial resampling up to five bases. Use a fixed seed for longer series.
    if n <= 5:
        ix = np.array(list(product(range(n), repeat=n)))
        w = np.stack([(ix == i).sum(1) for i in range(n)], axis=1)
    else:
        w = np.random.default_rng(1218).multinomial(n, np.full(n, 1 / n), size=50000)
    return reduce_loss(w @ total / (w @ count)[:, None], root)


def reduce_loss(loss, root=True):
    r = np.sqrt(loss) if root else loss
    return np.quantile(
        r[:, 1:] - r[:, 0:1], [0.025, 0.975], axis=0, method="inverted_cdf"
    ).T


def metric(d, names=NAMES, by="t"):
    e = d[names].values - d[["v"]].values
    loss = e**2
    if "variance" in d:
        loss += d[["variance"]].values
    ci = interval(loss, d[by].values)
    scores = {"n": len(d)}
    for i, name in enumerate(names):
        scores[name] = np.sqrt(loss[:, i].mean())
        scores["bias_" + name] = e[:, i].mean()
        if i:
            scores["lo_" + name], scores["hi_" + name] = ci[i - 1]
    return scores


def direct(lg):
    d = pd.read_csv(K / f"replay_title_odds_{lg}.csv")
    league = "superflex" if lg == "sf" else "1qb"
    cfg = json.loads((K.parent / f"leagues/{league}_levels.json").read_text())
    assert cfg["runs"]["waivers"] and len(d) == 6318
    raw = {p: cfg["title_linear"][p]["est"] for p in om.POS}
    rule = om.RULE[lg][0]
    levels = {k: v[rule] for k, v in SETS.items()}
    levels["raw"] = raw
    d["v"] = 100 * d.d_title
    rates = {}
    for name, lv in levels.items():
        x = (d.pts - d.g * d.pos.map(lv)).clip(lower=0)
        rates[name] = (x @ d.v) / (x @ x)
        d[name] = rates[name] * x
    np.testing.assert_allclose(
        rates["raw"], cfg["title_linear"]["k_per_100"]["est"], rtol=1e-5
    )
    yield dict(league=lg, scope="fit", group="all", **metric(d, list(levels), "season"))
    print(lg, "direct rates", rates)
    for name, lv in levels.items():
        x = (d.pts - d.g * d.pos.map(lv)).clip(lower=0)
        for year in range(2016, 2026):
            keep = d.season < year
            p = x[keep]
            d.loc[d.season == year, name] = (
                x[d.season == year] * (p @ d.loc[keep, "v"]) / (p @ p)
            )
    d = d[d.season >= 2016]
    for pos, g in [("all", d), *d.groupby("pos")]:
        yield dict(
            league=lg, scope="direct", group=pos, **metric(g, list(levels), "season")
        )


def check(out):
    rows = []
    for lg in om.RULE:
        rows.extend(direct(lg))
        for folder in [out, out / "constant"] if lg == "sf" else [out]:
            d = pd.read_parquet(folder / f"vet_{lg}.parquet")
            for start, end, n, rmse in [
                (2016, 2020, 2920, [4.60906, 4.23907]),
                (2021, 2024, 2387, [3.11421, 2.99788]),
            ]:
                x = d[d.t.between(start, end)]
                assert len(x) == n
                if folder == out:
                    np.testing.assert_allclose(
                        metric(x)["live"], rmse[int(lg == "1qb")], atol=1e-5
                    )
                for group, g in [("all", x), *x.groupby("pos"), *x.groupby("t")]:
                    rows.append(
                        dict(
                            league=lg,
                            scope=str(start) + (" fixed" if folder != out else ""),
                            group=group,
                            **metric(g),
                        )
                    )
    a = pd.DataFrame(rows)
    a.to_csv(out / "scores.csv", index=False)
    print(a[a.group == "all"].round(5).to_string(index=False))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
