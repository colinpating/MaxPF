"""Paired interventions on the original panel. Write deidentified numbers to scratch."""

import copy
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from panel import cached, recall, screen
from sf_choices import rebalance
from sim import MONEY, POS, Format, O, core, replay

F = Path(os.environ["F"])
tune = json.loads((O / "tune.json").read_text())
lv = {
    k: json.loads((Path(os.environ["OLD_PAYOUT"]) / f"{k}.json").read_text())
    for k in ["sf", "1qb"]
}


def convert(p):
    q = Format(p.lg, p.y)
    for k in ["fx", "extra", "own", "div", "counts", "new"]:
        setattr(q, k, getattr(p, k))
    q.prep()
    return q


def par(q):
    return np.maximum(
        0, q.pts.sum(0) - q.games.sum(0) * np.array([lv[q.lg][z] for z in POS])[q.p]
    )[q.test]


def fxdraw(p, n):
    rng = np.random.default_rng(3201)
    perm = np.empty((n, 12), "i")
    for g in np.unique(p.div):
        ix = np.where(p.div == g)[0]
        perm[:, ix] = np.array([rng.permutation(ix) for _ in perm])
    return perm[
        np.arange(n)[:, None, None],
        p.fx[0, np.arange(p.reg)[None, :, None], perm.argsort(1)[:, None, :]],
    ].astype("i")


def stats(p, own, b, s):
    x = p.metrics(np.broadcast_to(own, p.exp.shape), b, s, p.fx, 0)
    z = s[: p.reg]
    qb = ((z >= 0) & (p.p[z] == 0)).sum(2)
    return np.r_[
        x[[0, 1, 2, 6]],
        qb.sum(1).mean(),
        (qb == 2).sum(1).mean(),
        p.counts.mean(0)[0],
        p.counts.sum() / 12,
    ]


def evaluate(
    p, own=None, fx=None, baseline=None, draws=48, kind="clean", allocator=None
):
    # Zero-PAR cases have zero leverage on the through-origin slope.
    full = par(p)
    ix = np.where(full > 0)[0]
    v = full[ix]
    tar = p.test[ix]
    if fx is None:
        fx = p.fx

    def price(a, b, t):
        return replay.impact(a.round(4), b.round(4), t, fx, p.div)

    if own is not None:
        t = np.tile(np.arange(12, dtype="i"), len(ix))
        x, s, a, b = p.play(own, np.repeat(tar, 12), t)
        if baseline is not None:
            delta = baseline - x
            a += delta
            b += delta
        m = price(a, b, t).reshape(-1, 12, 6).mean(1)
        metrics = stats(p, own, x, s)
    else:
        margins = []
        h = []
        for j in range(draws):
            seed = 81017 + p.y * 200 + j
            offset = np.random.default_rng(seed - j % 12).integers(
                0, 12, len(full), dtype="i"
            )
            t = ((offset + j) % 12)[ix]
            owners = (allocator or deal)(p, seed, kind)
            x, s, a, b = p.play(owners, tar, t)
            margins.append(price(a, b, t))
            h.append(stats(p, owners, x, s))
        metrics = np.mean(h, axis=0)
        m = np.mean(margins, axis=0)
    k = v @ m / (v @ v)
    out = dict(
        zip(["sd", "gap", "share", "pf", "qb", "two", "stock", "depth"], metrics)
    )
    out.update(rate=k @ MONEY, title=100 * k[0])
    for j, pos in enumerate(POS):
        mask = p.p[tar] == j
        out[pos] = (v[mask] @ m[mask] @ MONEY) / (v @ v)
    return out


