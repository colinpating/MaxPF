"""Use every pre-2013 replay, with each QB's whole career outside the projection fit."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from chain import LG, W, panel, predict
from mature_scale import earlier
from qb_adjust import recipes
from score import calibration, history, value


def rebuild(folder):
    b, g, s = panel(folder)
    d = b[b.t <= 2011].copy()
    d["fold"] = pd.util.hash_pandas_object(d.player_id, index=False) % 5
    d["key"] = d.player_id + ":" + d.t.astype(str)
    chunks = []
    for _, a in d.groupby("fold"):
        q = predict(a.assign(player_id=a.key, t=2013), g, 2013, 5, exclude=a.player_id)
        q = q.drop(columns=["t", "pos"]).rename(columns={"player_id": "key"})
        chunks.append(
            q.merge(
                a[["key", "player_id", "t", "fold", "pos"]], on="key", validate="m:1"
            )
        )
    pred = pd.concat(chunks)
    rows = {}
    for lg in LG:
        tr = pred[(pred.lg == lg) & (pred.t + pred.h < 2013)].copy()
        truth = earlier(folder, lg)
        k, beta = calibration(lg, truth, s, history(folder, lg), 2013)
        tr["year"] = tr.t + tr.h
        tr["p"] = value(tr.par, k, beta, tr.pos)
        tr["w"] = W[tr.h - 1]
        tr["v"] = (
            truth.reindex(pd.MultiIndex.from_arrays([tr.player_id, tr.year]))
            .fillna(0)
            .values
        )
        assert tr.year.max() == 2012 and not tr.duplicated(["key", "h"]).any()
        # Independent full-window diagnostic. No outcome after 2012 enters.
        full = tr[(tr.t <= 2007) & (tr.pos == "QB")].copy()
        assert full.groupby("key").size().eq(5).all()
        full["v"] *= full.w
        full["p"] *= full.w
        total = full.groupby("key")[["p", "v"]].sum()
        print(
            lg,
            "complete",
            len(total),
            total.p @ total.v / (total.p @ total.p),
            total.v.sum() / total.p.sum(),
        )
        rows[lg] = tr
    return rows


def choose(rows, mode):
    metrics = []
    for lg, tr in rows.items():
        parts = []
        for i in range(5):
            test = tr[(tr.fold == i) & (tr.pos == "QB")]
            train = tr[tr.fold != i]
            assert not train.player_id.isin(test.player_id).any()
            v = recipes(train)
            cross = {}
            for name, matrix in v.items():
                r = matrix[test.h - 1, np.searchsorted([0.5, 2, 5], test.p)]
                cross[name] = (np.minimum(1, r) if mode == "down" else r) - 1
            q = pd.DataFrame(cross, index=test.index).mul(test.w * test.p, axis=0)
            q["err"] = (test.p - test.v) * test.w
            parts.append(q.groupby(test.key.values).sum())
        a = pd.concat(parts)
        err = a.pop("err").values
        print(lg, len(a), np.sqrt(np.mean(err**2)), np.mean(err))
        metrics.append(
            pd.DataFrame(
                {"x": a.T @ err / (err @ err), "y": (a**2).sum() / (err @ err)}
            )
        )
    loss = sum(metrics) / 2
    loss["strength"] = (-loss.x / loss.y).fillna(0).clip(0, 1)
    loss["mse"] = 1 + 2 * loss.x * loss.strength + loss.y * loss.strength**2
    print(mode, loss.nsmallest(4, "mse"))
    best = loss.mse.idxmin()
    f = float(loss.strength.loc[best])
    rates = {}
    for lg, tr in rows.items():
        m = recipes(tr)[best]
        rates[lg] = (1 + f * ((np.minimum(m, 1) if mode == "down" else m) - 1)).tolist()
    return {"recipe": best, "strength": f, "rates": rates, "mode": mode}


if __name__ == "__main__":
    data = rebuild(Path(sys.argv[1]))
    out = Path(sys.argv[2])
    for mode in ["down", "both"]:
        (out / f"{mode}.json").write_text(
            json.dumps(choose(data, mode), indent=2) + "\n"
        )
