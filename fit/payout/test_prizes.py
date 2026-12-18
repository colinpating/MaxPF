"""Synthetic payout tests with no league data."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest


@pytest.fixture
def payout(tmp_path, monkeypatch):
    path = Path(__file__).resolve().parent
    subprocess.run(
        [
            "g++",
            "-O2",
            "-shared",
            "-fPIC",
            path.parent / "replay_audit/replay.cpp",
            "-o",
            tmp_path / "replay.so",
        ],
        check=True,
    )
    monkeypatch.setenv("S", str(tmp_path))
    monkeypatch.syspath_prepend(str(path.parent / "replay_audit"))
    spec = importlib.util.spec_from_file_location("prize_replay", path / "replay.py")
    module = importlib.util.module_from_spec(spec)
    original = sys.path[:]
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.path[:] = original
        for name in ["engine", "real", "score"]:
            if str(path.parent / "replay_audit") in str(
                getattr(sys.modules.get(name), "__file__", "")
            ):
                del sys.modules[name]


def test_third_and_high(payout):
    from engine import fixtures

    fx = fixtures(1, 14, np.random.default_rng(8))
    # Tied regular weeks, seeds in stable index order. Seeds 4 & 3
    # win wildcard, 4 and 2 make final, 3 beats 1 for third.
    a = np.zeros((12, 17, 12))
    a[:, 14, 2:4] = 1
    a[:, 15, [1, 3]] = 1
    a[:, 16, 2] = 5
    a[:, 16, 3] = 2
    tar = np.arange(12)
    prizes = payout.earned(a, tar, fx, None)
    np.testing.assert_array_equal(prizes[:, :3].argmax(0), [3, 1, 2])
    np.testing.assert_allclose(prizes.sum(0), [1, 1, 1, 6, 14, 3])
    np.testing.assert_allclose(prizes[:, 4], 14 / 12)
    # Flip only the consolation final.
    b = a.copy()
    b[:, 16, 0] = 7
    diff = payout.impact(a, b, tar, fx, None)
    assert diff[0, 2] == 1 and diff[2, 2] == -1
    assert np.count_nonzero(diff[:, :5]) == 2


def test_calendar_and_deltas(payout):
    from engine import fixtures

    rng = np.random.default_rng(32)
    fx = fixtures(17, 13, rng)
    a = np.broadcast_to(rng.random((16, 12)), (12, 16, 12))
    tar = np.arange(12)
    prizes = payout.earned(a, tar, fx, None)
    np.testing.assert_allclose(prizes.sum(0), [1, 1, 1, 6, 13, 3])
    np.testing.assert_allclose(
        prizes[:, [0, 1, 2, 4]].sum(0) @ [3700, 1250, 500, 40], 5970
    )
    b = a.copy()
    b[:, 15, 3] += 2
    np.testing.assert_allclose(
        payout.impact(a, b, tar, fx, None), -payout.impact(b, a, tar, fx, None)
    )
