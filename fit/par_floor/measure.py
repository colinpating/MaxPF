"""Instrument the existing 150 × 40 matched simulations. No exports of raw pools."""

import ctypes
import os
import sys
from pathlib import Path

import numpy as np

FIT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(FIT / "active"), str(FIT / "ktc")]
import colin
import one_method as om
import sf_correct
import sim

B = Path(os.environ["B"])
record = ctypes.CDLL(str(B / "starts.so")).record
record.restype = None


class Log(sim.Format):
    def claims(self, own, seed, bids):
        if self.sf:
            return sf_correct.deal(self.ref, seed, "move:0.2:0.4")
        return super().claims(own, seed, bids)

    def play(self, own, players, target):
        z = super().play(own, players, target)
        record(
            self.W,
            self.N,
            int(self.sf),
            len(players),
            *map(
                sim.arg,
                [
                    self.p,
                    self.exp,
                    np.ascontiguousarray(
                        np.broadcast_to(own, self.exp.shape), dtype="i"
                    ),
                    players,
                    target,
                    self.starts,
                    self.format,
                ],
            ),
        )
        self.delta += (z[3] - z[2])[np.arange(len(players)), :, target]
        return z


def run(lg, y):
    p = Log(lg, y)
    if p.sf:
        p.ref = sim.Format(lg, y)
        p.ref.prep()
    else:
        colin.calendar(p)
        p.kd = colin.ancillary(y, p.W)
    p.starts = np.zeros((len(p.test), p.W))
    p.delta = np.zeros_like(p.starts)
    d = sim.solve(p, B / "tmp.csv", 50173 + y * 251, 0.1, 0.2 if p.sf else 0.3)
    assert (p.pid[p.test] == d.pid).all()
    truth = om.replay_points(lg).xs(y, level=1).loc[d.pid].values * 37
    np.testing.assert_allclose(truth, d.cash, atol=1e-7)
    pts = p.pts[:, p.test].T
    games = p.games[:, p.test].T
    bar = d.pos.map(om.LV[om.RULE[lg][0]]).values[:, None]
    np.testing.assert_allclose(games.sum(1), d.g)
    np.testing.assert_allclose(pts.clip(min=0).sum(1), d.pts, atol=1e-6)
    d["signed"] = d.pts - d.g * bar.ravel()
    d["seasonal"] = d.signed.clip(0)
    d["weekly"] = np.maximum(0, pts - bar).sum(1)
    d["start"] = ((pts - bar) * p.starts).sum(1) / 150
    d["starts"] = p.starts.sum(1) / 150
    d["marginal"] = p.delta.sum(1) / 150
    for name, x in [("start", (pts - bar) * p.starts), ("marginal", p.delta)]:
        d[name + "reg"] = x[:, : p.reg].sum(1) / 150
        d[name + "post"] = x[:, p.reg :].sum(1) / 150
    d["ppg"] = d.pts / d.g
    d["sd"] = np.sqrt(
        ((pts.clip(min=0) - d.ppg.values[:, None]) ** 2 * games).sum(1) / d.g
    )
    d["raw_signed"] = pts.sum(1) - d.g * bar.ravel()
    d["shortfall"] = (np.minimum(0, pts - bar) * p.starts).sum(1) / 150
    d["bust"] = ((pts < bar) * p.starts).sum(1) / 150
    projected = p.exp[:, p.test].T >= bar
    d["trusted"] = (projected * p.starts).sum(1) / 150
    d["trusted_bust"] = ((pts < bar) * projected * p.starts).sum(1) / 150
    d["trusted_loss"] = (np.minimum(0, pts - bar) * projected * p.starts).sum(1) / 150
    np.testing.assert_allclose(
        d["start"], d.shortfall + (np.maximum(0, pts - bar) * p.starts).sum(1) / 150
    )
    assert (p.starts <= 150).all()
    d.to_pickle(B / f"{lg}{y}.pkl")
    print(lg, y, len(d), flush=True)


if __name__ == "__main__":
    for y in range(2015, 2026):
        for lg in ("sf", "1qb"):
            if not (B / f"{lg}{y}.pkl").exists():
                run(lg, y)
