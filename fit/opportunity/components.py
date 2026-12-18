"""Opportunity and conversion regressions. Only preceding seasons label each fit."""

import sys
import json
import numpy as np
import pandas as pd
from build import POS, OUT
from live import ID

# numerator, exposure, minimum and maximum permitted predictions
RATES = {
    "drop": ("drop", "g", 20, 55),
    "rush": ("rush", "g", 12, 45),
    "role": ("routes", "snapdrop", 0, 1),
    "earn": ("snaptargets", "routes", 0, 0.5),
    "share": ("carries", "rush", 0, 0.95),
    "catch": ("receptions", "targets", 0.2, 1),
    "ypt": ("receiving_yards", "targets", 1, 16),
    "ypc": ("rushing_yards", "carries", 1, 10),
    "rtd": ("receiving_tds", "targets", 0, 0.22),
    "ctd": ("rushing_tds", "carries", 0, 0.20),
}
GRID = {
    f"d{i}r{j}f{k}": (d, r, k)
    for i, d in enumerate([0.2, 0.55, 0.9, 0.05])
    for j, r in enumerate([0.015, 0.08, 0.35, 1.5, 6.0])
    for k in [0, 1]
}


def profiles(b):
    full, cut, recent = [pd.read_parquet(OUT / (k + ".parquet")) for k in ("full", "cut", "recent")]

    def look(frame, time):
        x = frame.reindex(pd.MultiIndex.from_arrays([b.player_id, time])).fillna(0)
        x.index = b.index
        return x

    return look(full, b.t + b.h), look(cut, b.t), look(full, b.t - 1), look(full, b.t - 2), look(recent, b.t)


def inputs(b, windows, decay):
    now, past, older, recent = windows
    hist = now + decay * past + decay**2 * older
    age = b.age + b.h
    cap = np.log(301 / b.pick.clip(1, 300)) / 4
    youth = np.exp(-b.exp / 2)
    feats = dict(
        age=age,
        over=(age - 27).clip(lower=0),
        h=b.h,
        cap=cap,
        young=cap * youth,
        youth=youth,
        g=now.g,
        n=np.log1p(hist.g),
        absent=(now.g == 0).astype(float),
    )

    def usage(x):
        return dict(
            ts=x.targets / (x.passes + 40),
            carry=x.carries / (x.rush + 30),
            air=x.receiving_air_yards / (x.air.clip(lower=0) + 450),
            snap=x.routes / (x.snapdrop + 50),
            xp=x.xfp / (x.g + 2),
            rate=x.targets / (x.g + 2),
            runs=x.carries / (x.g + 2),
        )

    main = usage(hist)
    feats.update(main)
    feats.update({"now_" + k: v for k, v in usage(now).items()})
    feats.update({"late_" + k: v for k, v in usage(recent).items()})
    for k in ("ts", "carry", "snap", "xp"):
        feats[k + "2"] = main[k] ** 2
        feats[k + "_h"] = main[k] * (b.h - 1)
        feats[k + "_age"] = main[k] * (age - 27).clip(lower=0)
    x = hist
    feats.update(
        drops=(x["drop"] - 36 * x.g) / (x.g + 4),
        rush=(x.rush - 26 * x.g) / (x.g + 4),
        tpr=(x.snaptargets - 0.17 * x.routes) / (x.routes + 90),
        ypr=(x.snapyards - 1.2 * x.routes) / (x.routes + 90),
        depth=x.receiving_air_yards / (x.targets + 20),
        yac=x.receiving_yards_after_catch / (x.receptions + 20),
        catch=(x.receptions - x.xcatch) / (x.targets + 25),
        catchbase=(x.xcatch - 0.65 * x.targets) / (x.targets + 25),
        ypt=(x.receiving_yards - x.xry) / (x.targets + 30),
        value=(x.xry - 7 * x.targets) / (x.targets + 30),
        rtd=x.xrec / (x.targets + 25),
        ctd=x.xrun / (x.carries + 50),
        rtdgap=(x.receiving_tds - x.xrec) / (x.targets + 35),
        ctdgap=(x.rushing_tds - x.xrun) / (x.carries + 60),
        ypc=(x.rushing_yards - x.xcy) / (x.carries + 50),
        ryoe=x.ryoe.where(b.t >= 2020, 0) / (x.ngatt + 60),
        diff=x.fpgap / (x.g + 6),
        **{k: x[k] / (x["tm" + k] + 12) for k in ("glrush", "rzrush", "glrec", "rzrec")},
    )
    return pd.DataFrame(feats).astype(float)


def subset(cols, kind, full):
    if full:
        return list(cols)
    base = "age over h cap young youth g n absent".split()
    if kind in ("drop", "rush"):
        return ["h", "drops", "rush"]
    if kind in ("role", "share"):
        return (
            base
            + [k for k in cols if k.startswith(("ts", "carry", "snap", "xp", "now_", "late_"))]
            + ["air", "tpr", "ypr", "ypt", "ypc", "ryoe", "diff", "glrush", "rzrush", "rzrec"]
        )
    if kind in ("ypc", "ctd"):
        return base + " carry runs ypc ryoe ctd ctdgap rzrush glrush".split()
    return (
        base
        + " ts air snap xp rate tpr ypr depth yac catch catchbase ypt value rtd rtdgap glrec rzrec".split()
    )


