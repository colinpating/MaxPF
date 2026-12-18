"""Cross-check score arrays and titles on identical random draws."""

import os
import runpy
import sys

import numpy as np
from engine import PATH, Pool, T, bracket


def verify(lg, year, n):
    p = Pool(lg, year)
    os.environ.update(
        CL_SEASONS="2015,2026",
        CL_WAIVERS="1",
        CL_WAIVER_RANK=",".join(
            f"{k}:{v}" for k, v in zip(["QB", "RB", "WR", "TE"], p.wa)
        ),
    )
    sys.argv = [
        "calibrate_levels",
        os.environ["RAW"],
        str(PATH),
        str(PATH / (lg + ".json")),
        str(PATH / "unused"),
        str(n),
        "40",
    ]
    ns = runpy.run_path(str(PATH / "old/fit/calibrate_levels.py"))
    if year >= 2024:
        ns["S_IDX"].at[("00-0038590", year), "position"] = "TE"

    def pairs():
        for _, own, target, opp in p.cases(n):
            _base, _mx, _started, A, Z, _dm = p.simulate(
                own, p.waivers(own), p.test, target
            )
            yield A, opp
            yield Z, opp

    pair = pairs()

    def check(a, opp, reg):
        b, generated = next(pair)
        assert np.array_equal(opp, generated)
        ret = ns["champions"](a, opp, reg)
        trial = bracket(a, opp, np.full(T, -1, "i"))[:, :, 6]
        if not np.array_equal(a, b):
            np.testing.assert_allclose(a, b, atol=1e-10)
        if not np.array_equal(ret, trial):
            raise AssertionError("Brackets differ on identical scoring")
        return ret

    ns["run_season"].__globals__["champions"] = check
    result = ns["run_season"](year)
    result.to_csv(PATH / f"gold_{lg}{year}.csv", index=False)


if __name__ == "__main__":
    verify(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
