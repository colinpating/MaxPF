"""History-balanced validation using actual matchups, including all playoff weeks."""

import json
import os
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from panel import recall, root, screen
from sim import MONEY, POS, O, replay

SHAPE = ["SD", "gap", "stars", "waivers", "sixth", "champ", "PF", "weeklySD"]
UNITS = ["one_title", "one_dollars", "ten_title", "ten_dollars"]
SLOPES = ["PAR_title", "PAR_dollars"]


def summarise(p, own, x, s, adds=None):
    m = p.metrics(own, x, s, p.fx, adds)
    return np.r_[m, p.unit(x, p.fx), p.unit(x, p.fx, 10.0)]


def validate(p, params, rep=4):
    # Fit slopes through zero at the previous common payout levels in each
    # league's own scoring. Denominators identical between all three measures.
    old = json.loads((Path(os.environ["OLD_PAYOUT"]) / f"{p.lg}.json").read_text())
    par = np.maximum(
        0, p.pts.sum(0) - p.games.sum(0) * np.array([old[k] for k in POS])[p.p]
    )[p.test]

    def slopes(e):
        r = par @ e / (par @ par)
        return [r[0] * 100, r @ MONEY]

    m = summarise(p, p.own, p.real, p.human, p.adds)
    result = {"managers": np.r_[m, np.nan, np.nan]}

    def real():
        tar = np.tile(np.arange(p.T, dtype="i"), len(p.test))
        x, s, a, b = p.play(p.own, np.repeat(p.test, p.T), tar)
        e = (
            replay.impact(a.round(4), b.round(4), tar, p.fx, p.div)
            .reshape(-1, p.T, 6)
            .mean(1)
        )
        # Compare starters based on skill slots, holding kickers and defenses fixed.
        match = (
            (s[: p.reg, :, :, None] == p.human[: p.reg, :, None, :]).any(-1)
            & (s[: p.reg] >= 0)
        ).mean()
        starts = s[1 : p.reg]
        fresh = (
            p.new[np.arange(1, p.reg)[:, None, None], starts] & (starts >= 0)
        ).sum() / (p.reg - 1)
        metrics = summarise(p, p.own, x, s, fresh)
        return np.r_[metrics, slopes(e)], match, e

    result["projected"], match, observed = real()
    diagnostics = []
    for mode in ["snake", "clean"]:
        legacy = mode == "snake"
        rho = -1 if legacy else params["rho"]
        count = rep * p.T
        margins = np.zeros((len(p.test), 6))
        scores = []
        for j in range(count):
            seed = 81017 + p.y * 200 + j
            draft = p.deal(seed, rho)
            own = draft if legacy else p.claims(draft, seed, params["bids"][p.lg])
            offset = np.random.default_rng(seed - j % p.T).integers(
                0, p.T, len(p.test), dtype="i"
            )
            tar = (offset + j) % p.T
            x, s, a, b = p.play(own, p.test, tar, old=legacy)
            margins += replay.impact(a.round(4), b.round(4), tar, p.fx, p.div)
            if legacy:
                z = s[1 : p.reg]
                cloned = (z[:, :, :, None] == p.clone[1 : p.reg, None, None, :]).any(-1)
                adds = ((z >= 0) & cloned).sum() / (p.reg - 1)
                own = np.broadcast_to(own, p.pts.shape)
            else:
                adds = None
            scores.append(summarise(p, own, x, s, adds))
        result[mode] = np.r_[np.mean(scores, axis=0), slopes(margins / count)]
        diff = margins / count - observed
        for unit, error in [("title", diff[:, 0] * 100), ("cash", diff @ MONEY)]:
            diagnostics.append(
                {
                    "unit": unit,
                    "method": mode,
                    "bias": error.mean(),
                    "mse": (error**2).mean(),
                }
            )
    return result, match, diagnostics


