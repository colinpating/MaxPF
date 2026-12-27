"""Common draws for the payout replay and the weekly roster comparisons."""
import ctypes
import functools
import math
from pathlib import Path
import subprocess
import tempfile

import numpy as np

SEED = 271208
RATE = .08
PRIZES = np.array([3700., 1250., 500., 40.])
DIVISIONS = [1, 2, 2, 1, 2, 1, 1, 2, 1, 1, 2, 2]
# Fitted NFL points-above-replacement conversion in fit/ktc/one_method.py.
PAR = {True: .07638186891264563, False: .08651532757130254}


@functools.lru_cache(maxsize=1)
def simulator():
    with tempfile.TemporaryDirectory() as tmp:
        so = Path(tmp) / "cash.so"
        args = ["c++", "-std=c++17", "-O3", "-fPIC", "-shared", str(Path(__file__).with_name("cash.cpp")), "-o", str(so)]
        if subprocess.run(args + ["-fopenmp"], capture_output=True).returncode:
            subprocess.run(args, check=True)
        run = ctypes.CDLL(str(so)).run
    run.argtypes = [ctypes.c_int] * 3 + [ctypes.c_double] * 2 + [ctypes.c_void_p] * 9
    run.restype = None
    return run


def draws(sf, paths, years, seed, uncertainty=1.):
    rng = np.random.default_rng(seed)
    # Same round-robin rotation as nextseason.round_robin, shuffled per year.
    order = rng.random((paths, years, 12)).argsort(-1).astype(np.int32)
    schedule = np.empty((paths, years, 14, 12), dtype=np.int32)
    for w in range(14):
        schedule[:, :, w, ::2] = order[:, :, :6]
        schedule[:, :, w, 1::2] = order[:, :, :5:-1]
        order[:, :, 1:] = np.roll(order[:, :, 1:], 1, axis=-1)
    noise = rng.standard_normal((paths, years, 18, 12))
    noise[:, :, :17] *= 24 if sf else 23
    season = rng.standard_normal((paths, years, 1, 12))
    noise[:, :, :17] += season * (11.5 if sf else 9.5)
    # Only ordering matters for non-playoff MaxPF. The common bench
    # advantage cancels, leaving a team-specific regular-season residual.
    noise[:, :, 17] *= 81.14 if sf else 71.32
    noise *= uncertainty
    return noise, schedule


def sample(pools, sf, *, paths=16384, seed=SEED, divisions=None, rights=None, curves=None,
           weighted=None, scenario=None, conversion=1., uncertainty=1.):
    rows, years, teams, fields = pools.shape
    if not (teams == 12 and fields == 14 and years in (1, 5) and rows and 1 < paths <= 200000):
        raise ValueError("Invalid simulation shape")
    if divisions is None:
        divisions = [0] * 12 if sf else DIVISIONS
    div = np.array(divisions, dtype=np.int32)
    if div.shape != (12,) or not (np.all(div == 0) or (np.all(div > 0) and len(set(div)) == 2)):
        raise ValueError("Expected two divisions or none")
    if years == 1:
        rights = np.zeros(1, np.int32)
        curves = np.zeros(1)
        weighted = pools
    else:
        if rights.shape != (rows, 5, 12, 256) or curves.shape != (5, 5, 12, 5):
            raise ValueError("Missing draft years")
        # Check the sparse draft indices before passing them to the compiled loop.
        for h in range(5):
            for offset, width in ((0, 3), (128, 2)):
                records = rights[:, h, :, offset:offset+128].reshape(-1, 128)
                counts = records[:, 0]
                if counts.min() < 0 or counts.max() > 127 // width:
                    raise ValueError("Too many draft entries")
                n = int(counts.max())
                if n:
                    data = records[:, 1:1+width*n].reshape(-1, n, width)[np.arange(n) < counts[:, None]]
                    if (data.min() < 0 or data[:, -1].max() >= 12 or data[:, -2].max() >= 5
                            or (width == 3 and (data[:, 0].min() < 1 or data[:, 0].max() > h))):
                        raise ValueError("Invalid draft entry")
    if not math.isfinite(conversion) or conversion <= 0:
        raise ValueError("Invalid points conversion")
    if weighted.shape != pools.shape or any(np.any((p[..., 1] < 0) | (p[..., 1] > 4)) for p in (weighted, pools)):
        raise ValueError("Check tail or flex")
    noise, schedule = scenario if scenario is not None else draws(sf, paths, years, seed, uncertainty)
    if noise.shape != (paths, years, 18, 12) or schedule.shape != (paths, years, 14, 12):
        raise ValueError("Wrong path count")
    if schedule.min() < 0 or schedule.max() >= 12:
        raise ValueError("Invalid opponent")
    blocks = math.ceil(paths / 256)
    length = blocks * rows * teams * 4
    out = np.zeros(length + paths * teams)
    arrays = [pools, rights, curves, weighted, noise, schedule, div, PRIZES, out]
    for i, a in enumerate(arrays):
        if not a.flags.c_contiguous or a.dtype != (np.int32 if i in (1, 5, 6) else np.float64) or not np.isfinite(a).all():
            raise ValueError("Non-contiguous or invalid array")
    simulator()(rows, paths, years, 17 * 37 * PAR[sf] * conversion, RATE, *(a.ctypes.data for a in arrays))
    totals = out[:length].reshape(blocks, rows, teams, 4).sum(0) / paths
    mean = totals[:, :, :3]
    budget = (PRIZES[:3].sum() + 14 * PRIZES[3]) * sum((1 + RATE)**-h for h in range(years))
    if not np.allclose(mean[:, :, :2].sum((1, 2)), budget, rtol=0, atol=1e-6):
        raise ValueError("Prize pool did not balance")
    delta = (mean - mean[:1]).sum(2)
    se = np.sqrt(np.maximum(0, totals[:, :, 3] - delta**2) / (paths - 1))
    return mean, se


def expected(points, *, sf, paths=16384, seed=SEED, divisions=None, **kwargs):
    """Season lineup dollars by roster -> expected prize dollars by roster."""
    points = np.asarray(points, dtype=float)
    if points.ndim != 2 or points.shape[1] != 12:
        raise ValueError("Expected one column per team")
    pools = np.zeros((len(points), 1, 12, 14))
    pools[:, 0, :, 0] = points
    if divisions is not None and len(set(divisions)) <= 1:
        divisions = [0] * 12
    return sample(pools, sf, paths=paths, seed=seed, divisions=divisions, **kwargs)[0].sum(2)
