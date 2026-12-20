"""Counterfactual season price with an independently fitted QB level and payout rate."""

import os, sys, json, pickle
from unittest.mock import patch
from pathlib import Path
from scipy.optimize import least_squares
import pandas as pd
import numpy as np
from trial import HERE, LG, mask, book, decisions, panel, means, W
from relief import om, coeff, fit, grid, Y
from check import evaluate

LOCK = HERE / "threshold.json"


def source(lg, early):
    if early:
        a = pd.concat(
            [
                pd.read_csv(Path(os.environ["OLD"]) / f"{lg}{t}.csv")
                for t in range(2002, 2015)
            ]
        )
    else:
        a = pd.read_csv(
            Path(os.environ["SFBASE" if lg == "sf" else "ONEBASE"]) / f"{lg}_base.csv"
        )
    return a[a.pos.eq("QB")]


def levels(past, bar, k, years):
    assert len(past)
    p, g, y = past.pts.values, past.g.values, past.cash.values

    def residual(x):
        return x[0] * np.maximum(p - x[1] * g, 0) - y

    starts = [
        least_squares(residual, [k * 37, lv], bounds=([0.1, 7.0], [10.0, 23.0]))
        for lv in (12.0, bar, 18.0)
    ]
    rate, r = min(starts, key=lambda x: x.cost).x
    w = past.season.nunique() / (past.season.nunique() + years)
    return bar + (r - bar) * w, k + (rate / 37 - k) * w


def run(stage):
    early = stage == "early"
    rules = (
        [(n, s) for n in (0, 3, 8) for s in (0.125, 0.25, 0.5, 0.75, 1)]
        if early
        else [json.loads(LOCK.read_text())["rule"]]
    )
    jobs = pd.read_parquet(Y / f"roles-{stage}.parquet").set_index(
        ["t", "player_id", "h"]
    )
    with open(Y / f"{stage}.pkl", "rb") as f:
        params = pickle.load(f)
    g = grid(early)
    scores = []
    out = []
    annual = []
    for lg in LG:
        v = panel(stage, lg)
        d = v[mask(v, "starter")].copy().reset_index(drop=True)
        old = book.arr(d, "base")
        prices = np.tile(old, (len(rules), 1, 1))
        history = source(lg, early)
        key = om.RULE[lg][0]
        for t, q in d.groupby("t"):
            x = g[g.t + g.h < t]
            pars = params[lg, t]
            c, cap, k, _, _ = pars
            raw = fit(q, x, 0, key, t, pars, jobs.loc[t], ((c[2:], cap), k))
            full = fit(q, x, 0, key, t, pars, jobs.loc[t])
            ratio = (full @ W) / np.maximum(1.0e-10, raw @ W)
            wt = np.tile(q.weight.values[:, None], (1, 5))
            wt[q.exp.eq(2), 4] = 0
            wt[q.exp.eq(3), 3:] = 0
            for n in sorted({n for n, _ in rules}):
                lv, newk = levels(history[history.season < t], om.LV[key]["QB"], k, n)
                with patch.dict(om.LV[key], QB=lv):
                    alt = fit(q, x, 0, key, t, pars, jobs.loc[t], (coeff(x, key), newk))
                for j, (y, s) in enumerate(rules):
                    if y == n:
                        prices[j, q.index] += (
                            s * (alt - raw) * ratio[:, None] * (1 - wt)
                        )
                if not early:
                    print(lg, t, round(lv, 2), round(newk * 37, 2))
        prices = prices.clip(0)
        if early:
            gain, _, _, b, z, y = book.combine(decisions(d, v, prices))
            scores.append(
                np.array(
                    [
                        means(d, gain),
                        means(d, (z - y[:, None]) ** 2 - (b - y)[:, None] ** 2),
                    ]
                ).T
            )
        else:
            adjusted = prices[0] @ W * 37
            original = old @ W * 37
            for t, q in d.groupby("t"):
                prior = original[q.index].mean()
                alt = adjusted[q.index].mean()
                cash = q.paidcash.mean() * 37
                balance = q.balance.mean() * 37
                annual.append(
                    dict(
                        lg=lg,
                        t=t,
                        n=len(q),
                        old=prior,
                        new=alt,
                        paid=cash,
                        residual=balance,
                        old_bias=prior - cash - balance,
                        new_bias=alt - cash - balance,
                    )
                )
            out.extend(
                evaluate(lg, v, "starter", ["threshold"], None, custom=(d, prices))
            )
    if early:
        gain, mse = np.mean(scores, 0).T
        ok = mse <= 0
        j = min(
            np.flatnonzero(ok) if ok.any() else range(len(rules)),
            key=lambda i: (-gain[i], mse[i]),
        )
        cfg = dict(
            rule=rules[j],
            eligible=bool(ok[j]),
            gain=round(gain[j], 6),
            delta_mse=round(mse[j], 6),
        )
        print(cfg, np.round(np.column_stack([rules, *scores]), 2))
        assert not LOCK.exists() or json.loads(LOCK.read_text())["rule"] == list(
            cfg["rule"]
        )
        LOCK.write_text(json.dumps(cfg, indent=2) + "\n")
    else:
        pd.DataFrame(annual).round(4).to_csv(HERE / "threshold_bases.csv", index=False)
        pd.DataFrame(out).drop(columns=["sample", "h"]).rename(
            columns={"class_lo": "base_lo", "class_hi": "base_hi", "classes": "bases"}
        ).round(6).to_csv(HERE / "threshold.csv", index=False)


if __name__ == "__main__":
    run(sys.argv[1])
