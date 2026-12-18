"""Rolling levels, model refit and correction. Test the 2016–25 seasons directly as well."""

import os
import sys
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from compare import OUT, compare, fit, om
from forward import K, W, discount, values
from origin import estimators, replay_rows


def history(folder):
    data = {lg: pd.read_csv(OUT / f"{lg}_base.csv") for lg in om.RULE}
    prior = os.environ.get("OLD_PAYOUT")
    old = (
        {lg: pd.read_csv(Path(prior) / f"{lg}_base.csv") for lg in om.RULE}
        if prior
        else data
    )
    start = {
        r: replay_rows(folder, name)
        for r, name in [("50", "old1qb"), ("125", "now125"), ("100", "now100")]
    }
    fit_points = estimators()["fit_points"]
    for t in range(2016, 2026):
        live = {r: fit_points(x[x.season < t], "d_started") for r, x in start.items()}
        result = {"live": live}
        for n, col in [("raw", "first"), ("pay", "payout")] + (
            [("clean", "payout")] if prior else []
        ):
            lv = {}
            for lg, x in (data if n == "clean" else old).items():
                d = fit(x[x.season < t], col)
                lv[om.RULE[lg][0]] = {p: d[p] for p in om.POS}
            lv["100"] = dict(lv["125"], TE=(2 * lv["125"]["TE"] + lv["50"]["TE"]) / 3)
            result[n] = lv
        yield t, result


def predict(table, b, x, v, t, lg):
    r = om.RULE[lg][0]
    keep = x.season.between(2015, t - 1)
    u = x[keep]
    par = (u[r] - u.g * u.pos.map(table[r])).clip(lower=0).values
    y = values(v, u.player_id, u.season)
    k = par @ y / (par @ par)
    rows = []
    with patch.object(om, "LV", table):
        for base in range(2014, t + 1):
            f = om.project(b, lg, base)
            z = b.loc[b.t == base, ["player_id", "pos", "t", "h"]].copy()
            z["season"] = z.t + z.h
            z["v"] = values(v, z.player_id, z.season)
            z["par"] = f.values[f.index.get_indexer(z.player_id), z.h.values - 1]
            rows.append(z)
    past = pd.concat(rows[:-1])
    adj = discount(past[past.season < t], "par", k)
    z = rows[-1]
    f = z.par * k
    return f * (1 + z.pos.map(adj) * (1 - f / 2).clip(lower=0)) * W[z.h - 1]


def run(folder):
    cur = pd.read_csv(K / "current/dynasty_title.csv")
    b, s = om.panel(14, cur)
    x = s.reset_index()
    frames = {lg: pd.read_csv(OUT / f"{lg}_base.csv") for lg in om.RULE}
    preds = {lg: [] for lg in om.RULE}
    for t, tables in history(folder):
        for lg, d in frames.items():
            d["v"] = 100 * d.payout
            v = d.set_index(["pid", "season"]).v
            z = b.loc[b.t == t, ["player_id", "pos", "t", "h"]].copy()
            z["v"] = values(v, z.player_id, z.t + z.h) * W[z.h - 1]
            for n, levels in tables.items():
                p = (d.pts - d.g * d.pos.map(levels[om.RULE[lg][0]])).clip(lower=0)
                train = d.season < t
                u = p[train]
                d.loc[d.season == t, n] = (
                    p[d.season == t] * (u @ d.loc[train, "v"]) / (u @ u)
                )
                if t < 2025:
                    z[n] = predict(levels, b, x, v, t, lg)
            preds[lg].append(z)
            print(lg, t, flush=True)
    results = []
    for lg, d in frames.items():
        results.append(compare(d[d.season >= 2016], lg, "direct all"))
        z = (
            pd.concat(preds[lg][:-1])
            .groupby(["t", "player_id", "pos"], as_index=False)[["v", *tables]]
            .sum()
        )
        for lo, hi in [(2016, 2020), (2021, 2024)]:
            results.append(compare(z[z.t.between(lo, hi)], lg, str(lo) + " all", "t"))
    pd.DataFrame(results).to_csv(OUT / "dated.csv", index=False)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
