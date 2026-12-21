"""Synthetic checks for the trade audit. No network or historical transactions."""

import numpy as np
import pytest
from collections import Counter
from pathlib import Path


@pytest.fixture
def logic(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parent))
    for var in ("O", "T", "D", "C", "S", "MARKETS", "RAW", "REDRAW"):
        monkeypatch.setenv(var, str(tmp_path))
    import trade_logic

    return trade_logic


def test_start_and_reserve(logic):
    def p(i, k, v):
        return logic.Item(i, k, (v,) * 5, v * 5)

    a = [
        p(1, "QB", 100),
        p(2, "QB", 4),
        p(3, "WR", 60),
        p(4, "TE", 50),
        p(5, "PICK", 70),
    ]
    slots = Counter(QB=1, FLEX=1, SUPER_FLEX=1)
    # SF prioritizes the second QB, then the two reserves earn a quarter.
    np.testing.assert_allclose(logic.lineup(slots, a), np.array([174, 201.5, 229]) * 5)
    logic.check_lineup(
        [
            (
                {"lineup": {"QB": 1, "FLEX": 1, "WR": 0, "RB": 0, "TE": 0, "SFLEX": 1}},
                [],
                [dict(p=x.pos, t=[v / 37 for v in x.years]) for x in a],
                201.5 * 5,
            )
        ]
    )


def test_no_roster_cost_on_future_right(logic):
    def p(k, v, pos="WR", taxi=False):
        return logic.Item(k, pos, (0.0,) * 5, v, taxi)

    a, b, c, d = p("a", 500), p("b", 10), p("c", 120), p("d", 200)
    pick = p("p", 300, "PICK")
    assert logic.side([a, b], [c, pick], [a], 2, 0)[1] == []
    assert logic.side([a, b], [c, d], [a], 2, 0)[1] == [b]
    assert logic.side([a, b], [c, p("e", 1, taxi=True)], [a], 2, 1)[1] == []
    assert logic.side([a, b, p("e", 1, taxi=True)], [c, d], [a], 2, 1)[1] == [b]


def test_rewind_and_clock(logic):
    import trade_rosters as r

    trade = dict(
        created=100, transaction_id="50", drops={"x": 1, "y": 2}, adds={"x": 2, "y": 1}
    )
    roster = {1: {"y", "other"}, 2: {"x"}}
    r.reverse(roster, trade)
    assert roster == {1: {"x", "other"}, 2: {"y"}}
    assert r.clock(dict(trade, status_updated=105)) == (105, 50)


def test_lagged_price(logic):
    class Fake:
        def quote(self, lg, stamp, when, key):
            return np.r_[np.zeros(key[0] - when[0]), [100] * 5][:5]

    r = type("R", (), dict(lg="sf", date=None, when=(2025, 2024, 17, 0)))
    a = logic.priced(Fake(), r, (2027, 1, ""), "PICK")
    assert a.years[:2] == (0, 0) and sum(a.years) < a.price
    assert np.isclose(a.price, 100 * logic.W.sum() / 1.08**2)


def test_equal_weight_across_real_events(logic):
    from trade_compare import balance
    import pandas as pd

    d = pd.DataFrame(dict(idx=[0, 0, 1], root=[1, 1, 1], year=[2021] * 3))
    assert balance(d, np.array([10, 20, 0])) == 7.5
