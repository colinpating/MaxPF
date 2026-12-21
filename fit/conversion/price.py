"""Pass each fold's slopes through all annual prices, the year-five state and handoff."""

import json
import os
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from prepare import (
    BLEND,
    NAMES,
    OUT,
    POS,
    RAW,
    D,
    H,
    K,
    W,
    annual,
    entrant,
    mark,
    target,
)

from fit.ktc import te_evidence
from fit.ktc.credibility import mix, weekly_weight

sys.path.insert(0, str(D.parent / "par_floor"))
import tail

SPEC = json.loads((D.parent / "blend/frozen.json").read_text())["winner"]


@lru_cache(None)
def anchors(lg):
    den, num = 0, 0
    for part in ["ev", "er"]:
        g = tail.read(lg, part)
        num += tail.raw(lg, g)[np.arange(len(g)), g.age.astype(int) - 16].sum()
        den += g.live.sum()
    return tail.read(lg, "train"), num / den


def career(lg, g, cut):
    hist, reference = anchors(lg)
    if cut:
        hist = hist[hist.start + 9 <= cut]
    z = hist.groupby("player_id")[["y5", "y10"]].sum()
    rest = z.sum().values - z.reindex(g.player_id).fillna(0).values
    e = rest[:, 1] / rest[:, 0] - 1
    x = np.empty((len(g), len(tail.AGES), 5))
    for (t, p), d in g.groupby(["start", "pos"]):
        kernel, trans = tail.model(lg, t, p)
        initial = kernel.initial(d.assign(par=d[H[-1]]), "direct")
        x[d.index] = np.einsum("ij,ajh->iah", initial, trans)
    return x, e, reference


def quote(g, state, slope, adjustment):
    """Return undiscounted contributions, preserving the public normalization."""
    x, e, ref = state
    b = g.pos.map(adjustment).values
    base = annual(g[H].values, slope, b[:, None])
    totals = base @ W
    raw = annual(x, slope, b[:, None, None]) @ (1.08 ** -np.arange(5, 10))
    relative = (totals[:, None] + raw * (e / ref)[:, None]) / (1 + e[:, None])
    lifted = totals[:, None] * 0.25 + 0.75 * relative
    ratio = np.divide(
        lifted, totals[:, None], out=np.ones_like(lifted), where=totals[:, None] > 0
    )
    scale = tail.bounded(ratio, g.age.values)
    return base * scale[:, None]


def evidence(lg, t, c, dated):
    """Use the archival blend where available. Exclude the held class from prior refits."""
    c = c.copy()
    if not dated:
        priors = pd.concat(
            [
                pd.read_parquet(BLEND / f"{lg}-{key}.parquet")
                for key in ["early", "late"]
            ]
        )
        link = priors[priors.matched & priors.t.eq(t - 1)].set_index("player_id")
        c["career"] = c.player_id.map(link.career)
        assert c.affected.equals(c.career.notna())
        use = c.affected
    else:
        use = c.exp.between(0, 3)
    # Rebuild all prior estimates using only information allowed in the outer fold.
    old = pd.concat(
        [entrant(lg, y, t, t - 2 if dated else 0) for y in range(t - 4, t)],
        ignore_index=True,
    )
    idx = old.set_index("player_id").start
    assert idx.index.is_unique
    use = use & c.player_id.map(idx).eq(t - 1 - c.exp)
    if not dated:
        assert use.sum() == c.affected.sum()
    w = np.zeros(len(c))
    a = c[use]
    w[a.index] = weekly_weight(a.pos, a.career, a.exp, 14, SPEC)
    if dated:
        te = a[a.pos.eq("TE") & (a.exp <= 2)]
        units = te_evidence.evidence(
            RAW, te.player_id, te.player_id.map(idx).values, t - 1, 14
        )
        w[te.index] = te_evidence.fade(
            w[te.index], te.pick.to_numpy(), units, 14, te.exp.to_numpy()
        )
    return old, w


