"""Reprice only young QBs, including the contribution of year five to the hybrid."""

import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit

HERE = Path(__file__).resolve().parent
K = HERE.parent / "ktc"
sys.path[:0] = [str(K), str(HERE.parent / "absence")]
import book
import one_method as om
from career_model import extend
from credibility import weekly_weight
from prospect_years import future

from roles import PEN, Y

W = book.W
SPEC = json.loads((HERE.parent / "blend/frozen.json").read_text())["winner"]
LEVEL = [0.125, 0.25, 0.5, 0.75, 1.0]
JOBS = [("live", 0.0)] + [
    (f"{method}{pen}", a) for method in ["job", "direct"] for pen in PEN for a in LEVEL
]
FORMATS = ["sf", "1qb"]


def panel(stage, lg):
    end = 2015 if stage == "early" else 2025
    if stage != "early":
        assert (HERE / "frozen.json").exists()
    _, v = book.load(stage)
    y = pd.concat(
        [pd.read_parquet(book.E / f"peer4-{end}-{p}.parquet") for p in om.POS],
        ignore_index=True,
    )
    y = y[y.lg.eq(lg)].copy()
    assert np.isfinite(book.arr(y, "p")).all()
    np.testing.assert_allclose(
        y.weight, np.where(y.linked, weekly_weight(y.pos, y.career, y.exp, 14, SPEC), 0)
    )
    y[[f"base{i}" for i in range(5)]] = book.arr(y, "n") + y.weight.values[:, None] * (
        book.arr(y, "p") - book.arr(y, "n")
    )
    picks = pd.read_parquet(book.E / f"picks4-{stage}.parquet")
    peers = pd.concat(
        [
            v[v.lg == lg].assign(kind="vet"),
            y.assign(kind="young"),
            picks[picks.lg == lg].assign(kind="pick"),
        ],
        ignore_index=True,
    )
    peers = peers[peers.t >= (2009 if stage == "early" else 2016)].reset_index(
        drop=True
    )
    assert not peers.duplicated(book.KEY).any()
    if stage == "early":
        mark = pd.concat([pd.read_parquet(Y / f"2015-{p}.parquet") for p in om.POS])
    else:
        mark = pd.read_parquet(
            Path(os.environ["T"]) / "week-17.parquet", filters=[("t", "=", 2025)]
        )
        assert mark.closed.all()
        mark["mark"] = book.arr(mark, "v") @ W
    mark = mark[mark.lg.eq(lg)].set_index("player_id").mark
    assert mark.index.is_unique
    peers["pid"] = peers.player_id.where(peers.kind.ne("pick"), peers.id)
    assert peers.pid.notna().all()
    peers["marked"] = peers.pid.isin(mark.index)
    peers["balance"] = peers.pid.map(mark).fillna(0) * 1.08 ** (peers.t - end)
    for col in ["cash", "other"]:
        pieces = []
        for t, g in peers.groupby("t"):
            # Frozen book stores only five years. Append every later cash season.
            n = min(5, end - t)
            values = book.arr(g, col)[:, :n]
            assert np.isfinite(values).all()
            x = values @ W[:n]
            for yr in range(t + 6, end + 1):
                if yr < 2015:
                    source = Path(os.environ["OLD"]) / f"{lg}{yr}.csv"
                elif col == "cash" or stage == "early":
                    source = K / f"replay_payout_{lg}.csv"
                else:
                    source = (
                        Path(os.environ["REDRAW"])
                        / ("correct" if lg == "sf" else "clean")
                        / f"{lg}_54000.csv"
                    )
                u = pd.read_csv(source)
                m = u[u.season.eq(yr)].set_index("pid").cash
                assert m.index.is_unique and len(m)
                x += g.pid.map(m).fillna(0).values / 37 * 1.08 ** (t + 1 - yr)
            pieces.append(pd.Series(x, index=g.index))
        peers["paid" + col] = pd.concat(pieces)
    d = peers[(peers.kind == "young") & peers.pos.eq("QB")].reset_index(drop=True)
    d = d.astype({"linked": bool, "entry": int, "year": int, "tier": int})
    return d, peers


