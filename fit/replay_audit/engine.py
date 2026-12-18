"""Run with S pointing to private scratch containing compiled replay.so and frozen pools."""

import ctypes as ct
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PATH = Path(os.environ["S"])
lib = ct.CDLL(str(PATH / "replay.so"))
lib.lineups.restype = lib.bracket.restype = None
POS = ["QB", "RB", "WR", "TE"]
T = 12


def arg(x):
    assert x.flags.c_contiguous and x.dtype in (np.float64, np.int32)
    return ct.c_void_p(x.ctypes.data)


def bracket(table, fixtures, division=None):
    if division is None:
        division = np.zeros(T, "i")
    a = np.ascontiguousarray(table, dtype=float).reshape(-1, table.shape[-2], T)
    opp = np.ascontiguousarray(fixtures, dtype="i")
    assert opp.shape[1:] == (a.shape[1] - 3, 12) and division.shape == (12,)
    division = np.ascontiguousarray(division, dtype="i")
    assert ((opp >= 0) & (opp < T)).all()
    out = np.empty((len(a), len(opp), 8), "i")
    lib.bracket(
        len(a),
        a.shape[1],
        len(opp),
        arg(a),
        arg(opp),
        arg(division),
        int(division[0] >= 0),
        arg(out),
    )
    return out


def fixtures(years, reg, rng):
    base = np.arange(T)
    out = np.empty((years, reg, T), "i")
    for w in range(reg):
        a = np.r_[0, np.roll(base[1:], -(w % 11))]
        out[:, w, a] = a[::-1]
    perm = np.array([rng.permutation(T) for _ in range(years)])
    return perm[
        np.arange(years)[:, None, None],
        np.take_along_axis(out, perm.argsort(1)[:, None, :], 2),
    ].astype("i")


def ledger(base, reg, opp, div=None, bonus=None):
    if len(base) == reg:
        return {}
    b = base if bonus is None else base + bonus
    path = bracket(b, opp, div)[0]
    pf = b[:reg].sum(0)
    # Positive point increments. Hold fixtures and remaining scores fixed.
    target = np.arange(T)
    unit = np.zeros((T, len(b), T))
    unit[target, :, target] = 1.0
    out = {
        "sixth": pf[path[:, 5]].mean(),
        "champ": pf[path[:, 6]].mean(),
        "final": b[-1, path[:, 6]].mean(),
        "runner": b[-1, path[:, 7]].mean(),
    }
    for k in [1, 20, 50, 100]:
        trials = b + unit * (k / len(b))
        after = bracket(trials, opp, div)[:, :, 6]
        out["point" + str(k)] = 100 * ((after == target[:, None]).mean() - 1 / T) / k
    return out


