"""Regression checks of the recorded decisions. No player-level caches required."""

from pathlib import Path
import json
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent


def data():
    d = pd.concat(
        pd.read_csv(ROOT / f) for f in ("checks.csv", "threshold.csv", "relief.csv")
    )
    assert not d.duplicated(["rule", "lg", "prior", "metric"]).any()
    return d.set_index(["rule", "lg", "prior", "metric"])


def test_comparison_and_price_guards():
    rows = data()
    np.testing.assert_allclose(rows.new - rows.old, rows.change, atol=1.1e-6)
    for label in ("base", "player"):
        assert (rows[label + "_hi"] >= rows[label + "_lo"]).all()
    for lg, pairs in [("sf", 36639), ("1qb", 60395)]:
        row = rows.loc["threshold", lg, "cash", "decision"]
        assert row.pairs == pairs and row.checkpoints == 329 and row.bases == 9
        assert row.change > 0 and row.omit_min > 0
        assert rows.loc["threshold", lg, "cash", "rmse"].base_hi < 0
    annual = pd.read_csv(ROOT / "threshold_bases.csv")
    for key in ["old", "new"]:
        np.testing.assert_allclose(
            annual[key] - annual.paid - annual.residual,
            annual[key + "_bias"],
            atol=0.00021,
        )
        recent = annual.query("lg=='sf' and t>=2023")
        assert list(recent.t) == [2023, 2024]
        assert (
            abs(
                recent[key + "_bias"].mean()
                - rows.loc["threshold", "sf", "newest", "bias"][key]
            )
            < 0.0001
        )
    # The newest two bases both move toward overpricing.
    veto = rows.loc["threshold", "sf", "newest", "abs_bias"]
    assert veto.bases == 2 and veto.base_lo > 0 and veto.player_lo < 0
    assert rows.loc["starter", "sf", "cash", "decision"].base_hi < 0
    for label, lg in [("targeted", "sf"), ("return", "sf"), ("relief", "1qb")]:
        assert rows.loc[label, lg, "cash", "decision"].change < 0


@pytest.mark.parametrize(
    "lg,k,n,price,earned",
    [("sf", "QB", 36, -50.341, -12.612), ("1qb", "H2", 235, -30.493, -21.253)],
)
def test_archive(lg, k, n, price, earned):
    d = pd.read_csv(ROOT / "opening.csv")
    x = d[(d.lg == lg) & (d.group == k)].set_index("rule")
    assert x.index.is_unique
    assert x.loc["old", "earned"] == price and (x.market == earned).all()
    assert (x.mature == n).all() and (x.quotes <= x.matches).all()
    assert x.loc["inc", "dollars"] == x.loc["inc", "flips"] == 0
    assert abs(x.loc["inc", "earned"]) < abs(price)
    site = json.loads((ROOT.parent / f"market/v2/research-{lg}.json").read_text())
    np.testing.assert_allclose(site["review"][k], [price, earned, n], atol=0.01)
    if k == "H2":
        assert x.loc["return", "flips"] == 1
    else:
        assert x.loc["threshold", "earned"] == pytest.approx(-33.423)
