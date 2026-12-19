"""Independent decision arithmetic, leakage checks and annual error diagnostics."""

import numpy as np
import pandas as pd

from evaluate_retention import OPTIONS, WIN, weights
from study import HOME, W, arr, load, update


def audit(lg):
    early, _ = load("early")
    d, p = load("later")
    d = d[d.lg == lg].reset_index(drop=True)
    p = p[p.lg == lg].reset_index(drop=True)
    tr = early[early.lg == lg]
    full = pd.concat([tr, d], ignore_index=True)
    mask = np.arange(len(full)) < len(tr)
    assert tr.entry.max() < d.entry.min()
    assert not set(tr.player_id) & set(d.player_id)
    assert not d.pos.ne("RB").any() and p.exp.ge(4).all()
    assert (tr.t + 1 <= 2015).all()
    for i in range(5):
        assert tr.loc[tr.t + i + 1 > 2015, f"cash{i}"].isna().all()
        assert d.loc[d.t + i + 1 > 2025, f"cash{i}"].isna().all()
    pred = update(full, [(mask, ~mask)], OPTIONS)[:, ~mask]
    for k in ["cash", "usage", "other"]:
        for j in range(5):
            full.loc[~mask, f"{k}{j}"] = 1e8
    np.testing.assert_array_equal(
        update(full, [(mask, ~mask)], OPTIONS)[:, ~mask], pred
    )
    new = pred[[o[0] for o in OPTIONS].index(WIN)]
    old = arr(d, "base")
    saved = pd.read_csv(HOME / "checks.csv")
    for case, n, years in [
        ("primary", 5, (2016, 2020)),
        ("two", 2, (2016, 2022)),
        ("forward", 1, (2023, 2024)),
        ("forward_two", 2, (2023, 2023)),
    ]:
        u = d.entry.between(*years) & d.t.le(2025 - n)
        a = d[["entry", "player_id", "t"]].assign(
            ref=old[:, :n] @ W[:n],
            alt=new[:, :n] @ W[:n],
            payout=arr(d, "cash")[:, :n] @ W[:n],
        )
        peers = p[["t"]].assign(
            cost=arr(p, "base")[:, :n] @ W[:n], other=arr(p, "cash")[:, :n] @ W[:n]
        )
        x = a[u].merge(peers, on="t")
        x = x[(x.ref - x.cost).abs() <= np.maximum(1, x.ref / 4)].copy()

        def choose(price, x=x):
            return np.where(
                price > x.cost,
                x.payout,
                np.where(price < x.cost, x.other, (x.payout + x.other) / 2),
            )

        x["net"] = 37 * (choose(x.alt) - choose(x.ref))
        byplayer = (
            x.groupby(["entry", "player_id", "t"])
            .net.mean()
            .groupby(level=[0, 1])
            .mean()
        )
        unit = byplayer.groupby(level=0).mean()
        row = saved[
            (saved.lg == lg)
            & (saved.rule == WIN)
            & (saved.prior == "p")
            & (saved["sample"] == case)
            & (saved.metric == "decision")
        ].iloc[0]
        assert row.pairs == len(x)
        np.testing.assert_allclose(unit.mean(), row.change, atol=1e-6)
        print(lg, case, len(x), round(unit.mean(), 3), flush=True)
    for label, a in [
        ("confirmed", d.entry.between(2016, 2022)),
        ("forward", d.entry.ge(2023)),
    ]:
        for yr in [1, 2]:
            for j in range(5):
                use = a & d.year.eq(yr) & d.t.le(2024 - j)
                if not use.any():
                    continue
                segment = d[use].reset_index(drop=True)
                err = 37 * (
                    np.column_stack([old[use, j], new[use, j]])
                    - segment[[f"cash{j}"]].values
                )
                wc, wp = weights(segment)
                for name, score in [
                    ("bias", lambda w, err=err: w @ err),
                    ("rmse", lambda w, err=err: np.sqrt(w @ err**2)),
                ]:
                    v = score(wc)

                    def bounds(v):
                        return np.quantile(v[1:, 1] - v[1:, 0], [0.025, 0.975])

                    lo, hi = (
                        bounds(v) if segment.entry.nunique() > 1 else (np.nan, np.nan)
                    )
                    l, h = bounds(score(wp))
                    yield {
                        "lg": lg,
                        "sample": label,
                        "year": yr,
                        "ahead": j + 1,
                        "players": len(segment),
                        "classes": segment.entry.nunique(),
                        "metric": name,
                        "old": v[0, 0],
                        "new": v[0, 1],
                        "change": v[0, 1] - v[0, 0],
                        "class_lo": lo,
                        "class_hi": hi,
                        "player_lo": l,
                        "player_hi": h,
                    }


if __name__ == "__main__":
    pd.DataFrame([r for lg in ["sf", "1qb"] for r in audit(lg)]).to_csv(
        HOME / "annual.csv", index=False, float_format="%.8g"
    )