def ridge_many(x, y, w, z, lambdas):
    """Weighted ridge with an unpenalized intercept, all moments from training only."""
    w = w / w.sum()
    u = w @ x
    scale = np.sqrt(w @ ((x - u) ** 2))
    scale[scale < 1e-7] = np.inf
    a = ((x - u) / scale).clip(-6, 6)
    c = ((z - u) / scale).clip(-6, 6)
    shift = w @ a
    a -= shift
    v = w @ y
    gram = (a.T * w) @ a
    rhs = a.T @ (w * (y - v))
    betas = np.array([np.linalg.solve(gram + r * np.eye(len(u)), rhs) for r in lambdas])
    return (c - shift) @ betas.T + v


def predict(b, end, configs):
    labels, *windows = profiles(b)
    result = []
    covered = (labels.g == b.games) & (b.games > 0)
    for decay in sorted({v[0] for v in configs.values()}):
        x = inputs(b, windows, decay)
        assert np.isfinite(x).all().all()
        for dense in (0, 1):
            opt = {k: v[1] for k, v in configs.items() if v[0] == decay and v[2] == dense}
            if not opt:
                continue
            arrays = {k: x[subset(x.columns, k, dense)].values for k in RATES}
            for y in range(2014, end + 1):
                train = (b.t + b.h < y) & covered
                te = (b.t == y).values
                preds = {}
                for k, (num, den, low, high) in RATES.items():
                    ok = (train & (labels[den] > 0)).values
                    f = arrays[k]
                    val = (labels[num][ok] / labels[den][ok]).values
                    weights = (b.w[ok] * labels[den][ok]).values
                    pred = ridge_many(f[ok], val, weights, f[te], list(opt.values()))
                    preds[k] = pred.clip(low, high)
                for i, code in enumerate(opt):
                    z = b.loc[te, ID + ["pos"]].copy()
                    for k in RATES:
                        z[k] = preds[k][:, i]
                    z["targets"] = z["drop"] * z.role * z.earn
                    z["carries"] = z.rush * z.share
                    z["rec"] = z.targets * z.catch
                    z["via_pass"] = z.targets * (0.1 * z.ypt + 6 * z.rtd) + 0.5 * z.rec
                    z["via_run"] = z.carries * (0.1 * z.ypc + 6 * z.ctd)
                    z["model"] = code
                    result.append(z)
    return pd.concat(result, ignore_index=True)


def adaptive(d, b):
    """Select persistence separately by component on preceding forecast errors only."""
    order = sorted(d.model.unique())
    z = d[d.model == order[0]].copy().reset_index(drop=True)
    z["model"] = "adaptive"
    y = pd.read_parquet(OUT / "full.parquet")
    truth = y.reindex(pd.MultiIndex.from_arrays([z.player_id, z.t + z.h])).fillna(0).reset_index(drop=True)
    w = z.merge(b[ID + ["w"]], on=ID, validate="1:1").w
    for name, (num, den, lo, hi) in RATES.items():
        tab = d.pivot(index=ID, columns="model", values=name).reindex(pd.MultiIndex.from_frame(z[ID]))[order]
        x = tab.values
        target = (truth[num] / truth[den].clip(lower=1)).values
        weight = (truth[den] * w).values
        for year in sorted(z.t.unique()):
            old = (z.t + z.h < year).values
            now = (z.t == year).values
            if old.any():
                score = weight[old] @ ((x[old] - target[old, None]) ** 2)
                which = np.argsort(score)[:5]
            else:
                which = np.arange(len(order))
            z.loc[now, name] = x[now][:, which].mean(1)
    z["targets"] = z["drop"] * z.role * z.earn
    z["carries"] = z.rush * z.share
    z["rec"] = z.targets * z.catch
    z["via_pass"] = z.targets * (0.1 * z.ypt + 6 * z.rtd) + 0.5 * z.rec
    z["via_run"] = z.carries * (0.1 * z.ypc + 6 * z.ctd)
    return z


def run(end, selected):
    b = pd.read_parquet(OUT / "panel.parquet")
    for pos in POS:
        opts = GRID if not selected or "adaptive" in selected[pos] else {k: GRID[k] for k in selected[pos]}
        d = predict(b[b.pos == pos].reset_index(drop=True), end, opts)
        if not selected or "adaptive" in selected[pos]:
            d = pd.concat([d, adaptive(d, b)], ignore_index=True)
            if selected:
                d = d[d.model.isin(selected[pos])]
        print(pos, len(d), flush=True)
        d.to_parquet(OUT / f"components_{pos}_{end}.parquet")


if __name__ == "__main__":
    if "--confirm" in sys.argv:
        run(2024, json.loads((OUT / "selected.json").read_text()))
    else:
        run(2019, None)
