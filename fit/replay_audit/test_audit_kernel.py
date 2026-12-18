"""No historical or private inputs needed for the kernel checks."""

import importlib.util
import json
import os
import subprocess
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from maxpf.lineup import best_and_started, count_vectors, parse_slots

D = Path(__file__).resolve().parent


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    scratch = tmp_path_factory.mktemp("kernel")
    subprocess.run(
        [
            "g++",
            "-O2",
            "-shared",
            "-fPIC",
            D / "replay.cpp",
            "-o",
            scratch / "replay.so",
        ],
        check=True,
    )
    spec = importlib.util.spec_from_file_location("audit", D / "engine.py")
    engine = importlib.util.module_from_spec(spec)
    with patch.dict(os.environ, S=str(scratch)):
        spec.loader.exec_module(engine)
    return engine


def mock(sim, sf, positions):
    p = sim.Pool.__new__(sim.Pool)
    p.sf = sf
    p.p = np.array(positions, "i")
    p.W, p.N = 17, len(p.p)
    p.pre = np.arange(p.N, dtype=float)
    return p


@pytest.mark.parametrize("sf", [True, False])
def test_lineup(sim, sf):
    rng = np.random.default_rng(611)
    p = mock(sim, sf, np.repeat(np.arange(4), [4, 9, 11, 4]))
    pool = np.zeros(p.N, "i")
    p.pts = rng.random((17, p.N)) * 25
    p.exp = rng.random(p.pts.shape) * 20
    p.pts[p.exp < 4] = 0
    p.exp[p.exp < 4] = 0
    actual, maxpf, chosen, *_ = p.simulate(pool)
    name = "superflex" if sf else "1qb"
    slots = parse_slots(
        json.loads((D.parent / "leagues" / (name + ".json")).read_text())["slots"]
    )
    ids = {pos: np.flatnonzero(p.p == i) for i, pos in enumerate(sim.POS)}
    combos = count_vectors(slots, {k: len(v) for k, v in ids.items()})
    best, started = best_and_started(p.pts, p.exp, ids, slots, combos)
    np.testing.assert_allclose(maxpf[:, 0], best)
    np.testing.assert_allclose(actual[:, 0], started)
    assert np.all(chosen[:, 1:] == -1)
    assert (maxpf[:, 0] > actual[:, 0]).any()


def test_counterfactual(sim):
    # QB 0 is owned by team 0, QB 1 is both the donor fallback and waiver.
    p = mock(sim, True, [0, 0])
    p.pts = p.exp = np.tile([12.0, 8.0], (17, 1))
    wa = np.full((17, 4), -1, "i")
    wa[:, 0] = 1
    cases = (np.array([0, -1]), wa, np.array([0, 0, 1], "i"), np.array([0, 1, 1], "i"))
    _, _, _, A, B, dm = p.simulate(*cases)
    np.testing.assert_array_equal(dm, [14 * 4, 14 * 12, 14 * 8])
    assert (A[0, :, 0] == 16).all() and (B[0, :, 0] == 20).all()
    assert (B[1, :, 0] == 16).all() and (B[1, :, 1] == 20).all()
    *_, dm = p.simulate(*cases, unique=True)
    np.testing.assert_array_equal(dm, [14 * 12, 14 * 12, 0])


@pytest.mark.parametrize("reg", [13, 14])
def test_fixtures(sim, reg):
    fx = sim.fixtures(5, reg, np.random.default_rng(9))
    assert (np.take_along_axis(fx, fx, axis=2) == np.arange(12)).all()
    assert (fx[:, 11:] == fx[:, : reg - 11]).all()
    assert (fx != np.arange(12)).all()
    assert np.unique(fx[0, :11, 2]).size == 11
    a = np.zeros((reg + 3, 12))
    # Seed order 0..11 by stable tiebreak. Seed 6 upsets 3, 2 and 1.
    a[reg:, 5] = 1
    path = sim.bracket(a, fx)[0, 0]
    assert list(path) == [0, 1, 2, 3, 4, 5, 5, 0]
    div = np.repeat([1, 2], 6)
    path = sim.bracket(a, fx, div)[0, 0]
    assert list(path) == [0, 6, 1, 2, 3, 4, 0, 6]
