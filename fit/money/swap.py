"""Offer one asset in each direction, with identical weekly supporting rosters."""

from realism import MONEY, D, convert, deal, future, initial, replay

# isort: split
import ctypes as ct

import numpy as np
import pandas as pd
from engine import fixtures
from sf_gap import Format
from sim import arg

swapped = ct.CDLL(str(D / "swap.so")).swapped
swapped.restype = None


def evaluate(p, own, match, rng, fx, real, check):
    idx = pd.Index(p.pid)
    wr = idx.get_indexer(match.r_player_id).astype("i")
    qb = idx.get_indexer(match.v_player_id).astype("i")
    base, s, _, _ = p.play(own)
    rank = np.where(s[0] >= 0, p.exp[0, s[0]], 0).sum(1).argsort().argsort()
    if real:
        t = np.tile(np.arange(12, dtype="i"), len(match))
        wr = wr.repeat(12)
        qb = qb.repeat(12)
    else:
        t = rng.integers(0, 12, len(match), dtype="i")
    u = (t + rng.integers(1, 12, len(t), dtype="i")) % 12
    stock = np.zeros((len(t), p.W), dtype="i")
    a = np.repeat((base - p.extra)[None], len(t), 0)
    b = a.copy()
    swapped(
        p.W,
        p.N,
        len(t),
        *map(arg, [p.p, p.pts, p.exp, own, wr, qb, t, u, a, b, stock, p.format]),
    )
    a += p.extra
    b += p.extra
    if check:
        for i in range(min(4, len(t))):
            for x, y, table in [(wr[i], qb[i], a), (qb[i], wr[i], b)]:
                z = own.copy()
                if x >= 0:
                    z[:, x] = t[i]
                if y >= 0:
                    z[:, y] = u[i]
                np.testing.assert_allclose(p.play(z)[0], table[i], atol=1.0e-7)
    # Positive numbers favor the receiver.
    effect = replay.impact(b.round(4), a.round(4), t, fx, p.div) @ MONEY
    diff = (a - b)[np.arange(len(t)), :, t].sum(1)
    exposure = stock[:, : p.reg].mean(1)
    return pd.DataFrame(
        {
            "pair": match.index.repeat(12 if real else 1),
            "cash": effect,
            "points": diff,
            "week1": stock[:, 0],
            "depth": exposure,
            "strong": rank[t] // 4,
        }
    )


def run():
    matches = pd.read_csv(D / "match.csv")
    eligible = lambda y: matches[matches.r_start.between(y - 4, y)]
    pieces = []
    for fn in (initial, future):
        for _, _, held, p in fn():
            if not held:
                continue
            q = convert(p)
            a = evaluate(
                q,
                q.own,
                eligible(q.y),
                np.random.default_rng(q.y + 757),
                q.fx,
                True,
                True,
            )
            pieces.append(a.assign(year=q.y, real=True))
    for y in range(2015, 2026):
        p = Format("sf", y)
        p.prep()
        rng = np.random.default_rng(51173 + y * 251)
        for i in range(240):
            own = deal(p, 51173 + y * 251 + i, "move:0.2:0.4")
            a = evaluate(
                p, own, eligible(y), rng, fixtures(40, p.reg, rng), False, i == 0
            )
            pieces.append(a.assign(year=y, real=False))
        print(y, flush=True)
    data = pd.concat(pieces, ignore_index=True)
    data.to_parquet(D / "swaps.parquet")
    for real, g in data.groupby("real"):
        print(
            real,
            g.groupby(g.week1.clip(upper=3))
            .agg(cash=("cash", "mean"), points=("points", "mean"), n=("cash", "size"))
            .round(1),
        )


if __name__ == "__main__":
    run()