def deal(p, seed, kind):
    rho = tune["rho"]
    bids = tune["bids"][p.lg]
    a = copy.copy(p)
    if kind == "bare":
        bids = 0
    if kind.startswith("rho"):
        rho = float(kind[3:])
    if kind.startswith("bench"):
        change = int(kind[5:])
        a.counts = p.counts.copy()
        for j in range(abs(change)):
            z = 1 + j % 3
            a.counts[:, z] = np.maximum(1, a.counts[:, z] + np.sign(change))
    if kind.startswith("stock"):
        a.counts = p.counts.copy()
        a.counts[:, 0] = np.maximum(1, a.counts[:, 0] + int(kind[5:]))
    if kind.startswith("align"):
        # Weight the known week-one lineup forecast in draft order.
        weight = float(kind[5:])
        a.pre = (1 - weight) * p.pre + weight * p.exp[0]
        a.prep()
    if kind.startswith("qb"):
        a.pre = np.where(p.p == 0, (p.pre + p.exp[0]) / 2, p.pre)
        a.prep()
    if kind.startswith("move"):
        _, level, chance = kind.split(":")
        return rebalance(
            p, p.claims(a.deal(seed, float(level)), seed, bids), seed, float(chance)
        )
    return p.claims(a.deal(seed, rho), seed, bids)


def notrades(p, i):
    moved = set()
    for w in range(1, p.W + 1):
        for tx in cached(f"league/{i}/transactions/{w}") or []:
            if tx["type"] == "trade" and tx.get("status") == "complete":
                moved.update((tx.get("adds") or {}).keys())
    from panel import raw

    mapping = raw(p.y)[1]
    ix = [mapping[x] for x in moved if x in mapping]
    # Freeze traded-player ownership at first observed team for the rest of
    # the season. Keep signings, drops and unmatched players otherwise.
    a = p.own.copy()
    for j in ix:
        for w in range(1, p.W):
            if a[w, j] >= 0 and a[w - 1, j] >= 0:
                a[w, j] = a[w - 1, j]
    return a, len(ix)


def study():
    records = []
    ids = list(recall("states"))
    families = {}
    for j, f, test, p in screen():
        q = convert(p)
        ident = families.setdefault(f, len(families))
        z, count = notrades(q, ids[j])

        def run(k, model, p=p, test=test, ident=ident, count=count, **kw):
            a = evaluate(model, **kw)
            records.append(
                dict(
                    lg=p.lg,
                    hold=test,
                    family=ident,
                    y=p.y,
                    method=k,
                    bench=p.params[0],
                    taxi=p.params[2],
                    ir=p.params[3],
                    traded=count,
                    **a,
                )
            )

        run("real", q, own=q.own)
        run("clean", q)
        run("shuffle", q, own=q.own, fx=fxdraw(q, 96))
        run("freeze", q, own=q.own[0])
        run("undo", q, own=z)
        run("native", p, own=p.own)
        run("submitted", p, own=p.own, baseline=p.real)
        run("nativeSim", p)
        # Same skill slots as Colin with only catch weights changed.
        for key, inc in [("full", 0.5), ("noTE", -0.50)]:
            if key == "noTE" and not p.sf:
                continue
            m = copy.copy(q)
            loc = core(q.lg, q.y)[1]["loc"]
            rec = np.zeros_like(q.pts)
            rec[:, loc] = q.source.rec
            from panel import raw

            projected = raw(p.y)[3]["rec"]
            bump = inc * (q.p == 3) if key == "noTE" else inc
            m.pts = q.pts + bump * rec
            m.exp = q.exp + bump * projected
            m.prep()
            run(key, m, own=m.own)
            run(key + "Sim", m)
        records.append(
            dict(
                lg=p.lg, hold=test, family=ident, y=p.y, method="starts", **statsdict(p)
            )
        )
        pd.DataFrame(records).to_csv(F / "gap.csv", index=False)
        print("done", len(records), flush=True)


def statsdict(p):
    return dict(
        zip(
            ["sd", "gap", "share", "pf", "qb", "two", "stock", "depth"],
            stats(p, p.own, p.real, p.human),
        )
    )


if __name__ == "__main__":
    study()
