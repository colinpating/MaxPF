"""Invariants for the deployed update and the frozen confirmation."""

import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
K = HERE.parent / "ktc"
sys.path.insert(0, str(K))
from credibility import components, inputs, weekly_weight, POSITIONS, update
from prospect_years import fields

SPEC = json.loads((HERE / "frozen.json").read_text())["winner"]


@pytest.mark.parametrize("pos", POSITIONS)
def test_continuous(pos):
    games = np.arange(69, dtype=float)
    p = [pos] * len(games)
    pars = np.tile(SPEC["coefficients"][pos], (len(games), 1))
    for exp in range(4):

        def at(g, w=14):
            return weekly_weight(p, g, exp, w, SPEC)

        early, _ = components(
            inputs(
                games,
                np.full(len(games), exp + 14 / 17),
                np.ones(len(games)),
                np.zeros(len(games)),
            ),
            pars,
            SPEC,
        )
        np.testing.assert_allclose(early, at(games))
        for week in range(18):
            weights = at(games, week)
            assert (weights >= 0).all() and (weights <= 1).all()
            assert (np.diff(weights) <= 0).all()
            assert (at(games, week + 1) <= weights + 1e-12).all()
            np.testing.assert_allclose(
                at(np.maximum(0, games - 1e-7), week), at(games + 1e-7, week), atol=1e-8
            )
        np.testing.assert_allclose(
            at(games, 17), weekly_weight(p, games, exp + 1, 0, SPEC)
        )
    assert weekly_weight([pos], [0], 0, 0, SPEC)[0] == 1


@pytest.mark.parametrize("league", ["sf", "1qb"])
def test_annual_alignment(league):
    yrs = [f"t{2027 + i}" for i in range(5)]
    draft = pd.DataFrame(
        {"player_id": ["a", "b"], "pos": ["WR", "QB"], "draft_class": [2026, 2023]}
    )
    draft[fields(league)] = np.array([[7.0, 4, 2, 1, 0], [9, 8, 7, 6, 5]])
    draft["title_" + league] = draft[fields(league)].values @ (1.08 ** -np.arange(5))
    f = pd.DataFrame(
        {
            "player_id": ["b", "other", "a"],
            "method": "one",
            "pos": ["QB", "WR", "WR"],
            "career_games": [34, 41, 0],
            "exp": [3, 4, 0],
        }
    )
    f[yrs] = 3.0
    update(f, draft, yrs, league, 2026, 14)
    assert f.loc[1, yrs].eq(3).all() and pd.isna(f.prior_weight[1])
    w = f.prior_weight[2]
    assert 0 < w < 1
    np.testing.assert_allclose(
        f.loc[2, yrs[:4]].to_numpy(float), 3 * (1 - w) + np.array([4, 2, 1, 0]) * w
    )
    assert f.loc[0, yrs[3:]].eq(3).all()
    assert f.loc[0, yrs[0]] == pytest.approx(3 + 2 * f.prior_weight[0])
    draft.loc[1, "title_" + league] += 1
    with pytest.raises(ValueError, match="discounted"):
        update(f, draft, yrs, league, 2026, 14)


@pytest.mark.parametrize("key", ["sf", "1qb"])
def test_export(key):
    current = K / "current"
    board = pd.read_csv(current / "prospect_recent.csv")
    prices = pd.read_csv(
        current / ("dynasty_title" + ("_1qb" if key == "1qb" else "") + ".csv")
    )
    selected = prices[prices.prior_weight.notna()]
    assert set(board.player_id) == set(selected.player_id)
    assert selected.method.eq("one").all()
    doc = json.loads((current / "roster_titles.json").read_text())
    league = next(l for l in doc["leagues"] if l["key"] == key)
    np.testing.assert_allclose(
        weekly_weight(
            selected.pos, selected.career_games, selected.exp, doc["week"], SPEC
        ),
        selected.prior_weight,
    )
    for row in league["players"]:
        if row.get("src") == "blend":
            assert row["t5"] == pytest.approx(sum(row["t"]), abs=0.076)
            assert row["weight"] == pytest.approx(
                weekly_weight(
                    [row["p"]],
                    [row["career"]],
                    int(league["years"][0]) - 1 - row["cls"],
                    doc["week"],
                    SPEC,
                )[0],
                abs=1e-6,
            )


@pytest.mark.parametrize("pos", POSITIONS)
def test_first_season_knots(pos):
    def w(week, exp=0):
        return weekly_weight([pos], [0.0], exp, week, SPEC)[0]

    price = [w(i) for i in range(15)]
    total = 1 - price[-1]
    assert np.max(-np.diff(price)) <= 2 * total / 14 + 1e-10
    for week, part in [(0, 0), (1, 1 / 7), (4, 4 / 7), (8, 1), (14, 1)]:
        assert w(week) == pytest.approx(1 - total * part)
        if week:
            assert w(week - 1e-8) == pytest.approx(w(week + 1e-8))
    for week in (0, 1, 4, 8, 14, 17):
        assert w(week, 1) == pytest.approx(
            1 / (1 + np.exp(SPEC["coefficients"][pos][1]) * (1 + week / 17))
        )