def report(x):
    labels = SHAPE + UNITS + SLOPES
    rows = []
    for fmt in ["all", "sf", "1qb"]:
        d = x if fmt == "all" else x[x.fmt == fmt]
        f = d.groupby(["family", "method"])[labels].mean().unstack("method")
        if f.empty:
            continue
        n = len(f)
        weights = np.random.default_rng(719).multinomial(n, [1 / n] * n, 20000) / n
        for name in labels:
            a = f[name]
            ref = "managers" if name in SHAPE else "projected"
            obs = a[ref]
            row = dict(
                fmt=fmt,
                metric=name,
                n=n,
                **a.mean().to_dict(),
                p10=obs.quantile(0.1),
                p90=obs.quantile(0.9),
            )
            for method in ["snake", "clean", "projected"]:
                delta = a[method] - obs
                row[method + "_mae"] = abs(delta).mean()
                row[method + "_lo"], row[method + "_hi"] = np.quantile(
                    weights @ delta.values, [0.025, 0.975]
                )
            rows.append(row)
    return pd.DataFrame(rows)


def run():
    params = json.loads((O / "tune.json").read_text())
    d = recall("discovery")
    states = recall("states")
    print("covered histories", len({root(i, d) for i in states}))
    fam = {}
    groups = Counter()
    audit = np.zeros(6)
    data = []
    meta = []
    checks = []
    for j, k, test, p in screen():
        f = fam.setdefault(k, len(fam))
        groups[(p.lg, test)] += 1
        meta.append([p.lg, f, test, p.y, *p.params])
        audit += p.audit
        if not test:
            continue
        outcomes, overlap, errors = validate(p, params)
        checks.extend(dict(family=f, fmt=p.lg, **r) for r in errors)
        for method, z in outcomes.items():
            data.append(
                dict(
                    family=f,
                    fmt=p.lg,
                    method=method,
                    overlap=overlap,
                    **dict(zip(SHAPE + UNITS + SLOPES, z, strict=True)),
                )
            )
        print("validated", len(data) // 4, flush=True)
    detail = pd.DataFrame(
        meta,
        columns=[
            "lg",
            "fam",
            "holdout",
            "year",
            "BN",
            "starters",
            "taxi",
            "IR",
            "K",
            "DEF",
            "divisions",
            "rec",
        ],
    )
    for lg, sub in detail.groupby("lg"):
        print(lg, len(sub), sub.fam.nunique())
        for col in detail.columns[3:]:
            print(col, sub[col].value_counts().to_dict())
    x = pd.DataFrame(data)
    print(groups, len(fam), audit)
    print(
        "held-out histories",
        x.groupby("fmt").family.nunique().to_dict(),
        "starter agreement",
        x.groupby("family").overlap.mean().mean(),
    )
    print(
        "agreement by format",
        x.groupby(["fmt", "family"]).overlap.mean().groupby(level=0).mean().to_dict(),
    )
    diagnostics = pd.DataFrame(checks)
    results = []
    for group in ["sf", "1qb", "all"]:
        z = diagnostics if group == "all" else diagnostics[diagnostics.fmt == group]
        for unit, g in z.groupby("unit"):
            m = (
                g.groupby(["family", "method"])[["mse", "bias"]]
                .mean()
                .unstack("method")
            )
            n = len(m)
            w = np.random.default_rng(3917).multinomial(n, [1 / n] * n, 20000) / n
            rates = m["mse"][["snake", "clean"]].values
            diffs = np.diff(np.sqrt(w @ rates), axis=1).flatten()
            results.append(
                [
                    group,
                    unit,
                    n,
                    *np.sqrt(rates.mean(0)),
                    *m.bias[["snake", "clean"]].mean().values,
                    *np.quantile(diffs, [0.025, 0.975]),
                ]
            )
    z = pd.DataFrame(
        results,
        columns=["format", "unit", "n", "old", "new", "biasold", "biasnew", "lo", "hi"],
    )
    z.to_csv(O / "match.csv", index=False)
    print(z.round(5).to_string(index=False))
    a = report(x)
    a.to_csv(O / "validation.csv", index=False)
    print(a[a.fmt == "all"].round(4).to_string(index=False))


if __name__ == "__main__":
    run()
