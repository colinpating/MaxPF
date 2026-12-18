"""Post-test accounting, not a third model or a signal selection step."""

import json
import numpy as np
import pandas as pd
from components import RATES
from build import OUT, POS
from live import ID, om
from model import reception_points


def split(a, b):
    """Allocate a product difference by averaging the replacement orders."""
    # For each factor, integrate the product of all other linearly interpolated factors.
    # Two-point quadrature is exact for three other factors.
    parts = np.zeros_like(a, dtype=float)
    for t in [0.5 - 0.5 / np.sqrt(3), 0.5 + 0.5 / np.sqrt(3)]:
        path = b + (a - b) * t
        for j in range(a.shape[1]):
            parts[:, j] += 0.5 * (a[:, j] - b[:, j]) * np.prod(np.delete(path, j, axis=1), axis=1)
    np.testing.assert_allclose(parts.sum(1), np.prod(a, axis=1) - np.prod(b, axis=1), atol=1e-8)
    return parts


def audit(z, actual):
    d = z.reset_index(drop=True)
    y = actual.reindex(pd.MultiIndex.from_arrays([d.player_id, d.t + 1])).reset_index(drop=True)
    use = (d.games == y.g) & (d.games > 0) & (y.snapdrop == y["drop"]) & (y.targets == y.snaptargets)
    d = d[use].reset_index(drop=True)
    y = y[use].reset_index(drop=True)
    true = {}
    rows = []
    for name, (num, den, lo, hi) in RATES.items():
        true[name] = (y[num] / y[den].where(y[den] > 0)).fillna(d[name])
        e = d[name] - true[name]
        w = y[den]
        rows.append(
            dict(
                component=name,
                n=(w > 0).sum(),
                rmse=np.sqrt(np.average(e**2, weights=w)),
                bias=np.average(e, weights=w),
            )
        )
    true = pd.DataFrame(true)
    terms = pd.DataFrame(index=d.index)

    def allocate(factors, eff, scale):
        cols = factors + [eff]
        parts = split(d[cols].values, true[cols].values)
        for k, name in enumerate(cols):
            key = {
                "drop": "team",
                "rush": "team",
                "share": "carry_share",
                "role": "pass_role",
                "earn": "earning",
                "ctd": "TD",
                "rtd": "TD",
            }.get(name, "efficiency")
            terms[key] = terms.get(key, 0.0) + parts[:, k] * scale

    for eff, scale in [("catch", reception_points(d)), ("ypt", 0.1), ("rtd", 6)]:
        allocate(["drop", "role", "earn"], eff, scale)
    for eff, scale in [("ypc", 0.1), ("ctd", 6)]:
        allocate(["rush", "share"], eff, scale)
    obs = d.total50 / d.games
    for r in ("125", "100"):
        obs = obs.where(d.rule != r, d["total" + r] / d.games)
    # Closely related two-way players, fumbles, other scoring and weekly floors.
    terms["other"] = d.rebuilt - obs - terms.sum(axis=1)
    hinge = (d.rebuilt - d.lv).clip(lower=0.0)
    target = d.truth / d.games
    slope = (hinge - target) / (d.rebuilt - obs).replace(0, np.nan)
    terms = terms.mul(slope.fillna(0), axis=0)
    terms["calibration"] = d.solo / d.gamehat - hinge
    error = d.solo / d.gamehat - target
    np.testing.assert_allclose(terms.sum(axis=1), error, atol=1.0e-7)
    shares = 100 * terms.T @ (error * d.games) / (error @ (error * d.games))
    return pd.DataFrame(rows), dict(n=len(d), **shares.to_dict())


def run():
    z = pd.read_parquet(OUT / "pred.parquet")
    actual = pd.read_parquet(OUT / "full.parquet")
    choices = json.loads((OUT / "selected.json").read_text())
    result = []
    accuracy = []
    for pos in POS:
        model = next(k for k, v in choices[pos].items() if any(s.startswith("solo") for s in v))
        a = pd.read_parquet(OUT / f"components_{pos}_2024.parquet")
        x = z[(z.pos == pos) & (z.h == 1) & (z.t >= 2021)].merge(
            a[a.model == model].drop(columns="pos"), on=ID, validate="many_to_one"
        )
        for lg in om.RULE:
            acc, shares = audit(x[x.league == lg], actual)
            if lg == "sf":
                accuracy.append(acc.assign(pos=pos))
            result.append(dict(league=lg, pos=pos, **shares))
    pd.concat(accuracy).to_csv(OUT / "components.csv", index=False)
    table = pd.DataFrame(result)
    print(table.round(2).to_string(index=False))
    table.to_csv(OUT / "accounting.csv", index=False)


if __name__ == "__main__":
    run()
