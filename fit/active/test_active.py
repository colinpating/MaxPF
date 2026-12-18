"""No API requests, identities, or private data in these checks."""

import ctypes as ct
import importlib.util
import subprocess
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent


def test_filters(tmp_path, monkeypatch):
    for k in ["S", "C"]:
        monkeypatch.setenv(k, str(tmp_path))
    spec = importlib.util.spec_from_file_location("screen", HERE / "discover.py")
    screen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(screen)

    def matches(sf, n, bn, flex):
        slots = (
            ["QB", "RB", "RB", "WR", "WR", "TE"]
            + ["FLEX"] * flex
            + (["SUPER_FLEX"] if sf else ["K", "DEF"])
            + ["BN"] * bn
        )
        return screen.candidate(
            {
                "total_rosters": n,
                "roster_positions": slots,
                "settings": {"type": 2},
                "scoring_settings": {"rec": 0.5},
            }
        )

    for sf in [0, 1]:
        for teams in [10, 12, 14]:
            for bn in range(7, 15):
                for flex in range(6):
                    expected = (
                        teams == 12
                        and abs(bn - (11 - sf)) <= 2
                        and abs(flex - (2 + sf)) <= 1
                    )
                    assert matches(sf, teams, bn, flex) == expected


@pytest.fixture(scope="module")
def kernel(tmp_path_factory):
    file = tmp_path_factory.mktemp("replay") / "replay.so"
    subprocess.run(
        [
            "g++",
            "-O2",
            "-fPIC",
            "-shared",
            HERE.parent / "replay_audit/replay.cpp",
            "-o",
            file,
        ],
        check=True,
    )
    return ct.CDLL(str(file))


def ptr(a):
    return ct.c_void_p(a.ctypes.data)


def test_sizes_are_stateless(kernel):
    for t in [12, 10, 14, 12]:
        x = np.tile(np.arange(t, dtype=float), (17, 1))
        opp = np.tile(np.arange(t, dtype="i")[::-1], (14, 1))
        div = np.zeros(t, "i")
        out = np.empty(8, "i")
        kernel.bracket_format(1, 17, 1, *map(ptr, [x, opp, div]), 1, ptr(out), t)
        assert out[6] == t - 1
        if t == 12:
            old = out.copy()
            kernel.bracket(1, 17, 1, *map(ptr, [x, opp, div]), 1, ptr(out))
            np.testing.assert_array_equal(old, out)


def test_projection_only_and_flex(kernel):
    pos = np.array([0, 0, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3], "i")
    projections = np.array([10, 9, 8, 7, 5, 8, 7, 6, 4, 8, 6, 2], float)
    own = np.zeros(12, "i")
    wa = np.full(4, -1, "i")
    rules = np.array([12, 2, 3, 2, 2, 16], "i")
    for result in [np.zeros(12), np.arange(12, dtype=float) * 50]:
        ix = np.full((12, 16), -1, "i")
        base = np.zeros(12)
        mx = base.copy()
        blank = np.empty(0)
        kernel.lineups_format(
            1,
            12,
            1,
            0,
            *map(
                ptr,
                [
                    pos,
                    projections,
                    result,
                    projections,
                    own,
                    wa,
                    blank,
                    blank,
                    ix,
                    base,
                    mx,
                    blank,
                    blank,
                    blank,
                ],
            ),
            0,
            ptr(rules),
        )
        np.testing.assert_array_equal(sorted(ix[0, :11]), np.arange(11))
        assert ix[0, 11] == -1 and base[0] == sum(result[:11])
