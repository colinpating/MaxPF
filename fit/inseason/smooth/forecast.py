"""Freeze a player's evidence on both sides of each observed weekly step."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator

from fit.inseason import model
from fit.inseason.all_clock import SPEC, D, K, priors, units
from fit.inseason.baseline import WORK
from fit.inseason.smooth.calibration import vintage
from fit.inseason.smooth.choose import (
    ROOT,
    S,
    levels,
    live,
    om,
    predict,
    read,
    with_off,
)
from fit.ktc.career_model import extend
from fit.ktc.credibility import _progress, weekly_weight
from fit.ktc.te_evidence import fade
from fit.young_qb import starter

OUT = Path(__file__).parent
CHOICE = json.loads((OUT / "selection.json").read_text())
BASES = ["live", "A", "B", "AB", "K"]
PLUS = {"live": "C", "AB": "ABC", "K": "KC"}
ROLES = {"live": "jobs", "AB": "stack", "K": "full"}
PRIOR = [f"p{j}" for j in range(1, 6)]


def selected(z, lg, mode):
    if mode == "live":
        return predict(z, lg, "live")
    tags = pd.Series(
        [CHOICE[str(max(2020, t))][pos][mode] for t, pos in zip(z.t, z.pos)]
    )
    out = np.empty((len(z), 5, 4))
    for tag, i in tags.groupby(tags).indices.items():
        out[i] = predict(z.iloc[i], lg, tag)
    return out


def state(d, lg, mode, back=False):
    if mode == "K":
        from fit.inseason.smooth.kernel import surface

        return surface(d, lg, CHOICE)
    if mode in ["A", "AB"]:
        d = levels(d)
    elif back:
        d = levels(d, (d.w - 1).clip(lower=0).values)
    return selected(d, lg, mode)


@lru_cache
def roles():
    rows = []
    for t in range(2015, 2027):
        if t == 2025:
            hist = model.history()
            q = hist[hist.t == t].copy()
            q[["return0" + s for s in model.PARTS]] = model.predict(
                q, model.learn(hist, 2025, "return", 0)
            )
        else:
            q = pd.read_parquet(WORK / f"pred{t}.parquet")
        rows.append(
            q[
                [
                    "player_id",
                    "t",
                    "week",
                    "h",
                    "medical",
                    "return0survive",
                    "return0conditional",
                ]
            ]
        )
    return pd.concat(rows).set_index(["player_id", "t", "week", "h"])


@lru_cache
def legacy(w, e):
    rows = []
    for t in range(2015, 2027 if e <= 14 else 2026):
        f = f"job{t}_{w}" if e == 14 else f"job{t}_{e}_{w}"
        rows.append(pd.read_parquet(ROOT / (f + ".parquet")))
    d = pd.concat(rows)
    return d.retained.where(~d.medical).set_axis(
        pd.MultiIndex.from_frame(d[["player_id", "t", "h"]])
    )


def intervene(d, x, method, clock, evidence):
    a = x.copy()
    mask = (d.pos == "QB") & d.exp.between(0, 2)
    if not mask.any():
        return a
    z = (
        d[mask]
        .loc[d[mask].index.repeat(5), ["player_id", "t"]]
        .assign(h=np.tile(np.arange(1, 6), mask.sum()))
    )
    u = a[mask].reshape(-1, 4)
    if method in ROLES.values():
        pred = roles().reindex(
            pd.MultiIndex.from_frame(
                z.assign(week=evidence)[["player_id", "t", "week", "h"]]
            )
        )
        ok = pred.medical.eq(False).values
        u[ok, :2] = pred.loc[ok, ["return0survive", "return0conditional"]].values
    elif clock >= 14:
        target = legacy(clock, evidence).reindex(pd.MultiIndex.from_frame(z)).values
        u[:, 0], u[:, 1] = starter.exposure(u[:, 0], u[:, 1], target)
    a[mask] = u.reshape(-1, 5, 4)
    return a


@lru_cache
def curve(pos):
    x, y = _progress()[pos]
    return PchipInterpolator(x, y)


def progress_weight(pos, games, elapsed):
    # A smoothed positive part. Equals max(14,elapsed) outside [13,15].
    u = np.asarray(elapsed, dtype=float)
    time = np.where(u < 13, 14, np.where(u > 15, u, 14 + (u - 13) ** 2 / 4))
    a, b = np.exp(SPEC["coefficients"][pos][:2])
    rate = a * np.asarray(games) / 16 + b * time / 17
    return 1 - curve(pos)(np.clip(u, 0, 14)) * rate / (1 + rate)


def path(z, clock, evidence):
    progress = (
        (z.slates + z.off).clip(upper=17).astype(int)
        if evidence
        else pd.Series(clock, index=z.index)
    )
    w = np.zeros(len(z))
    for cut, ix in progress.groupby(progress).indices.items():
        d = z.iloc[ix]
        a = weekly_weight(d.pos, d.career, d.exp, int(cut), SPEC)
        if evidence:
            for pos in om.POS:
                young = (d.exp.eq(0) & d.pos.eq(pos)).values
                a[young] = progress_weight(pos, d.career.values[young], cut)
        te = d.units.notna().values
        if te.any() and (cut or evidence):
            a[te] = fade(
                a[te],
                d.draft_pick.values[te],
                d.units.values[te],
                int(cut),
                d.exp.values[te],
            )
        w[ix] = a
    return w


@lru_cache
def config(lg):
    return json.loads((K / "adjacent.json").read_text())[lg]


def price(z, x, lg, clock, dated=False):
    """Annual career-adjusted NFL units. Same calibration for all paired methods."""
    cfg = config(lg)
    p = live(clock)
    k = float(p[lg + "k"])
    beta = z.pos.map(dict(zip(om.POS, p[lg + "beta"]))).values
    if dated:
        assert z.t.nunique() == 1
        k, b, cfg = vintage(lg)[int(z.t.iloc[0])]
        beta = z.pos.map(b).values
    play, frac, hit, margin = x.transpose(2, 0, 1)
    par = play * (1 + 16 * frac) * hit * margin
    v = k * par
    v *= 1 + beta[:, None] * np.maximum(0, 1 - v / 2)
    m = margin[:, -1].clip(0.25, 24)
    row = z[["pos", "player_id"]].assign(
        age=z.age + 1,
        k=k,
        beta=beta,
        live=v @ (D / 37),
        survival=play[:, -1],
        games_if_active=1 + 16 * frac[:, -1],
        margin=m,
        hit=hit[:, -1] * margin[:, -1] / m,
        par=par[:, -1],
    )
    if "excluded" in cfg:
        row["excess"] = row.player_id.map(cfg["excluded"]).fillna(cfg["excess"])
    return v * extend(row, cfg)[0][:, None]


def attach(q, lg):
    z = q.merge(priors(lg), on=["t", "player_id"], how="left", validate="1:1")
    z = z[(z.g + z.prev >= 4) | z.draft_pick.notna()].reset_index(drop=True)
    z["units"] = np.nan
    if z.w.iat[0] > 0:
        cached = snapshots()
        z["units"] = cached.reindex(
            pd.MultiIndex.from_frame(z[["t", "player_id", "w"]])
        ).values
    else:
        for t, g in z[z.pos.eq("TE")].groupby("t"):
            z.loc[g.index, "units"] = g.player_id.map(units(t, 0))
    return z


@lru_cache
def snapshots():
    q = pd.read_parquet(ROOT / "adjacent.parquet")
    return (
        q[(q.w == q.through) & (q.lg == "sf")].set_index(["t", "player_id", "w"]).units
    )


def run():
    for w in range(18):
        print("predict", w, flush=True)
        q = read(w)
        q = with_off(q[q.t >= 2015])
        for lg in om.RULE:
            z = attach(q, lg)
            # All positions and years for the weekly sensitivity.
            x = {mode: state(z, lg, mode) for mode in BASES}
            np.savez(S / f"x-{lg}-{w}.npz", **x)
            z.to_parquet(S / f"z-{lg}-{w}.parquet")
            if w:
                b = state(z, lg, "B", True)
                np.save(S / f"b-{lg}-{w}.npy", b)


if __name__ == "__main__":
    run()
