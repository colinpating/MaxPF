"""Small adversarial cases. No caches or proprietary data required."""

import numpy as np
import pandas as pd

from decision import screen
from market import choose, opportunities, summarize, weights
from outcome import solve, within
from panel import HOME, bh, outcomes


def test_exits_zeros_losses_and_incomplete_windows():
    x = pd.DataFrame(
        {
            "id": ["gone", "lost", "lost", "partial"],
            "season": [2023, 2023, 2024, 2024],
            "start": [2024, 2024, 2025, 2025],
            "strong": [True, True, False, True],
        }
    )
    p = pd.DataFrame(
        {"cash": [-7, 10.8], "redraw": [0, 21.6]},
        index=pd.MultiIndex.from_tuples([("lost", 2024), ("lost", 2025)]),
    )
    z = outcomes(x, p)
    np.testing.assert_allclose(z.cash2, [0, 3, np.nan, np.nan])
    np.testing.assert_allclose(z.redraw2, [0, 20, np.nan, np.nan])
    assert z.cash4.isna().all()
    assert z.repeat.iloc[0] == 0


def test_identification_and_class_effects():
    X = np.array([[0, 0, 0], [0, 1, 1], [1, 1, 1], [1, 1, 1], [1, 2, 2]], float)
    y = np.array([[10, 11, 14, 74, 75]], float).T
    moments = within(X, y, np.array([2010] * 3 + [2011] * 2))
    C = np.array([[1, 0, 0]])
    np.testing.assert_allclose(solve(moments.sum(axis=0), C), [[3]])
    assert np.isnan(solve(moments[1], C)).all()


def test_quotes_date_same_cost_and_ties():
    ids = [
        "late",
        "stale",
        "too_good",
        "other",
        "backup",
        "expensive",
        "no_id",
        "year2",
        "thin",
    ]
    a = pd.DataFrame(
        {
            "id": ids,
            "pos": "RB",
            "age": 23,
            "games": [10] * 8 + [7],
            "par": [1, 1, 2.01, 1, 1, 1, 1, 1, 1],
            "opp": 13,
            "year": [1] * 7 + [2, 1],
            "start": 2022,
            "high": [False] + [True] * 8,
            "strong": True,
        }
    )
    a["total"] = a.games * a.par
    q = pd.DataFrame(
        {
            "id": ids,
            "date": pd.Timestamp("2022-02-22"),
            "kind": "published",
            "ok": True,
            "start": 2022,
            "price": [100, 100, 100, 105, 105, 105.01, 100, 102, 100],
        }
    )
    q.loc[1, "date"] = pd.Timestamp("2022-02-21")
    q.loc[6, "ok"] = False
    m = opportunities(a, q)
    z = choose(m[m.year_h == 1], "swap")
    assert set(z.id_h) == {"other", "backup"}
    assert choose(z, "cheaper").empty
    assert choose(m, "swap").id_h.tolist() == ["year2"]
    np.testing.assert_allclose(weights(z), [0.5, 0.5])


def test_date_duplication_is_not_extra_years():
    z = pd.DataFrame(
        {
            "id": ["l", "l", "t", "s"],
            "id_h": ["e", "e", "f", "g"],
            "start": [2022, 2022, 2022, 2023],
            "date": [0, 1, 1, 2],
        }
    )
    np.testing.assert_allclose(weights(z), [0.125, 0.125, 0.25, 0.5])
    assert summarize(z.iloc[:0], 1, None)["p"] == 1


def test_unsupported_and_nonpositive_cells_cannot_qualify():
    a = pd.read_csv(HOME / "market-discover.csv")
    b = pd.read_csv(HOME / "market-confirm.csv")
    assert screen(a, b).grade.eq("Low").all()
    a["q"] = 0.001
    a["usd"] = 10
    b["usd_lo"] = 5
    b["usd"] = 10
    assert screen(a, b).grade.eq("Low").all()
    a["support"] = True
    b["support"] = b.lg.eq("sf")
    assert screen(a, b).grade.eq("Medium").all()
    b["support"] = True
    assert screen(a, b).grade.eq("High").all()
    b.loc[b.source.eq("capture"), "usd"] = -1
    assert screen(a, b).query("market=='KTC'").grade.eq("Low").all()
    np.testing.assert_allclose(bh([np.nan, 0.01, 0.1]), [1, 0.03, 0.15])
