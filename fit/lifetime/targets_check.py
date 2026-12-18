"""Complete outcomes, censored prefixes and continuation-labelled validation kept separate."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from chain import LG, W
from production_check import develop, options
from reprice import actual_array, report
from score import calibration, get, history, outcomes, pairs
from vet_cal import matrix, train


def check(folder, lg, chosen):
    truth = outcomes(folder, lg)
    s = pd.read_parquet(folder / "season.parquet")
    hist = history(folder, lg)
    k, b = calibration(lg, truth, s, hist, 2026)
    end = get(folder / "calendar.parquet", lg)
    ids = end[end.h == 1][["player_id", "pos"]]
    final = matrix(end, ids, k, b)
    adjusted = options(train(hist, truth, k, b, 2026), ids.pos, final)[chosen]
    tables = [pd.DataFrame(a, index=ids.player_id) for a in [final, adjusted]]
    rows = []
    for t in range(2013, 2023):
        k, b = calibration(lg, truth, s, hist, t)
        q = hist[hist.t == t]
        d = q[q.h == 1][["player_id", "pos"]].assign(start=t + 1)
        p = matrix(q, d, k, b)
        p = options(train(hist, truth, k, b, t), d.pos, p)[chosen]
        observed = min(2025 - t, 10)
        a = actual_array(d, truth, observed)
        for h in [3, 4, 5, 10]:
            d["c" + str(h)] = p[:, :h] @ W[:h]
        d["prefix"] = p[:, :observed] @ W[:observed]
        d["real"] = a @ W[:observed]
        for label, table in zip(["proxy", "adjusted"], tables):
            v = table.reindex(d.player_id).fillna(0).values
            d[label] = d.real + v[:, : 10 - observed] @ W[observed:10]
        rows.append(d)
    z = pd.concat(rows, ignore_index=True)
    ref = pd.read_parquet(folder / f"vet_{lg}.parquet").query("2014<=start<=2023")
    np.testing.assert_allclose(z.proxy, ref.y)
    print(lg, chosen)
    d = z.query("start<=2016")
    report("real", d, ["c5", "c3", "c4", "c10"], "real", True)
    pairs(d.assign(y=d.real, old=d.c5, new=d.c10))
    d = z.query("2017<=start<=2020")
    report("prefix6-9", d, ["c5", "prefix"], "real", True)
    for year in [2021, 2022, 2023]:
        d = z[z.start.between(2017, year)]
        print("minimum observed", 2026 - year)
        for target in ["proxy", "adjusted"]:
            report(target, d, ["c5", "c10"], target)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    chosen = develop(folder)
    for lg in LG:
        check(folder, lg, chosen)
