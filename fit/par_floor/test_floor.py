"""Public regression tests. No simulation caches or private forecasts needed."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "ktc"))
import one_method as om


@pytest.mark.parametrize("lg", ["sf", "1qb"])
def test_mixed_weeks(lg, monkeypatch):
    rule = om.RULE[lg][0]
    level = om.LV[rule]["WR"]
    weeks = pd.DataFrame(
        dict(
            player_id=["a", "a", "b", "b"],
            season=2018,
            position="WR",
            week=[1, 2, 1, 2],
            rec=0,
        )
    )
    for name in om.LV:
        weeks[name] = [level + 10, level - 6, level + 1, 0]
    index = pd.MultiIndex.from_product(
        [["a", "b"], [2018]], names=["player_id", "season"]
    )
    monkeypatch.setattr(
        om, "replay_points", lambda league: pd.Series([8.0, -20.0], index=index)
    )
    # Positive season earns four PAR, second below-bar season contributes zero.
    assert om.rate(om.seasons(weeks), lg) == pytest.approx(2.0)


def test_game_weighted_season_indicator(monkeypatch):
    # The above-bar binary is set once per forecast and future season,
    # weighted by the number of games in that season.
    bar = om.LV["100"]["WR"]
    d = pd.DataFrame(
        dict(
            player_id=["a", "b", "c"],
            t=[2014, 2014, 2019],
            h=1,
            pos="WR",
            games=[8, 16, 0],
            total100=[8 * (bar + 1), 16 * (bar - 1), 0],
        )
    )
    logs = []

    def fit(x, y, w, ridge):
        logs.append((y, w))
        return np.zeros(1)

    monkeypatch.setattr(om, "fit", fit)
    monkeypatch.setattr(om, "design", lambda g, *args: np.ones((len(g), 1)))
    om.project(d, "sf", base=2019)
    np.testing.assert_allclose(logs[2], [[1, 0], [8 / 12, 16 / 12]])
    np.testing.assert_allclose(logs[3], [[1 / 24, 0], [8 / 12, 0]])


def test_frozen_rules_and_coverage():
    assert json.loads((D / "rules.json").read_text())["options"][0] == [
        "start",
        "vol",
        10,
        1.0,
    ]
    c = pd.read_csv(D / "tail-selection.csv")
    assert c[c.full <= 1].sort_values("tail").model.iat[0] == "w75c10"
    a = pd.read_csv(D / "tail-cells.csv")
    assert (a.groupby(["lg", "group", "pos", "age"]).model.nunique() == 12).all()
    r = pd.read_csv(D / "measurement.csv")
    for lg in ("sf", "1qb"):
        scores = r[
            (r.lg == lg)
            & (r.group == "season")
            & (r.label == "cash")
            & (r.metric == "RMSE")
        ]
        assert scores.n.eq(2971).all()
        assert set(["v_weekly", "v_signed", "v_start", "v_joint"]) <= set(scores.model)
        assert scores.old.nunique() == 1
        for f in ["decisions", "tail-trades"]:
            z = pd.read_csv(D / (f + ".csv"))
            assert (z.flips <= z.pairs).all()
            assert (z.lo <= z.hi).all() and (z.plo <= z.phi).all()


@pytest.mark.parametrize("standalone", [False, True])
def test_label_window_freezes_training(standalone, monkeypatch, tmp_path):
    """Only the missing *player* in the covered year gets a zero label."""
    monkeypatch.setenv("B", str(tmp_path))
    monkeypatch.setenv("RAW", str(tmp_path))
    monkeypatch.syspath_prepend(str(D))
    import pricing

    monkeypatch.setattr(pricing, "design", lambda d, mode: np.ones((len(d), 1)))
    labels = pd.DataFrame([dict(pid="active", season=2020, pos="WR",
                                seasonal=0.0, cash=9.0)])
    a = pd.DataFrame(
        [(2019, 2020, "active"), (2019, 2020, "absent"),
         (2020, 2021, "active"), (2020, 2022, "absent"),
         *[(y, y + 1, "test") for y in range(2021, 2025)]],
        columns=["t", "season", "player_id"],
    ).assign(nfl=1.0, weight=0.0, factor=1.0)
    a["h"] = a.season - a.t
    # Unit ridge, two outcomes, one coefficient. Offset subtracts both forecasts.
    for t in range(2021, 2025):
        test, delta = pricing.adjust(
            a[a.t.le(2020) | a.t.eq(t)], labels, t, {},
            [("cash", "all", 1, 1)], standalone,
        )
        assert test.t.tolist() == [t]
        assert delta.item() == pytest.approx((9 - 2 * standalone) / 3)
