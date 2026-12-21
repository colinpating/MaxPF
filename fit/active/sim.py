"""Same insertion, bracket and payoff accounting as the audit, variable league rules."""

import ctypes as ct
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from pre import POS, O

FIT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(FIT / "payout"), str(FIT.parent)]
import replay

# isort: split
from engine import Pool, arg

sys.path.insert(0, str(Path(__file__).resolve().parent))

lib = ct.CDLL(str(O / "custom.so"))
lib.lineups_format.restype = None
lib.bracket_format.restype = None
MONEY = np.array([3700, 1250, 500, 0, 40, 0])


def bracket(table, fx, div):
    T = table.shape[-1]
    assert T == 12
    a = np.ascontiguousarray(table, dtype=float).reshape(-1, table.shape[-2], T)
    assert fx.shape[1:] == (a.shape[1] - 3, T) and div.shape == (T,)
    assert fx.dtype == div.dtype == np.int32 and ((fx >= 0) & (fx < T)).all()
    out = np.empty((len(a), len(fx), 8), "i")
    lib.bracket_format(
        len(a), a.shape[1], len(fx), arg(a), arg(fx), arg(div), 1, arg(out), T
    )
    return out


replay.bracket = bracket


@lru_cache(maxsize=22)
def core(lg, y):
    return Pool(lg, y), dict(np.load(O / f"{lg}{y}.npz"))


