"""Dated diagnosis and research-only change to the prospect weight."""

import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from book import SEED, B, E, arr, load, prices
from labels import POS, REASONS, T

HOME = Path(__file__).resolve().parent
FIT = HOME.parent
K = FIT / "ktc"
sys.path.insert(0, str(K))
from credibility import weekly_weight

SPEC = json.loads((FIT / "blend/frozen.json").read_text())["winner"]
LEAGUES = ["sf", "1qb"]


@lru_cache
def weekly():
    return pd.read_parquet(T / "weeks.parquet")


def attach(d, week=14, variant="main"):
    """Only last season for sophomores, plus evidence through the specified week."""
    w = weekly()
    w = w[w.season.between(d.entry.min(), d.t.max())].copy()
    if variant == "active":
        w.loc[(w.reason == "blocked") & ~(w.played | w.status.eq("ACT")), "reason"] = (
            "unknown"
        )
    elif variant == "strict":
        w.loc[
            w.question | ((w.reason == "blocked") & (~w.played | w.offense_pct.isna())),
            "reason",
        ] = "unknown"
    elif variant == "no_reserve":
        w.loc[w.ir, "reason"] = "unknown"
    elif variant != "main":
        raise ValueError(variant)
    w = w.merge(
        d[["player_id", "pos", "entry", "t"]],
        on=["player_id", "pos"],
        suffixes=("_meta", ""),
    )
    w = w[
        (w.season >= w.entry)
        & ((w.season < w.t) | ((w.season == w.t) & (w.week <= week)))
    ]
    keys = ["player_id", "t"]
    c = (
        w.groupby([*keys, "reason"])
        .size()
        .unstack(fill_value=0)
        .reindex(columns=REASONS, fill_value=0)
    )
    c["active_blocked"] = (
        w[(w.reason == "blocked") & (w.played | w.status.eq("ACT"))]
        .groupby(keys)
        .size()
    )
    out = d.join(c, on=keys)
    out[c.columns] = out[c.columns].fillna(0)
    assert (out[list(REASONS)].sum(axis=1) <= 17 * (d.year - 1) + week).all()
    return out


def panel(stage, lg):
    last = 2015 if stage == "early" else 2025
    if stage == "later":
        assert (HOME / "frozen.json").exists()
    _, v = load(stage)
    v = v[v.lg.eq(lg)]
    y = pd.concat(
        [pd.read_parquet(E / f"peer4-{last}-{p}.parquet") for p in POS],
        ignore_index=True,
    )
    y = y[y.lg.eq(lg)].copy()
    assert y.t.max() < last
    np.testing.assert_allclose(
        y.weight, np.where(y.linked, weekly_weight(y.pos, y.career, y.exp, 14, SPEC), 0)
    )
    y[[f"base{i}" for i in range(5)]] = arr(y, "n") + y.weight.values[:, None] * (
        arr(y, "p") - arr(y, "n")
    )
    picks = pd.read_parquet(E / f"picks4-{stage}.parquet")
    peers = pd.concat(
        [
            v.assign(kind="vet"),
            y.assign(kind="young"),
            picks[picks.lg.eq(lg)].assign(kind="pick"),
        ],
        ignore_index=True,
    )
    assert not peers.duplicated(["player_id", "t"]).any()
    d = y[
        (y.year <= 2) & (y.entry >= (2009 if stage == "early" else 2016))
    ].reset_index(drop=True)
    return attach(d), peers


def slot(pick):
    return np.sqrt(np.log(301 / np.clip(pick, 1, 300)) / np.log(301))


def new_weight(d, settings, week=14):
    """Change only evidence accumulated by players with protected weeks."""
    old = weekly_weight(d.pos, d.career, d.exp, week, SPEC)
    updated = old.copy()
    for pos, (inj, blk, capital, time) in settings.items():
        m = d.pos.eq(pos).to_numpy()
        if not m.any():
            continue
        a = d[m]
        discount = (inj * a.injured.values + blk * a.blocked.values) / (
            17 * (a.year.values - 1) + max(14, week)
        )
        if capital:
            discount *= slot(a.pick.to_numpy())
        g, t = np.exp(SPEC["coefficients"][pos][:2])
        elapsed = a.exp.to_numpy() + min(week, 17) / 17
        clock = t * np.maximum(elapsed, 14 / 17)
        rate = clock + g * a.career.to_numpy() / 16
        slower = rate - discount * (clock if time else rate)
        progress = (1 - old[m]) * (1 + rate) / rate
        updated[m] = np.where(
            discount > 0, 1 - progress * slower / (1 + slower), old[m]
        )
    assert np.all(updated >= old - 1e-12) and np.all(updated <= 1 + 1e-12)
    return updated


def prediction(d, settings):
    z = new_weight(d, settings)
    delta = np.where(d.linked, z - d.weight, 0)
    return arr(d, "base") + delta[:, None] * (arr(d, "p") - arr(d, "n"))