def now(lg):
    o = pd.read_csv(
        K / "current" / ("dynasty_title" + ("_1qb" if lg == "1qb" else "") + ".csv")
    )
    board = pd.read_csv(K / "current/prospect_recent.csv")
    b, whole = om.panel(14, o, expanded=True, prospects=board)
    b = b[(b.g + b.prev >= 4) | ((b.t == 2026) & b.player_id.isin(board.player_id))]
    k = om.rate(whole, lg)
    beta = om.discounts(b, lg, k)["QB"]
    from unittest.mock import patch

    original = om.fit
    co = []

    def keep(*args):
        v = original(*args)
        co.append(v)
        return v

    with patch.object(om, "fit", keep):
        _, fifth = om.project(b[b.pos == "QB"], lg, with_fifth=True)
    d = (
        b[(b.pos == "QB") & (b.t == 2026) & (b.h == 1) & b.exp.between(0, 2)]
        .copy()
        .reset_index(drop=True)
    )
    m = d.iloc[:1].assign(h=5)
    scale = (
        fifth.loc[m.player_id.iloc[0], "margin"]
        / expit(om.design(m, om.RULE[lg][0], "QB") @ co[3])[0]
    )
    pars = {
        (lg, 2026): (
            np.array(co),
            scale,
            k,
            beta,
            json.loads((K / "adjacent.json").read_text())[lg],
        )
    }
    d["year"] = d.exp + 1
    d["entry"] = 2026 - d.exp
    d["linked"] = d.player_id.isin(board.player_id)
    d["weight"] = d.player_id.map(o.set_index("player_id").prior_weight).fillna(0)
    sh = json.loads((K / f"rookie_shares_{lg}.json").read_text())["shares"]["QB"][
        "share"
    ]
    tab = board.set_index("player_id")
    for j in range(5):
        d["base" + str(j)] = d.player_id.map(o.set_index("player_id")[om.YEARS[j]])
        d["p" + str(j)] = [
            future(tab.loc[i], lg, 2027 + j, sh) if i in tab.index else 0
            for i in d.player_id
        ]
    return d, pars


def state(d, lg, coef, scale, relief):
    r = om.RULE[lg][0]
    z = d.loc[d.index.repeat(5)].copy()
    z["h"] = np.tile(np.arange(1, 6), len(d))
    if relief:
        dropped = z.relief.clip(upper=z.g)
        z[r] = (z[r] * z.n - z.points_off).clip(lower=0) / (z.n - dropped).clip(
            lower=0.01
        )
        z["now" + r] = (z["now" + r] * z.g - z.points_off).clip(lower=0) / (
            z.g - dropped
        ).clip(lower=0.01)
        z["n"] = (z.n - dropped).clip(lower=0)
    v = expit(om.design(z, r, "QB") @ coef.T).reshape(len(d), 5, 4)
    play, game, hit, margin = v.transpose(2, 0, 1)
    return play, 1 + 16 * game, hit, scale * margin


def reprice(d, lg, pars, jobs, relief):
    old, g, hit, m = state(d, lg, *pars[:2], relief)
    k, beta, cfg = pars[2:]
    natural = old * g
    exposure = np.stack(
        [
            natural
            if name == "live"
            else natural * (1 - a)
            + a * np.column_stack([d[f"{name}_{h}"] for h in range(1, 6)])
            for name, a in jobs
        ]
    )

    # Allocate a change in exposure with a common shift in the log odds
    # of participating and playing the other games, keeping their product exact.
    def solve():
        from scipy.special import logit

        p = logit(old)
        q = logit((g - 1) / 16)
        left = np.full_like(exposure, -30.0)
        right = -left
        for _ in range(48):
            x = (left + right) / 2
            lo = expit(p + x) * (1 + 16 * expit(q + x)) < exposure
            left = np.where(lo, x, left)
            right = np.where(lo, right, x)
        return expit(p + x), 1 + 16 * expit(q + x)

    play, active = solve()
    np.testing.assert_allclose(play * active, exposure, atol=1e-8)
    par = exposure * hit * m
    v = par * k
    v *= 1 + beta * np.maximum(0, 1 - v / 2)
    if cfg:
        r = d[["pos", "age", "player_id"]].copy()
        r = r.assign(age=r.age + 1, hit=hit[:, -1], margin=m[:, -1])
        u = pd.concat([r] * len(jobs), ignore_index=True)
        u = u.assign(
            survival=play[:, :, -1].ravel(),
            games_if_active=active[:, :, -1].ravel(),
            par=par[:, :, -1].ravel(),
            k=k,
            beta=beta,
            live=(v @ W).ravel(),
        )
        scale, _ = extend(u, cfg)
        v *= scale.reshape(len(jobs), len(d), 1)
    return v, exposure