class Format:
    def __init__(self, lg, y, T=12, slots=None):
        self.lg, self.y, self.T = lg, y, T
        orig, a = core(lg, y)
        self.source = orig
        self.sf = lg == "sf"
        self.slots = slots or orig.cfg["slots"]
        self.rules = [self.slots.count(k) for k in ["RB", "WR", "TE", "FLEX"]]
        self.n = 1 + sum(self.rules) + int(self.sf)
        self.pos, self.pid, self.pre, self.exp, self.draft = (
            a[k] for k in ["pos", "pid", "pre", "exp", "draft"]
        )
        self.W, self.N = self.exp.shape
        self.reg = self.W - 3
        self.p = np.array([POS.index(x) for x in self.pos], "i")
        self.test = a["loc"][orig.test].astype("i")
        self.pts = np.zeros_like(self.exp)
        self.pts[:, a["loc"]] = orig.raw
        self.legacy = np.zeros_like(self.exp)
        self.legacy[:, a["loc"]] = orig.exp
        self.games = np.zeros_like(self.exp)
        self.games[:, a["loc"]] = orig.games
        self.counts = orig.counts
        self.extra = np.zeros((self.W, T))
        self.div = np.zeros(T, "i")

        assert self.T == 12 and self.n <= 16 and self.slots.count("QB") == 1
        self.format = np.array([self.T, *self.rules, 16], "i")

    def prep(self):
        self.pts = np.ascontiguousarray(self.pts, dtype=float)
        self.exp = np.ascontiguousarray(self.exp, dtype=float)
        self.bypos = [np.where(self.draft & (self.p == j))[0] for j in range(4)]
        self.value = self.pre.copy()
        for j, n in enumerate(
            [self.T * (1 + int(self.sf)), 3 * self.T, 7 * self.T // 2, self.T + 2]
        ):
            self.value[self.p == j] -= np.sort(self.pre[self.bypos[j]])[-n]
        self.value[~self.draft] = -1e5
        self.order = np.argsort(-self.exp, axis=1, kind="stable")
        # Rank season stars by points above a positional starter threshold.
        sums = self.pts[: self.reg].sum(0)
        adj = sums.copy()
        for j, n in enumerate(
            [self.T * (1 + int(self.sf)), self.T * 3, round(3.5 * self.T), self.T + 2]
        ):
            mask = self.p == j
            adj[mask] -= np.sort(sums[mask])[-n]
        self.star = adj.argsort()[-24:]

    def deal(self, seed, rho):
        rng = np.random.default_rng(seed)
        T = self.T
        quota = self.counts[rng.permutation(T)].copy()
        order = np.argsort(-self.value - 1.5 * rng.standard_normal(self.N))
        own = np.full(self.N, -1, "i")
        rank = order.argsort()
        # Keep positional quotas. Use common team strength to correlate slots.
        if rho == -1 or rho <= -6:
            queues = [
                list(order[(self.p[order] == p) & self.draft[order]][::-1])
                for p in range(4)
            ]
            for k in range(quota.sum(1).max()):
                for t in range(T) if k % 2 == 0 else reversed(range(T)):
                    choices = [
                        (rank[q[-1]], p)
                        for p, q in enumerate(queues)
                        if q and quota[t, p]
                    ]
                    if choices:
                        p = min(choices)[1]
                        own[queues[p].pop()] = t
                        quota[t, p] -= 1
            assert not quota.any()
            if rho <= -6:
                # Rebuild by trading a few high draft slots for same-position
                # depth across the league. No NFL outcomes enter the swaps.
                weak = rng.permutation(T)[: 1 + int(rho <= -9)]
                for t in weak:
                    send = order[own[order] == t][: 2 + 2 * ((int(-rho) - 6) % 3)]
                    for i in send:
                        pool = order[
                            (self.p[order] == self.p[i])
                            & (own[order] >= 0)
                            & ~np.isin(own[order], weak)
                        ]
                        if len(pool):
                            j = rng.choice(pool[len(pool) // 2 :])
                            own[i], own[j] = own[j], own[i]
        else:
            skill = rng.standard_normal(T)
            # Asymmetric tail: one or two rebuilding teams can widen spread
            # without making the top team implausibly strong.
            if rho < -1:
                count = int(abs(rho)) // 2
                weak = skill.argsort()[:count]
                skill[:] = 0.0
                skill[weak] = -1.25 if int(abs(rho)) % 2 else -0.75
                rho = 1 / np.sqrt(2)
            for j, ii in enumerate(self.bypos):
                slots = np.repeat(np.arange(T), quota[:, j])
                scores = rho * skill[slots] + np.sqrt(1 - rho * rho) * rng.normal(
                    size=len(slots)
                )
                ix = ii[np.argsort(rank[ii])[: len(slots)]]
                own[ix] = slots[np.argsort(-scores)]
        return own

    def claims(self, own, seed, bids):
        # One-week replacement rentals. Sample without replacement from
        # top available by projected points, with a single recipient per claim.
        rng = np.random.default_rng(seed + 515)
        ownership = np.tile(own, (self.W, 1))
        for w in range(1, self.W):
            ix = self.order[w]
            free = ix[(own[ix] < 0) & (self.exp[w, ix] > 0)]
            k = min(len(free), int(bids * self.T + rng.random()))
            if k:
                chosen = rng.choice(free[: 2 * k], k, replace=False)
                ownership[w, chosen] = rng.integers(0, self.T, k)
        return ownership

    def play(self, own, players=None, target=None, old=False):
        T = self.T
        ownership = np.ascontiguousarray(
            np.broadcast_to(own, self.exp.shape), dtype="i"
        )
        wa = np.full((self.W, 4), -1, "i")
        exp = self.legacy if old else self.exp
        if old:
            for p in range(4):
                free = np.where((own < 0) & (self.p == p))[0]
                wa[:, p] = free[
                    np.argsort(-exp[:, free], axis=1, kind="stable")[
                        :, self.source.wa[p] - 1
                    ]
                ]
        if old:
            self.clone = wa
        if players is None:
            players = target = np.empty(0, "i")
        B = len(players)
        assert (
            (ownership >= -1) & (ownership < T)
        ).all() and target.shape == players.shape == (B,)
        assert np.all((target >= 0) & (target < T)) and np.all(
            (players >= 0) & (players < self.N)
        )
        assert target.dtype == players.dtype == np.int32
        assert self.pts.shape == exp.shape == ownership.shape == (self.W, self.N)
        assert self.p.shape == self.pre.shape == (self.N,)
        started = np.full((self.W, T, 16), -1, "i")
        base = np.empty((self.W, T))
        mx = np.empty_like(base)
        A = np.empty((B, self.W, T))
        Z = np.empty_like(A)
        dm = np.zeros(B)
        lib.lineups_format(
            self.W,
            self.N,
            int(self.sf),
            B,
            *map(
                arg,
                [
                    self.p,
                    self.pre,
                    self.pts,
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
            0,
            arg(self.format),
        )
        A += self.extra
        Z += self.extra
        return base + self.extra, started[:, :, : self.n], A, Z

    def metrics(self, own, table, started, fx, starter_add=None):
        reg = self.reg
        pf = table[:reg].sum(0)
        top = pf.argsort()[-3:]
        share = np.isin(
            np.broadcast_to(own, self.exp.shape)[:reg, self.star], top
        ).mean()
        path = bracket(table, fx, self.div)[0]
        if starter_add is None:
            ix = started[1:reg]
            starter_add = ((ix >= 0) & (own[0, ix] < 0)).sum() / (reg - 1)
        return np.array(
            [
                pf.std(),
                pf.max() - np.median(pf),
                share,
                starter_add,
                pf[path[:, 5]].mean(),
                pf[path[:, 6]].mean(),
                pf.mean(),
                table[:reg].std(),
            ]
        )

    def unit(self, table, fx, amount=1.0):
        # Add exactly one point to one team in one week, average all T*W cases.
        t = np.tile(np.arange(self.T, dtype="i"), self.W)
        a = np.broadcast_to(table, (len(t), *table.shape)).copy()
        b = a.copy()
        b[np.arange(len(t)), np.arange(len(t)) // self.T, t] += amount
        m = replay.impact(a.round(4), b.round(4), t, fx, self.div).mean(0) / amount
        return [100 * m[0], m @ MONEY]


def solve(p, out, seed, rho, bids, draws=150, *, ownership=None):
    from engine import fixtures

    p.prep()
    if ownership is not None and ownership.shape != (draws, p.W, p.N):
        raise ValueError("Expected one weekly ownership grid per draw")
    sums = np.zeros((len(p.test), 6))
    rng = np.random.default_rng(seed)
    residual = p.extra.copy()
    for j in range(draws):
        if ownership is None:
            own = p.claims(p.deal(seed + j, rho), seed + j, bids)
        else:
            own = ownership[j]
        tar = rng.integers(0, p.T, len(p.test), dtype="i")
        if hasattr(p, "template"):
            ix = np.arange(p.T)
            perms = np.tile(ix, (40, 1))
            for g in np.unique(p.div):
                mask = p.div == g
                perms[:, mask] = np.stack([rng.permutation(ix[mask]) for _ in perms])
            fx = perms[
                np.arange(len(perms))[:, None, None],
                p.template[
                    np.arange(p.reg)[None, :, None], perms.argsort(1)[:, None, :]
                ],
            ].astype("i")
            p.extra = sum(
                np.take_along_axis(
                    p.kd[:, s], rng.random((p.W, p.T)).argsort(1), axis=1
                )
                for s in [0, 1]
            )
        else:
            fx = fixtures(40, p.reg, rng)
            p.extra = residual[:, rng.permutation(p.T)]
        _, _, a, b = p.play(own, p.test, tar)
        sums += replay.impact(a.round(4), b.round(4), tar, fx, p.div)
    d = replay.assemble(p.source, sums / draws)
    d.to_csv(out, index=False)
    return d
