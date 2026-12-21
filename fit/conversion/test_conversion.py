"""Public checks. The private pricing inputs are unnecessary."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fit.conversion import results
from fit.ktc import one_method as om

D = Path(__file__).resolve().parent


def test_fixed_match_both_sides_and_ties():
    def asset(name, old, new, y):
        return {
            "player_id": name,
            "start": 2017,
            "pos": "WR",
            "draft_round": 2,
            **dict.fromkeys(results.NAMES, old),
            "shared": new,
            **dict.fromkeys(["earned", "five", "truth", "redraw"], y),
        }

    # Both arms reprice a peer. Omit a previously distant opportunity even
    # though the challenger brings it into the band. Retain the unchanged call.
    a = pd.DataFrame([asset("A", 200, 210, 20)])
    b = pd.DataFrame(
        [
            asset("B", 180, 220, 30),
            asset("C", 250, 210, 40),
            asset("D", 251, 210, 500),
            asset("E", 155, 156, 100),
        ]
    )
    row = results.pair(a, b, "all").iloc[0]
    assert row.pairs == 3 and row.flip_shared == 2
    assert row.truth_live == 0
    assert row.truth_shared == pytest.approx((10 - 10 + 0) / 3)
    assert row.bias_shared == pytest.approx((0 + 20 + 134) / 3)


def test_equal_class_then_player():
    g = pd.DataFrame({"start": [2017, 2018, 2018, 2018], "draft_round": [1, 1, 2, 5]})
    point, _, sampled = results.bootstrap(g, np.array([[6.0], [0.0], [0.0], [0.0]]))
    assert point.item() == 3
    # Every round stratum is a singleton. The within-round check stays fixed.
    assert np.all(sampled == 3)


@pytest.mark.parametrize(
    ("lg", "label"), [("sf", "Super Dynasty"), ("1qb", "Die Nasty")]
)
def test_live_documentation(lg, label):
    levels = [om.LV[om.RULE[lg][0]][p] for p in om.POS]
    nfl = pd.read_csv(D / "matched.csv").query("lg==@lg").all_rate.unique().item()
    rookie = pd.read_csv(D / "bridge.csv").query("lg==@lg").iloc[0]
    assert rookie.balanced == pytest.approx(rookie.published)
    table = (D.parent / "ktc" / "README.md").read_text()
    cells = [
        label,
        *[f"{v:.2f}" for v in levels],
        f"${nfl:.2f}",
        f"${rookie.published:.2f}",
    ]
    assert "| " + " | ".join(cells) + " |" in table
    template = (D.parent / "ktc" / "page" / "template.html").read_text()
    assert (
        "<td>" + label + "</td>" + "".join(f"<td>{v:.1f}</td>" for v in levels)
        in template
    )


def test_rates_and_observations():
    r = pd.read_csv(D / "rates.csv")
    assert r.groupby(["league", "book", "start"]).size().tolist() == [5] * 28
    assert (r[r.model == "shared"].nfl == r[r.model == "shared"].draft).all()
    assert not r.duplicated(["league", "book", "start", "model"]).any()
    t = pd.read_csv(D / "trades.csv")
    c = pd.read_csv(D / "classes.csv")
    q = t.query("metric=='truth' & model=='shared'")
    for row in q.itertuples():
        g = c[(c.lg == row.lg) & (c.book == row.book) & (c.segment == row.segment)]
        assert row.new == pytest.approx(g.shared.mean(), abs=2e-6)
        assert (
            len(g) == row.classes and g.n.sum() == row.n and g.pairs.sum() == row.pairs
        )
    assert (t.flips <= t.pairs).all()
    for name in ["trades", "errors", "contrasts", "matched"]:
        d = pd.read_csv(D / f"{name}.csv")
        assert np.isfinite(d[["lo", "hi", "plo", "phi"]]).all().all()
        assert (d.lo <= d.hi).all() and (d.plo <= d.phi).all()