def remaining(prior, pr, c, lg, t):
    # Year six and seven shares belong to the same price as the first five.
    table = json.loads((K / f"rookie_shares_{lg}.json").read_text())["shares"]
    sh = np.array([table[p]["share"][5:7] for p in prior.pos])
    mat = np.column_stack([pr, (pr @ W)[:, None] * sh, np.full(len(pr), np.nan)])
    old = prior.set_index("player_id")
    i = old.index.get_indexer(c.player_id)
    j = np.clip(t - prior.start.values[i, None] + np.arange(5), 0, 7)
    return np.where(i[:, None] >= 0, mat[i[:, None], j], np.nan)


def settle(lg, a):
    d = a.copy()
    fresh = (
        pd.read_csv(
            Path(os.environ["DRAW"])
            / ("correct" if lg == "sf" else "clean")
            / f"{lg}_54000.csv"
        )
        .set_index(["pid", "season"])
        .cash
    )
    assert fresh.index.is_unique
    paid = target(lg) * 37
    assert paid.index.difference(fresh.index).empty
    board = pd.read_parquet(
        os.environ["MARK"], filters=[("t", "=", 2025), ("lg", "=", lg)]
    )
    assert board.closed.all() and board.player_id.is_unique
    value = pd.Series(
        board[[f"v{i}" for i in range(5)]].values @ W * 37, index=board.player_id
    )
    d["residual"] = d.player_id.map(value).fillna(0) * 1.08 ** (d.start - 2026)
    d["earned"] = d["five"] = d["redraw"] = 0.0
    for t, z in d.groupby("start"):
        for y in range(t, 2026):
            v = mark(paid, z.player_id, np.full(len(z), y)) / 1.08 ** (y - t)
            d.loc[z.index, "earned"] += v
            if y < t + 5:
                d.loc[z.index, "five"] += v
            d.loc[z.index, "redraw"] += mark(
                fresh, z.player_id, np.full(len(z), y)
            ) / 1.08 ** (y - t)
    d["redraw"] += d.residual
    d["truth"] = d.earned + d.residual
    return d


def fold(lg, mode, t, rates):
    dated = mode == "dated"
    _, _, _, _, _, a, c = pd.read_pickle(OUT / f"{lg}-{mode}-{t}.pkl")
    a = a.reset_index(drop=True)
    c = c.reset_index(drop=True)
    z, w = evidence(lg, t, c, dated)
    cut = t - 2 if dated else 0
    sa, sc, sz = [career(lg, g, cut) for g in [a, c, z]]
    for name in NAMES:
        m = rates.loc[name]
        kv, kr, b = m.nfl / 37, m.draft / 37, m[POS].to_dict()
        entry = quote(a, sa, kr, b)
        veteran = quote(c, sc, kv, b)
        prev = quote(z, sz, kr, b)
        prior = remaining(z, prev, c, lg, t)
        if not dated and name == "live":
            np.testing.assert_allclose(entry @ W, a.old, atol=1e-6)
            np.testing.assert_allclose(veteran @ W, c.old, atol=1e-6)
        a[name] = (entry @ W) * 37
        c["nfl_" + name] = (veteran @ W) * 37
        c[name] = (mix(prior, veteran, w, np.ones(len(c))) @ W) * 37
        if name == "live":
            a["q"] = a[H].values @ W
            c["q"] = c[H].values @ W
    c["weight"] = w
    for g in (a, c):
        if not dated:
            g["archive"] = g.mid * 37
        assert np.isfinite(g[NAMES]).all().all()
    return a, c


if __name__ == "__main__":
    rates = pd.read_csv(D / "rates.csv")
    for (lg, mode), u in rates.groupby(["league", "book"]):
        pairs = [fold(lg, mode, t, g.set_index("model")) for t, g in u.groupby("start")]
        for kind, rows in zip(["rook", "vet"], zip(*pairs)):
            d = settle(lg, pd.concat(rows, ignore_index=True))
            assert not d.duplicated(["player_id", "start"]).any()
            d.to_pickle(OUT / f"{lg}-{mode}-{kind}.pkl")
            print(lg, mode, kind, len(d), flush=True)
