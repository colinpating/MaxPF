"""Regression checks for the cutoffs and the paired resampling unit."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_levels import metric
from thresholds import league_levels, om, replace


def test_levels_follow_te_scoring():
    raw = league_levels()
    original = om.LV
    assert om.RULE["sf"] == ["100"] * 5
    assert raw["100"]["QB"] < raw["50"]["QB"]
    assert raw["100"]["TE"] > raw["50"]["TE"]
    with replace("live"):
        assert om.LV["50"]["QB"] == 17.71895119
        assert om.LV["100"]["TE"] == 7.73679126
    assert om.LV is original


def test_whole_year_ranges_and_slot_variance():
    data = pd.DataFrame(
        {"t": [1, 1, 2], "live": [1, 1, 3], "nov": [0, 0, 4], "dec": [1, 1, 3], "v": 0}
    )
    a = metric(data, ["live", "nov", "dec"])
    assert a["lo_nov"] == -1 and a["hi_nov"] == 1
    assert a["hi_dec"] == a["lo_dec"] == 0
    b = metric(data.assign(variance=4), ["live", "nov", "dec"])
    np.testing.assert_allclose(b["nov"] ** 2, a["nov"] ** 2 + 4)
    assert b["bias_nov"] == a["bias_nov"]


def test_rank_profile_and_elasticity():
    from market import profile

    x = np.arange(1.0, 201.0)
    prices = pd.DataFrame({"ktc": 500 * x, "live": x**2, "dec": 4 * x, "raw": x[::-1]})
    metrics = {r["measure"]: r for r in profile(prices, "test")}
    np.testing.assert_allclose(metrics["live"]["beta"], 0.5)
    np.testing.assert_allclose(metrics["raw"]["distance"], 0)
    assert metrics["raw"]["fixed1"] < metrics["raw"]["share1"]
    assert metrics["live"]["distance"] > 0
    assert metrics["ktc"]["ratio"] == 194.5 / 131
    assert metrics["live"]["near"] == 19
    prices.loc[0, "raw"] = 0
    rows = list(profile(prices, "zero"))
    for row in rows:
        assert row["positive"] == 199
        np.testing.assert_allclose(
            sum(v for k, v in row.items() if k.startswith("share")), 100.0
        )
    assert rows[-1]["zero"] == 1


def test_discounted_spots_match_tank_and_all_displayed_tiers():
    import json

    from page import discounted_slots
    from thresholds import K

    from maxpf.tank import spot_values

    file = K / "current/pick_values.json"
    page = json.loads((K / "current/roster_titles.json").read_text())
    prices = json.loads(file.read_text())
    for lg in ("sf", "1qb"):
        actual = discounted_slots(prices, page, lg)
        assert len(actual) == 60
        np.testing.assert_allclose(
            actual, spot_values(file, {"superflex": lg == "sf"}, 2027)
        )
