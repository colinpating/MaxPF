"""Paired dollar decisions on the frozen close book. Slot names enter only in settlement."""

import numpy as np
import pandas as pd

from fit.inseason.prices import book
from fit.inseason.report import V, load_week
from fit.inseason.smooth.forecast import BASES, OUT, PLUS, ROLES, WORK, D, K, S, om

METHODS = [*BASES[1:], *PLUS.values(), *ROLES.values()]


def snapshots(lg):
    dated = pd.read_parquet(S / f"dated-{lg}.parquet")
    key = ["player_id", "t", "w"]
    qb = pd.read_parquet(WORK / f"{lg}.parquet").rename(columns={"week": "w"})
    qb = qb[(qb.g + qb.prev >= 4) | qb.linked].assign(pos="QB")
    peers = pd.concat([load_week(lg, w) for w in range(1, 17)])
    peers = peers[peers.pos != "QB"].copy()
    peers["old"] = peers[V].values @ D
    d = pd.concat(
        [peers[key + ["pos", "old"]], qb[key + ["pos", "old"]]], ignore_index=True
    )
    d = d[d.t.between(2020, 2024) & d.w.between(1, 16) & ((d.t > 2020) | (d.w < 16))]
    d = d.merge(
        dated[key + ["exp", "live", *METHODS]], on=key, how="left", validate="1:1"
    )
    assert not d[d.pos == "QB"].live.isna().any()
    q = d[d.pos == "QB"]
    np.testing.assert_allclose(q.old, q.live, atol=1e-5)
    d["young"] = (d.pos == "QB") & d.exp.between(0, 2)
    d["entry"] = d.t - d.exp
    b = book(lg)
    picks = b[b.kind == "pick"].copy()
    picks["old"] = picks[[f"base{i}" for i in range(5)]].values @ D
    payout = pd.read_csv(K / f"replay_payout_{lg}.csv")
    assert payout.season.max() == 2025
    cash = payout.pivot(index="pid", columns="season", values="cash").fillna(0)
    end = load_week(lg, 17)
    terminal = end[end.t == 2025].set_index("player_id")[V].dot(D)
    for t, g in d.groupby("t"):
        earned = cash.loc[:, t + 1 : 2025].dot(D[: 2025 - t] / 37)
        residual = terminal * 1.08 ** (t - 2025)
        for w, f in g.groupby("w"):
            for slots in [False, True] if w == 14 else [False]:
                h = f.copy().reset_index(drop=True)
                if slots:
                    cols = ["player_id", "id", "old"]
                    h = pd.concat(
                        [h, picks.loc[picks.t == t, cols].assign(young=False)],
                        ignore_index=True,
                    )
                assert h.player_id.is_unique
                ids = h.player_id.where(
                    ~h.player_id.str.startswith("slot-"), h.get("id", h.player_id)
                )
                h["earned"] = ids.map(earned).fillna(0)
                h["paid"] = h.earned + ids.map(residual).fillna(0)
                yield int(t), int(w), slots, h


def score(d, mode, group):
    focus = d.young if group == "primary" else d.live.notna()
    i = np.flatnonzero(focus)
    # Apply the paired change in dollars to the issued quote so that unrelated
    # archive reconstructions cannot create a profitable change of their own.
    a = d.old.to_numpy()
    if group == "replay":
        a = d.live.fillna(d.old).values
    change = (d[mode] - d.live).where(focus, 0).values
    b = np.maximum(a + change, 0)
    paid = d.paid.to_numpy()

    def spread(v):
        return v[i, None] - v[None, :]

    close = np.abs(spread(a)) <= np.maximum(37, 0.25 * a[i, None])
    close[np.arange(len(i)), i] = False
    if group == "fixed":
        new = np.sign(b[i, None] - a[None, :])
    else:
        new = np.sign(spread(b))
    old = np.sign(spread(a))
    y = spread(paid)
    calls = (new - old) * close
    result = d.iloc[i][["player_id", "entry", "pos"]].copy()
    n = close.sum(axis=1)
    result["pairs"] = n
    result["flips"] = (calls != 0).sum(axis=1)
    result["margin"] = (calls * y).sum(axis=1) / (2 * n.clip(min=1))
    result["earned"] = (calls * spread(d.earned.values)).sum(axis=1) / (
        2 * n.clip(min=1)
    )
    result["regret"] = ((abs(y) - old * y) * close).sum(axis=1) / (2 * n.clip(min=1))
    result["err"] = a[i] - paid[i]
    result["next_err"] = b[i] - paid[i]
    return result[n > 0]


def summarize(d):
    w = 1 / (
        d.groupby(["t", "w"]).player_id.transform("size")
        * d.groupby("t").w.transform("nunique")
        * d.t.nunique()
    )
    q = d.assign(margin=d.margin * w, wt=w)
    row = {
        "players": d.player_id.nunique(),
        "pairs": d.pairs.sum(),
        "flips": d.flips.sum(),
        "old": w @ d.regret,
        "new": w @ (d.regret - d.margin),
        "gain": w @ d.margin,
        "earned": w @ d.earned,
    }
    for k in ("t", "entry", "player_id"):
        a = q.groupby(k)[["margin", "wt"]].sum().values
        rng = np.random.default_rng(312)
        # Batch the paired draws to keep memory bounded for the full book.
        b = np.vstack(
            [a[rng.integers(len(a), size=(100, len(a)))].sum(axis=1) for _ in range(50)]
        )
        row[k + "_low"], row[k + "_high"] = np.quantile(
            b[:, 0] / b[:, 1], [0.025, 0.975]
        )
    for e in ["err", "next_err"]:
        row[e + "_rmse"] = np.sqrt(w @ d[e].pow(2))
        row[e + "_bias"] = w @ d[e]
    for t, g in d.groupby("t"):
        row[f"y{t}"] = g.groupby("w").margin.mean().mean()
    return row


def run():
    rows = []
    for lg in om.RULE:
        folds = list(snapshots(lg))
        for mode in METHODS:
            print(lg, mode, flush=True)
            for name in ["primary", "all", "fixed", "replay", "picks", "qb_picks"]:
                if mode == "jobs" and name not in ["primary", "qb_picks"]:
                    continue
                group = "primary" if name == "qb_picks" else name
                g = pd.concat(
                    [
                        score(d, mode, group).assign(t=t, w=w)
                        for t, w, slots, d in folds
                        if slots == ("picks" in name)
                    ],
                    ignore_index=True,
                )
                rows.append(dict(lg=lg, method=mode, group=name, **summarize(g)))
                if name == "all":
                    for label, part in [
                        ("W1", g[g.w == 1]),
                        ("W4", g[g.w == 4]),
                        *g.groupby("pos"),
                    ]:
                        rows.append(
                            dict(lg=lg, method=mode, group=label, **summarize(part))
                        )
        pd.DataFrame(rows).to_csv(S / "decisions.csv", index=False)
    out = pd.DataFrame(rows)
    ref = (
        pd.read_csv(OUT.parent / "returns/decisions.csv")
        .query("group=='primary'")
        .sort_values("lg")
    )
    check = out.query("method=='jobs' and group=='primary'").sort_values("lg")
    np.testing.assert_allclose(
        check[["gain", "pairs"]], ref[["gain", "pairs"]], atol=1e-5
    )
    out.to_csv(OUT / "decisions.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    run()
