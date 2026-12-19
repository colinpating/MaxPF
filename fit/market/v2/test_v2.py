"""No private files or API calls required."""

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inference import SEED, cluster_means, grade, holm, player_influence, seasonal
from panels import dated_trades, pairs, signals
from study import price


def test_adjacent_disjoint_before_orientation():
    a = pd.DataFrame(
        {"price": [150, 103, 101, 99, 97, 95, 93], "score": [0, 1, 1, 3, 4, 1, 9]},
        index=list("abcdefg"),
    )
    a["q"] = a.price / a.price.sum()
    # a misses the price cap, b/c tie consumes both, e outranks d.
    out = list(pairs(a.iloc[::-1], 1.05))
    assert [(r["a"], r["b"]) for r in out] == [("e", "d"), ("g", "f")]


def test_dated_signs_and_future_immunity():
    df = pd.DataFrame(
        {
            "price": [110, 106, 100, 98],
            "start": 2022,
            "entry": [2019, 2022, 2019, 2019],
            "pos": "WR",
            "age": [22, 27, 26, 21],
        },
        index=list("abcd"),
    )
    model = pd.DataFrame(
        {
            "player_id": list("acdacd"),
            "t": [2021] * 3 + [2022] * 3,
            "total": [1, 2, 3, 4, 2, 0],
            "first": 2,
        }
    )
    h = signals(df, df.assign(price=[90, 105, 91, 97]), model, 2022)
    assert h["H1"].index.tolist() == list("acd")
    assert h["H1"].score.tolist() == [-2, 0, 2]
    assert h["H2"].score.idxmax() == "b"
    assert h["H3"].score.idxmax() == "b"


def test_execution_vintage_scarcity_and_te():
    tx = pd.DataFrame(
        {
            "lg": "sf",
            "year": 2023,
            "root": 1,
            "p": "a",
            "q": "b",
            "te": [0.5, 1, 1, 1],
            "date": pd.to_datetime(
                [
                    "2023-10-01 16:00",
                    "2023-10-01 16:00",
                    "2023-10-01 20:00",
                    "2023-10-25 22:00",
                ]
            ),
        }
    )
    dp = pd.DataFrame(
        {
            "date": pd.to_datetime(["2023-09-30"] * 2 + ["2023-10-01"] * 2),
            "id": list("abab"),
            "price": [100, 104, 75, 150],
            "pos": ["RB", "TE"] * 2,
        }
    )
    times = {k: k + pd.Timedelta(hours=17) for k in dp.date.unique()}
    result = dated_trades(tx, dp, "sf", times)
    assert result.ratio.tolist() == [1.04, 2]


def test_one_price_concession_and_missing_leg():
    d = pd.DataFrame(
        {
            "ma": 0.0104,
            "mb": 0.01,
            "mark_a": 0.012,
            "mark_b": [0.010, np.nan],
            "year": [2020, 2022],
            "cap_b": 0.02,
            "pay_a": 60,
            "pay_b": 10,
            "draw_a": 40,
            "draw_b": 0,
            "slope_a": 1500,
            "root": 1,
        }
    )
    free = price(d, "market", 0)
    np.testing.assert_allclose(free.adverse, [16, -84])
    np.testing.assert_allclose(free.net, free.liquidate)
    np.testing.assert_allclose(price(d, "winning", 0).net, 50)
    np.testing.assert_allclose(price(d, "winning", 0).redraw, 40)
    a = price(d, "winning")
    np.testing.assert_allclose(
        a.net, 50 - 0.0003 * np.array([5970, 6010]) * sum(1 / 1.08**k for k in range(5))
    )
    np.testing.assert_allclose(a.adjusted, a.net - 0.6)
    m = price(d, "market")
    assert np.isclose(m.net.iloc[0], 13) and pd.isna(m.net.iloc[1])
    np.testing.assert_allclose(m.adverse, [13, -87])
    assert np.isclose(price(d, "execution").net.iloc[0], 17)


def test_draws_shared_by_id_and_root_reweighted_per_year():
    d = pd.DataFrame(
        {
            "a": list("acabc"),
            "b": list("bdaed"),
            "year": [1, 1, 2, 2, 2],
            "root": [1, 2, 1, 1, 2],
            "net": [5, -4, 3, 7, 8],
        }
    )
    d.loc[2, "b"] = "e"
    for mode in ["players", "roots"]:
        m = 5 if mode == "players" else 2
        w = np.random.default_rng(SEED).multinomial(m, np.full(m, 1 / m), size=48)
        vals = []
        # ID order a,c,b,d,e. In year 2 average the first two trades inside root 1.
        for row in w:
            if mode == "players":
                a, c, b, e, f = row
                k = [a * b, c * e, a * f, b * f, c * e]
                v = (k[2] * 3 + k[3] * 7) / max(1, k[2] + k[3])
                k2 = [int(k[2] + k[3] > 0), int(k[4] > 0)]
                k1 = [int(x > 0) for x in k[:2]]
            else:
                k1 = k2 = row
                v = 5
            vals.append(
                (np.average([5, -4], weights=k1) + np.average([v, 8], weights=k2)) / 2
                if sum(k1) * sum(k2)
                else np.nan
            )
        np.testing.assert_allclose(cluster_means(d, mode, 48), vals, equal_nan=True)
    d.root = 0
    vals = [seasonal(d[(d.a != x) & (d.b != x)]).mean() for x in set(d.a) | set(d.b)]
    np.testing.assert_allclose(player_influence(d), [min(vals), max(vals)])


def test_six_slot_holm_and_release_gates():
    np.testing.assert_allclose(
        holm([1, 0.009, 0.001, 0.01, 0.03, 1]), [1, 0.045, 0.006, 0.045, 0.09, 1]
    )
    x = SimpleNamespace(
        h="H1",
        claim="winning",
        years=7,
        ids=50,
        players_miss=0,
        estimate=2,
        holm=0.01,
        lo=1,
        players_lo=0.1,
        omit_lo=1,
        tight_hi=0.1,
        pay_hi=3,
        redraw=0.1,
    )
    assert grade(x) == "Medium"
    for key, v in [
        ("players_lo", -0.01),
        ("holm", 0.051),
        ("redraw", -1),
        ("omit_lo", 0),
        ("h", "H3"),
        ("pay_hi", -1),
    ]:
        assert grade(SimpleNamespace(**(vars(x) | {key: v}))) != "Medium"
    x.claim = "market"
    x.miss_a = x.miss_b = 0.01
    x.adverse = -2
    assert grade(x) == "Provisional"
