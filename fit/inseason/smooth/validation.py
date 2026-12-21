"""Freeze calendar, cohort and incumbent inputs before scoring the alternatives."""

import numpy as np
import pandas as pd

from fit.inseason.folds import logloss
from fit.inseason.prices import book
from fit.inseason.smooth.clocks import blended
from fit.inseason.smooth.forecast import (
    BASES,
    OUT,
    PLUS,
    ROLES,
    WORK,
    S,
    intervene,
    om,
    path,
    price,
    read,
    starter,
    state,
    with_off,
)
from fit.inseason.smooth.train import annual, lookup

KEY = ["player_id", "t", "w"]


def exact_qb(lg):
    f = pd.read_parquet(WORK / "forecasts.parquet").rename(columns={"week": "w"})
    f = (
        f[f.young & f.t.between(2020, 2024)]
        .sort_values(KEY + ["h"])
        .reset_index(drop=True)
    )
    z = with_off(
        pd.concat([read(w).query('pos=="QB" and 2020<=t<=2024') for w in range(19)])
    )
    z = f[f.h == 1][KEY].merge(z, on=KEY, validate="1:1")
    assert len(f) == len(z) * 5
    out = (
        f[KEY + ["h", "finish", "games_y", "truth_" + lg]]
        .rename(columns={"truth_" + lg: "par_y"})
        .copy()
    )
    out["pos"] = "QB"
    for mode in BASES:
        x = (
            f[["play", "frac", "hit" + lg, "margin" + lg]].values
            if mode == "live"
            else state(z, lg, mode).reshape(-1, 4)
        )
        p, r, h, m = x.T
        if mode in ROLES:
            k = ROLES[mode]
            out[k + "surv"] = np.where(f.medical, p, f.new_surv)
            out[k + "games"] = np.where(f.medical, p * (1 + 16 * r), f.new_games)
            out[k + "par"] = out[k + "games"] * h * m
        a, b = starter.exposure(p, r, f.retained.where(f.old_flag).values)
        out[mode + "surv"] = a
        out[mode + "games"] = a * (1 + 16 * b)
        out[mode + "par"] = out[mode + "games"] * h * m
    return out[out.finish <= 2025]


def panel(lg):
    for w in range(18):
        z = pd.read_parquet(S / f"z-{lg}-{w}.parquet")
        keep = z.t.between(2020, 2024).values
        z = z[keep].reset_index(drop=True)
        raw = dict(np.load(S / f"x-{lg}-{w}.npz"))
        xs = {m: intervene(z, x[keep], m, w, w) for m, x in raw.items()}
        for a, key in ROLES.items():
            xs[key] = intervene(z, raw[a][keep], key, w, w)
        yield z, xs


def vintage_prior(z, lg):
    b = book(lg)
    p = b[b.linked.eq(True)].set_index(["player_id", "t"])
    p = p.reindex(pd.MultiIndex.from_frame(z[["player_id", "t"]]))
    for j in range(5):
        z[f"p{j + 1}"] = p[f"p{j}"].where(p.exp + 1 + j < 7).values
    return z


def held(lg):
    rows = []
    legs = []
    for z, xs in panel(lg):
        w = int(z.w.iloc[0])
        f = annual(z)
        label = lookup(f, f.finish)
        r = om.RULE[lg][0]
        out = f[KEY + ["pos", "h", "finish"]].copy()
        out["games_y"] = label.g
        out["par_y"] = (label[r] - label.g * f.pos.map(om.LV[r])).clip(lower=0)
        for key, x in xs.items():
            p, b, h, m = x.reshape(-1, 4).T
            out[key + "surv"] = p
            out[key + "games"] = p * (1 + 16 * b)
            out[key + "par"] = out[key + "games"] * h * m
        rows.append(out[out.finish <= 2025])
        if 1 <= w <= 16:
            z = vintage_prior(z, lg)
            z["standard"] = path(z, w, False)
            z["progress"] = path(z, w, True)
            legs.append((z, xs))
    d = pd.concat([z for z, _ in legs], ignore_index=True)
    for key in legs[0][1]:
        x = np.vstack([xs[key] for _, xs in legs])
        v = np.empty((len(d), 5))
        for ix in d.groupby("t").indices.values():
            v[ix] = price(d.iloc[ix], x[ix], lg, 14, dated=True)
        d[key] = blended(
            d, v, d.progress.values if key in ("stack", "full") else d.standard.values
        )
        if key in PLUS:
            d[PLUS[key]] = blended(d, v, d.progress.values)
    d.to_parquet(S / f"dated-{lg}.parquet")
    return pd.concat(rows, ignore_index=True)


def scores(d, lg, cohort):
    n = d.groupby(["player_id", "finish"]).t.transform("size")
    w = 1 / n
    w /= w.sum()
    any_game = d.games_y.gt(0).astype(float)
    for m in [*BASES, *ROLES.values()]:
        p = d[m + "surv"]
        eg = d[m + "games"] - d.games_y
        ep = d[m + "par"] - d.par_y
        yield {
            "lg": lg,
            "group": cohort,
            "method": m,
            "rows": len(d),
            "ids": d.player_id.nunique(),
            "outcomes": d.groupby(["player_id", "finish"]).ngroups,
            "mae": w @ abs(eg),
            "games_bias": w @ eg,
            "rmse": np.sqrt(w @ (ep**2)),
            "par_bias": w @ ep,
            "log": w @ logloss(any_game, p),
            "brier": w @ ((p - any_game) ** 2),
        }


if __name__ == "__main__":
    rows = []
    for lg in om.RULE:
        d = held(lg)
        for name, g in [
            ("all", d),
            ("W1", d[d.w == 1]),
            ("W4", d[d.w == 4]),
            ("early", d[d.w <= 4]),
            ("late", d[d.w >= 14]),
            *d.groupby("pos"),
            ("primary", exact_qb(lg)),
        ]:
            rows.extend(scores(g, lg, name))
        print(lg, rows[-8], flush=True)
    pd.DataFrame(rows).to_csv(OUT / "annual.csv", index=False, float_format="%.6f")