def evidence(g, stage):
    n = np.minimum(2, (2015 if stage == "early" else 2025) - g.t)
    w = prices(g, n)
    # Put the last partial training class on a two-year equivalent scale.
    scale = 37 * (1 + 1 / 1.08) / w.sum(axis=1)
    base = (arr(g, "base") * w).sum(axis=1) * scale
    y = (np.nan_to_num(arr(g, "cash")) * w).sum(axis=1) * scale - base
    h, b, i = g.injured.values / 8, g.blocked.values / 8, g.inactive.values / 8
    total = h + b + i + g.low.values / 8
    cap = np.log(np.clip(g.pick.values, 1, 300) / 100)
    x = np.column_stack(
        [
            cap,
            g.age,
            g.g,
            g.opp,
            g.pg,
            base,
            total,
            g.unknown,
            h,
            b,
            i,
            h * cap,
            b * cap,
        ]
    )
    assert np.isfinite(x).all()
    return x, y


def mechanism(d, stage, lg, variant="main"):
    """Within-class regression, reweight class sufficient statistics together."""
    first = d[(d.year == 1) & (d.entry <= (2014 if stage == "early" else 2023))]
    for pos, g in first.groupby("pos"):
        x, y = evidence(g, stage)
        idx = g.entry.to_numpy()
        classes = np.unique(idx)
        # Remove unpenalized class intercepts before standardizing the controls.
        for cls in classes:
            x[idx == cls] -= x[idx == cls].mean(0)
            y[idx == cls] -= y[idx == cls].mean()
        std = x.std(0)
        std[std < 1e-8] = 1
        x /= std
        cross = np.array([x[idx == c].T @ x[idx == c] for c in classes])
        rhs = np.array([x[idx == c].T @ y[idx == c] for c in classes])
        k = len(classes)
        wc = np.vstack(
            [np.ones(k), np.random.default_rng(SEED).multinomial(k, np.ones(k) / k, B)]
        )
        gram = np.einsum("dc,cij->dij", wc, cross)
        co = (
            np.linalg.solve(gram + 10 * np.eye(x.shape[1]), (wc @ rhs)[:, :, None])[
                :, :, 0
            ]
            / std
        )
        for name, j in [("injured", 8), ("blocked", 9), ("inactive", 10)]:
            for pick in [16, 150, "16 minus 150"] if j < 10 else [100]:
                if isinstance(pick, str):
                    effect = co[:, j + 3] * np.log(16 / 150)
                else:
                    effect = co[:, j] + (
                        co[:, j + 3] * np.log(pick / 100) if j < 10 else 0
                    )
                lo, hi = np.quantile(effect[1:], [0.025, 0.975])
                yield {
                    "stage": stage,
                    "lg": lg,
                    "variant": variant,
                    "pos": pos,
                    "reason": name,
                    "pick": pick,
                    "n": len(g),
                    "exposed": (g[name] > 0).sum(),
                    "four_plus": (g[name] >= 4).sum(),
                    "effect": effect[0],
                    "lo": lo,
                    "hi": hi,
                }


def split_counts(d, stage, lg):
    first = d[(d.year == 1) & (d.entry <= (2014 if stage == "early" else 2023))]
    for (pos, tier), g in first.groupby(["pos", "tier"]):
        w = prices(g, np.minimum(2, (2015 if stage == "early" else 2025) - g.t))
        actual = (np.nan_to_num(arr(g, "cash")) * w).sum(axis=1) * 37
        base = (arr(g, "base") * w).sum(axis=1) * 37
        for label in ["injured", "blocked", "inactive", "low", "unknown", "normal"]:
            use = g[label].values > 0
            if not use.any():
                continue
            yield {
                "stage": stage,
                "lg": lg,
                "pos": pos,
                "tier": tier,
                "reason": label,
                "n": len(g),
                "exposed": use.sum(),
                "weeks": g[label].sum(),
                "four_plus": (g[label] >= 4).sum(),
                "forecast": base[use].mean(),
                "actual": actual[use].mean(),
            }


if __name__ == "__main__":
    rows = []
    counts = []
    stage = sys.argv[1]
    for lg in LEAGUES:
        d, _ = panel(stage, lg)
        print(lg, len(d), len(d[d[list(REASONS)].sum(axis=1) == 0]))
        rows.extend(mechanism(d, stage, lg))
        counts.extend(split_counts(d, stage, lg))
        if stage == "later":
            for variant in ["active", "strict", "no_reserve"]:
                rows.extend(
                    mechanism(
                        attach(
                            d.drop(columns=[*REASONS, "active_blocked"]),
                            variant=variant,
                        ),
                        stage,
                        lg,
                        variant,
                    )
                )
    contrasts = pd.DataFrame(rows)
    paired = contrasts.pick.eq("16 minus 150")
    contrasts[paired].to_csv(
        HOME / f"capital-{stage}.csv", index=False, float_format="%.4f"
    )
    contrasts[~paired].to_csv(
        HOME / f"mechanism-{stage}.csv", index=False, float_format="%.4f"
    )
    pd.DataFrame(counts).to_csv(
        HOME / f"counts-{stage}.csv", index=False, float_format="%.3f"
    )