class Pool:
    def __init__(self, lg, year):
        self.lg, self.year = lg, year
        self.sf = lg != "1qb"
        self.reg = 13 if year <= 2020 else 14
        self.key = lg + str(year)
        self.cfg = json.loads((PATH / (lg + ".json")).read_text())
        for k, v in np.load(PATH / (self.key + ".npz")).items():
            setattr(self, k, np.ascontiguousarray(v))
        self.W, self.N = self.pts.shape
        self.p = np.array([POS.index(x) for x in self.pos], "i")
        self.test = np.flatnonzero(self.games.any(0)).astype("i")
        self.counts = np.array([[r[p] for p in POS] for r in self.cfg["rosters"]])
        self.wa = np.array([4, 8, 5, 12] if self.sf else [5, 7, 6, 8])
        self.order = np.argsort(-self.exp, axis=1, kind="stable")
        self.star = np.argsort(
            -(
                self.pts[: self.reg].sum(0)
                - self.games[: self.reg].sum(0)
                * np.array(
                    [15.151, 9.257, 9.851, 9.338]
                    if self.sf
                    else [18.913, 9.922, 10.477, 8.746]
                )[self.p]
            )
        )[:24]
        self.depth = np.full(self.N, False)
        for p, limit in enumerate([24 if self.sf else 12, 36, 42, 14]):
            a = np.where(self.p == p)[0]
            self.depth[a[np.argsort(-self.pre[a])[limit:]]] = True

    def deal(self, rng):
        quota = self.counts[rng.permutation(T)]
        order = np.argsort(
            -self.value - 1.5 * rng.standard_normal(self.N), kind="stable"
        )
        own = np.full(self.N, -1, "i")
        # Within a position, only the leading remaining player is eligible.
        queues = [list(order[self.p[order] == p][::-1]) for p in range(4)]
        rank = order.argsort()
        for r in range(quota.sum(1).max()):
            for t in range(T) if r % 2 == 0 else reversed(range(T)):
                choices = [
                    (rank[q[-1]], p) for p, q in enumerate(queues) if q and quota[t, p]
                ]
                if choices:
                    p = min(choices)[1]
                    own[queues[p].pop()] = t
                    quota[t, p] -= 1
        assert not quota.any()
        return own

    def cluster(self, own, weight, seed):
        if not weight:
            return own
        rng = np.random.default_rng(seed)
        strength = rng.normal(size=T)
        out = own.copy()
        for p in range(4):
            idx = np.where((own >= 0) & (self.p == p))[0]
            slots = own[idx]
            scores = weight * strength[slots] + np.sqrt(1 - weight**2) * rng.normal(
                size=len(idx)
            )
            out[idx[np.argsort(self.pre[idx])]] = slots[np.argsort(scores)]
        return out

    def waivers(self, own):
        wa = np.full((self.W, 4), -1, "i")
        for p in range(4):
            free = np.where((own < 0) & (self.p == p))[0]
            if len(free):
                e = self.exp[:, free]
                wa[:, p] = free[
                    np.argsort(-e, axis=1, kind="stable")[
                        :, min(len(free), self.wa[p]) - 1
                    ]
                ]
        return wa

    def simulate(
        self, own, wa=None, players=None, target=None, unique=False, exp=None, pts=None
    ):
        if wa is None:
            wa = np.full((self.W, 4), -1, "i")
        if players is None:
            players = target = np.empty(0, "i")
        if exp is None:
            exp = self.exp
        if pts is None:
            pts = self.pts
        B = len(players)
        ownership = np.ascontiguousarray(np.broadcast_to(own, exp.shape), dtype="i")
        assert ownership.shape == pts.shape == self.pts.shape and wa.shape == (
            self.W,
            4,
        )
        assert players.shape == target.shape == (B,)
        assert self.p.shape == self.pre.shape == (self.N,)
        assert self.p.dtype == np.int32 and np.all((self.p >= 0) & (self.p < 4))
        assert all(v.dtype == np.float64 for v in [self.pre, pts, exp])
        assert all(v.dtype == np.int32 for v in [wa, players, target])
        assert np.all((ownership >= -1) & (ownership < T)) and np.all(
            (wa >= -1) & (wa < self.N)
        )
        assert np.all((target >= 0) & (target < T)) and np.all(
            (players >= 0) & (players < self.N)
        )
        started = np.full((self.W, T, 10), -1, "i")
        base = np.empty((self.W, T))
        mx = np.empty_like(base)
        A = np.empty((B, self.W, T))
        Z = np.empty_like(A)
        dm = np.zeros(B)
        lib.lineups(
            self.W,
            self.N,
            int(self.sf),
            B,
            *map(
                arg,
                [
                    self.p,
                    self.pre,
                    pts,
                    exp,
                    ownership,
                    wa,
                    players,
                    target,
                    started,
                    base,
                    mx,
                    A,
                    Z,
                    dm,
                ],
            ),
            int(unique),
        )
        return base, mx, started, A, Z, dm

    def describe(self, own, base, mx, started, wa=None):
        reg = self.reg
        a = base[:reg]
        pf = a.sum(0)
        top = pf.argsort()[-3:]
        share = np.isin(
            np.broadcast_to(own, self.exp.shape)[:reg, self.star], top
        ).mean()
        z = started[:reg]
        depth = ((z >= 0) & self.depth[z]).sum() / T / reg
        pickup = np.nan
        if wa is not None:
            chosen = (z[1:, :, :, None] == wa[1:reg, None, None, :]).any(-1)
            pickup = (chosen & (z[1:] >= 0)).sum() / (reg - 1) / T
        return {
            "avg": a.mean(),
            "sd": a.std(),
            "lo": np.quantile(a, 0.1),
            "hi": np.quantile(a, 0.9),
            "pf": pf.mean(),
            "psd": pf.std(),
            "gap": pf.max() - np.median(pf),
            "span": pf.max() - pf.min(),
            "share": share,
            "depth": depth,
            "pickup": pickup,
            "maxpf": mx[:reg].sum(0).mean(),
            "empty": (z < 0).sum() / T / reg - (0 if self.sf else 2),
        }

    def info(self):
        ids = self.test
        return pd.DataFrame(
            {
                "pid": self.pid[ids],
                "season": self.year,
                "pos": self.pos[ids],
                "pts": self.pts[:, ids].sum(0),
                "g": self.games[:, ids].sum(0),
                "pts_reg": self.pts[: self.reg, ids].sum(0),
                "g_reg": self.games[: self.reg, ids].sum(0),
            }
        )

    def cases(self, seed, count=40):
        rng = np.random.default_rng(self.year)
        for j in range(seed):
            own = self.deal(rng)
            target = rng.integers(0, T, len(self.test)).astype("i")
            opp = fixtures(count, self.reg, rng)
            yield j, own, target, opp


def impacts(A, Z, target, opp, div=None):
    rows = np.arange(len(A))
    a = A[rows, :, target]
    z = Z[rows, :, target]
    out = np.zeros(len(A))
    idx = np.where(np.any(a != z, axis=1))[0]
    for selection in np.array_split(idx, len(idx) // 500 + 1):
        if not len(selection):
            continue

        def win(m, sel=selection):
            return (bracket(m[sel], opp, div)[:, :, 6] == target[sel, None]).mean(1)

        out[selection] = win(Z) - win(A)
    return np.column_stack([(z - a).sum(1), out])


def frame(pool, results):
    df = pool.info()
    df[["d_started", "d_title", "d_maxpf"]] = results
    return df
