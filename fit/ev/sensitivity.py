"""Audit the prequential winner without changing selection using the evaluation book."""

import json
import numpy as np
import pandas as pd
from tempfile import TemporaryDirectory
from pathlib import Path

from fit.ev.optimize import (
    TMP,
    OUT,
    fit,
    matrix,
    change,
    SCALE,
    PEN,
    LIMIT,
    ROLE,
    PAR,
    FEATURES,
)
from fit.ev.runtime import MODEL, predict
from fit.ev.evaluate import inputs, book, test
from fit.rb_efficiency.scoring import price


def main():
    a = pd.read_parquet(TMP / "input.parquet")
    pred = pd.read_parquet(TMP / "selected.parquet")
    metrics = []
    pieces = []
    prepared = {m: matrix(a, m) for m in pred["mode"].unique()}
    for (t, w, h), g in pred.groupby(["t", "week", "h"]):
        r = g.iloc[0]
        b, grid, y, dollars = fit(a, prepared[r["mode"]], h, t, w)
        i = PEN.index(r.pen)
        for label, strength in [
            ("none", 0),
            ("sixty", 0.6),
            ("full", 1),
            ("selected", r.strength),
        ]:
            z = change(grid[:, :, i], [np.log(r.k), strength, r.rush, r.rec])
            q = (b[i] + z.sum(1)).clip(0, LIMIT)
            u = g.copy()
            for j, k in enumerate(ROLE):
                u[k + "1"] = q[:, j]
                if label == "selected":
                    np.testing.assert_allclose(q[:, j], g[k + "1"], atol=1e-10)
            for j, k in enumerate(PAR):
                u[k + "Delta"] = ((q - b[i]) @ dollars)[:, j]
            pieces.append(u.assign(method=label))
    decomposed = pd.concat(pieces)
    for label, f in decomposed.groupby("method"):
        rows = f.dropna(subset=["carryTruth"])
        row = dict(method=label)
        for k in ROLE:
            row[k] = np.sqrt(np.mean((rows[k + "1"] - rows[k + "Truth"]) ** 2))
        for lg in PAR:
            with TemporaryDirectory() as tmp:
                v = price(lg, f, Path(tmp))
                v["E"] = v["shift"]
                v["endE"] = 2 * (v.blend - v.earned - v.balance * 37)
                v["base"] = v.earned + v.balance * 37
                g = v[v.anchor]
                row[lg + "RMSE"] = np.sqrt(((g.new - g.blend) ** 2).mean())
                for key, q in [("mature", v[v.t <= 2019]), ("common", v[v.t >= 2021])]:
                    q = q.reset_index(drop=True)
                    result = test(q, book(q), lg, "", "E")
                    for field in ["gain", "market", "min2", "lo", "hi", "earned"]:
                        row[lg + key + field] = result[field]
        metrics.append(row)
    pd.DataFrame(metrics).to_csv(OUT / "strength.csv", index=False, float_format="%.7f")
    cfg = json.loads(MODEL.read_text())
    current = a[a.t.eq(2026)].copy()
    original = predict(current, cfg)
    # Counterfactual check at fixed deployment. Routes link YPT to TPRR.
    for k in ["hybrid", "contact", "success", "explosive", "ypt", "yprr", "tprr"]:
        plus = current.copy()
        plus[k] += 0.1
        assert np.min(predict(plus, cfg) - original) > -1.0e-9
    # Decompose before the blend / dollar conversion and the final zero floor.
    n, y, _ = matrix(current, "before_contact")
    for i, p in enumerate(current.player_id):
        if p in cfg["prior"]:
            cnt, dev = cfg["prior"][p]
            n[i] += np.array(cnt) * 0.5
            y[i] += np.array(dev) * 0.5
    from fit.rb_efficiency.workload import controls

    x = np.c_[np.ones(len(n)), controls(current)]
    amounts = []
    for h, rule in enumerate(cfg["model"], 1):
        d = np.zeros((len(n), len(FEATURES), 3))
        for k, coef, slope in rule["parts"]:
            z = (y - n * (x[:, :-4] @ coef)) / (k + n)
            d += z[:, :, None] * slope
        for j, lg in enumerate(PAR):
            par = (d @ rule["prices"])[:, :, j]
            u = pd.DataFrame(
                par, columns=["situation" if k == "ypc" else k for k in FEATURES]
            )
            u["clipping"] = original[:, h - 1, j] - par.sum(1)
            u["total"] = original[:, h - 1, j]
            amounts.append(u.assign(name=current.name.values, league=lg, h=h))
    pd.concat(amounts).to_csv(OUT / "drivers.csv", index=False, float_format="%.5f")


if __name__ == "__main__":
    main()