class Panel:
    def __init__(self, stage, lg, jobs):
        self.lg = lg
        self.stage = stage
        if stage == "now":
            d, pars = now(lg)
        else:
            d, self.peers = panel(stage, lg)
            with (Y / f"{stage}.pkl").open("rb") as f:
                pars = pickle.load(f)
        roles = pd.read_parquet(Y / f"roles-{stage}.parquet")
        one = roles[roles.h == 1].copy()
        for key in [n for n in roles if n.startswith(("direct", "job", "opener"))] + [
            "actual",
            "actual_starts",
        ]:
            one = one.merge(
                roles.pivot(index=book.KEY, columns="h", values=key).add_prefix(
                    key + "_"
                ),
                on=book.KEY,
            )
        self.d = d = d.merge(one, on=book.KEY, how="left", validate="1:1")
        self.ok = d.starter.notna().to_numpy()
        for col in ("relief", "points_off", "starts", "unit15", "unit35"):
            d[col] = d[col].fillna(0)
        self.prior = book.arr(d, "p")
        self.base = book.arr(d, "base")
        self.old = d.weight.to_numpy()
        self.jobs = jobs
        self.nfl = np.zeros((2, len(jobs), len(d), 5))
        self.games = np.zeros((len(jobs), len(d), 5))
        for t, a in d[self.ok].groupby("t"):
            for relief in (False, True):
                v, g = reprice(a, lg, pars[lg, t], jobs, relief)
                self.nfl[int(relief)][:, a.index] = v
                if not relief:
                    self.games[:, a.index] = g
        self.prior[d.year.eq(3), 4] = self.nfl[0, 0, d.year.eq(3), 4]
        current = self.nfl[0, 0] + self.old[:, None] * (self.prior - self.nfl[0, 0])
        np.testing.assert_allclose(current[self.ok], self.base[self.ok], atol=0.000001)
        print(
            lg,
            len(d),
            "reproduced",
            sum(self.ok),
            "missing role held fixed",
            sum(~self.ok),
            flush=True,
        )

    def predict(self, a, b):
        j = self.jobs.index(tuple(b))
        d = self.d
        nfl = self.nfl[0, j]
        wt = self.old
        if a:
            unit, family, rate, cap, relief, strength = a
            evidence = (
                d.starts
                if unit == "starts"
                else (
                    d[unit]
                    if unit.startswith("unit")
                    else 0.5 * (d.starts + d["unit" + unit])
                )
            )
            score = (
                evidence.values * rate / 16 * (d.pick.clip(1, 300).values / 100) ** cap
            )
            proposed = 1 / (1 + score) if family == "precision" else np.exp(-score)
            wt = np.where(d.linked, wt + strength * (proposed - wt), 0.0)
            if relief:
                nfl = nfl + strength * (self.nfl[1, j] - nfl)
        result = nfl + wt[:, None] * (self.prior - nfl)
        mask = d.year.eq(3).to_numpy()
        result[mask, 4] = nfl[mask, 4]
        result[~self.ok] = self.base[~self.ok]
        if not a and j == 0:
            result = self.base.copy()
        assert np.isfinite(result).all() and result.min() >= -1e-7
        return result, wt, self.games[j]


if __name__ == "__main__":
    for lg in FORMATS:
        Panel(sys.argv[1], lg, JOBS)
