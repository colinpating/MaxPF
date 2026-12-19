"""Smooth realized cash ratios, with optional age constraints and leave-player-out support."""

from itertools import product
import numpy as np
from scipy.optimize import isotonic_regression

AGES = np.arange(16, 60)
REPAIRS = list(product((1, 2, 4), (50, 200), ("isotonic", "peak"), (0.03, 0.05)))
BASE = (1, 50, "none", 0)


def totals(train, pos, ids):
    # One age vector per distinct player. Subtract the subject in every parent too.
    idx = {pid: i for i, pid in enumerate(ids)}
    own = train.player_id.map(idx).fillna(-1).astype(int).to_numpy() + 1
    mass = np.zeros((len(idx) + 1, len(AGES), 2))
    where = train.pos == pos
    y = train[["y5", "y10"]].to_numpy()
    np.add.at(mass, (own[where], train.age[where].astype(int) - 16), y[where])
    pool = mass.sum(0) - mass[1:]
    allpos = np.zeros((len(idx) + 1, 2))
    np.add.at(allpos, own, y)
    whole = allpos.sum(0) - allpos[1:]
    return pool, whole[:, 1] / whole[:, 0]


def curves(mass, league, recipe):
    width, prior, shape, cap = recipe

    def ratio(z, parent):
        x, y = z[..., 0], z[..., 1]
        return np.maximum(
            0,
            np.where(x > 0, (y + prior * parent) / (np.maximum(0, x) + prior), parent),
        )

    kernel = np.exp(-0.5 * ((AGES[:, None] - AGES) / width) ** 2)
    local = np.einsum("ab,nbc->nac", kernel, mass)
    parent = ratio(mass.sum(1), league)
    raw = ratio(local, parent[:, None]) / league[:, None]
    if shape == "none":
        return raw
    x = np.log(raw.clip(min=0.01))
    if shape == "isotonic":
        x = np.stack(
            [
                isotonic_regression(
                    row, weights=np.maximum(0, w) + 1, increasing=False
                ).x
                for row, w in zip(x, local[:, :, 0])
            ]
        )
    elif shape == "peak":
        # Extend the supported peak backwards, prevent rebounds beyond it.
        peak = np.argmax(x, axis=1)
        x = np.where(
            np.arange(len(AGES))[None, :] < peak[:, None], x.max(1)[:, None], x
        )
        x = np.minimum.accumulate(x, axis=1)
    else:
        raise ValueError(shape)
    # Smallest non-increasing majorant with the specified maximum annual decline.
    ramp = np.arange(len(AGES)) * np.log1p(-cap)
    return np.exp(np.maximum.accumulate(x - ramp, axis=1) + ramp)


def ratios(tr, g, options):
    out = {opt: np.ones(len(g)) for opt in options}
    for pos, z in g.reset_index(drop=True).groupby("pos"):
        ids, inv = np.unique(z.player_id, return_inverse=True)
        mass, league = totals(tr, pos, ids)
        for opt in options:
            out[opt][z.index] = curves(mass, league, opt)[inv, z.age.astype(int) - 16]
    return out
