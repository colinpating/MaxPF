"""Offline tests. No player cache, simulator, or private inputs."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from export_leads import HERE, build
from inference import holm, whole
from lifetime import discount, value, yearly


def test_mark_once_and_separate_exit_from_unpriced_outcome():
    start = pd.Timestamp("2024-11-29")
    c = pd.Series({"one": 108.0, "gone": -10.0})
    cash = {
        (2024, "nov"): pd.Series({"one": 20.0, "gone": 0.0, "missing": 0.0}),
        2025: (c, c, {"one", "gone", "missing"}),
    }
    z = value(
        ["one", "gone", "missing"], start, 2025, cash, pd.Series({"one": 0.25}), 400
    )
    assert z.loc["one", "paid"] == pytest.approx(
        20 * 1.08 ** (-32 / 365.25) + 108 * 1.08 ** (-397 / 365.25)
    )
    assert z.loc["one", "mark"] == pytest.approx(100 * discount(start, "2026-08-28"))
    assert z.loc["gone", "mark"] == 0 and z.loc["gone", "paid"] < 0
    assert np.isnan(z.loc["missing", "paid"])
    # No cash before draft, even when the comparison player contributed in November.
    cash[2024, "nov"] = pd.Series({"one": 0.0})
    assert value(
        ["one"], start, 2025, cash, pd.Series(dtype=float), 400
    ).paid.item() == pytest.approx(108 * 1.08 ** (-397 / 365.25))


def test_decisions_not_alternative_count():
    d = pd.DataFrame(
        {
            "year": [2019, 2019, 2019, 2020],
            "a": ["a", "a", "b", "c"],
            "net": [1, 3, 8, 1],
        }
    )
    assert yearly(d).net.tolist() == [5.0, 1.0]


@pytest.mark.parametrize("root", [HERE, HERE / "model_close"])
def test_annual_reconciliation(root):
    d = pd.read_csv(root / "lifetime_results.csv")
    years = pd.read_csv(root / "lifetime_seasons.csv")
    assert len(d) == 37
    np.testing.assert_allclose(holm(d.p), d.holm, atol=1e-6)
    for r in d.itertuples():
        y = years[(years.lg == r.lg) & (years.h == r.h)]
        assert len(y) == r.years and y.year.max() == 2025
        assert r.net == pytest.approx(y.net.mean(), abs=0.0002)
        assert r.rate == pytest.approx(r.pera - r.perb, abs=0.0002)
        assert r.net == pytest.approx(r.prizes + r.terminal - r.premium, abs=0.0002)
        assert r.net == pytest.approx(
            r.grossa - r.costa - r.grossb + r.costb, abs=0.0003
        )
        np.testing.assert_allclose(whole(y.net), [r.lo, r.hi], atol=0.0002)
        assert r.grade == "Provisional"


def test_visible_subset():
    for key in ["sf", "1qb"]:
        doc = build(key)
        assert doc == json.loads((HERE / f"research-{key}.json").read_text())
        assert doc["discount"] == 0.08 and doc["tradingCost"] == 0
        assert doc["basis"] == "lifetime" and doc["exit"] == "2026-08-28"
        assert doc["residual"] == "model"
        model = pd.read_csv(HERE / "model_close/lifetime_results.csv").set_index(
            ["lg", "h"]
        )
        market = pd.read_csv(HERE / "lifetime_results.csv").set_index(["lg", "h"])
        codes = [r["id"] for r in doc["leads"]]
        assert codes == (
            ["depth", "D", "TE"] if key == "sf" else ["depth", "G", "QB", "swap"]
        )
        for r in doc["leads"]:
            assert r["net"] == model.loc[(key, r["id"]), "net"]
            assert r["marketNet"] == market.loc[(key, r["id"]), "net"]
            assert r["real"] * r["net"] > 0 and r["trim"] * r["net"] > 0
            assert r["end"] == 2025
            assert r["grade"] == doc["audit"][r["id"]]["grade"]
