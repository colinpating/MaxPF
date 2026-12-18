"""Freeze only the NFL-player responses from the fitted clean payout simulation."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd


def export(source, target):
    for league in ("sf", "1qb"):
        d = pd.read_csv(source / f"{league}_base.csv")
        assert len(d) == 6318 and not d.duplicated(["pid", "season"]).any()
        assert d.pid.str.fullmatch(r"00-\d{7}").all()
        assert set(d.season) == set(range(2015, 2026))
        value = 3700 * d["first"] + 1250 * d.second + 500 * d.third + 40 * d.high
        np.testing.assert_allclose(value, d.cash, atol=1e-7)
        np.testing.assert_allclose(value, d.payout * 3700, atol=1e-7)
        d[["pid", "season", "cash"]].sort_values(["season", "pid"]).to_csv(
            target / f"replay_payout_{league}.csv", index=False, float_format="%.12f"
        )


if __name__ == "__main__":
    export(*map(Path, sys.argv[1:]))
