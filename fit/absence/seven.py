"""Reprice both young NFL cohorts in the original seven-class book (adapted from retention_guard)."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
from book import W, arr, weights
from confirm import SETTINGS
from reasons import FIT, HOME, LEAGUES, SPEC, attach, new_weight, weekly_weight

B = Path(os.environ.get("BLEND", "/tmp/blend"))


def refit(lg, c, settings):
    sel = c.exp.isin([0, 1])
    g = c[sel].copy()
    idx = pd.MultiIndex.from_frame(g[["player_id", "t"]])
    b = (
        pd.read_parquet(B / "base.parquet")
        .set_index(["player_id", "t"])
        .loc[idx]
        .reset_index()
    )
    b["year"] = b.exp + 1
    b["entry"] = b.t - b.exp
    b = attach(b)
    a = pd.read_parquet(B / "cash_panel.parquet")
    par = (
        a[a.lg == lg]
        .pivot(index=["player_id", "t"], columns="h", values="par")
        .loc[idx]
        .values
    )
    v = par * g.k.values[:, None]
    nfl = (
        v
        * (1 + g.beta.values[:, None] * np.maximum(0, 1 - v / 2))
        * g.factor.values[:, None]
    )
    parts = [
        pd.read_parquet(B / f"{lg}-{stage}.parquet") for stage in ("early", "late")
    ]
    prior = (
        pd.concat([d[d.matched] for d in parts])
        .set_index(["player_id", "t"])
        .reindex(idx)
    )
    w = weekly_weight(b.pos, b.career, b.exp, 14, SPEC)
    active = g.affected.values[:, None] & np.isfinite(arr(prior, "pr"))
    assert (active.any(1) == g.affected.values).all()
    quote = np.where(active, nfl + w[:, None] * (arr(prior, "pr") - nfl), nfl)
    np.testing.assert_allclose(quote @ W, g.winner, atol=1.0e-7)
    w2 = new_weight(b, settings)
    new = g.winner.to_numpy() + (
        np.where(active, (w2 - w)[:, None] * (arr(prior, "pr") - nfl), 0) @ W
    )
    out = c.winner.copy()
    out.loc[sel] = new
    assert out[~sel].equals(c.winner[~sel])
    return out.to_numpy()


def check(lg, settings=SETTINGS):
    a, c = [
        pd.read_parquet(B / f"{lg}-{s}.parquet").reset_index(drop=True)
        for s in ["a", "c"]
    ]
    new = refit(lg, c, settings)
    left, right = [], []
    for year, x in a.groupby("start"):
        z = c[c.start == year]
        i, j = np.where(
            abs(x.mid.values[:, None] - z.mid.values)
            <= np.maximum(1.0, 0.25 * x.mid.values[:, None])
        )
        left.append(x.index.values[i])
        right.append(z.index.values[j])
    i, j = np.concatenate(left), np.concatenate(right)
    cash = (a.v.values[i] - c.v.values[j]) * 37 / 2
    current = np.sign(a.winner.values[i] - c.winner.values[j])
    proposed = np.sign(a.winner.values[i] - new[j])
    actual = pd.read_csv(FIT / "blend/decisions.csv")
    known = actual[(actual.lg == lg) & (actual.test == "draft")].set_index("segment")
    for seg, mask in {
        "all": np.ones(len(i), bool),
        "2018+": a.start.values[i] >= 2018,
        "wrqb": (a.pos.values[i] == "WR")
        & (c.pos.values[j] == "QB")
        & c.rank0.between(13, 24).values[j],
        "tier": a.mid.between(7, 15, inclusive="left").values[i],
    }.items():
        if mask.sum() == 0:
            continue
        val = np.column_stack([current * cash, proposed * cash])[mask]
        x = pd.DataFrame(val).groupby(i[mask]).mean()
        g = a.loc[x.index].copy().reset_index(drop=True)
        if seg in known.index:
            assert mask.sum() == known.loc[seg, "pairs"]
            np.testing.assert_allclose(
                x[0].mean(), known.loc[seg, "cash_new"], atol=1.0e-6
            )
        g["entry"] = g.start
        g["tier"] = np.select([g.draft_round == 1, g.draft_round <= 3], [1, 2], 4)
        wc, wp = weights(g)
        # Preserve the old mean across anchors, reweighting by class size.
        delta = x[1].values - x[0].values

        def ci(w, g=g, delta=delta):
            scaled = w * g.groupby("entry").entry.transform("size").values
            return np.quantile((scaled[1:] @ delta) / scaled[1:].sum(1), [0.025, 0.975])

        yield {
            "lg": lg,
            "segment": seg,
            "pairs": mask.sum(),
            "players": len(g),
            "flips": (current[mask] != proposed[mask]).sum(),
            "old": x[0].mean(),
            "new": x[1].mean(),
            "change": delta.mean(),
            "class_lo": ci(wc)[0],
            "class_hi": ci(wc)[1],
            "player_lo": ci(wp)[0],
            "player_hi": ci(wp)[1],
        }


if __name__ == "__main__":
    pd.DataFrame([r for lg in LEAGUES for r in check(lg)]).to_csv(
        HOME / "seven.csv", index=False, float_format="%.6f"
    )
