"""Invariants for the deployed update and the frozen confirmation."""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
K = HERE.parent / "ktc"
sys.path.insert(0, str(K))
from credibility import POSITIONS, components, inputs, update, weekly_weight
from prospect_years import fields

SPEC = json.loads((HERE / "frozen.json").read_text())["winner"]


@pytest.mark.parametrize("pos", POSITIONS)
def test_continuous(pos):
    games = np.arange(69, dtype=float)
    p = [pos] * len(games)
    pars = np.tile(SPEC["coefficients"][pos], (len(games), 1))
    for exp in range(4):

        def at(g, w=14, exp=exp):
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
    season = int(league["years"][0]) - 1
    weight = weekly_weight(
        selected.pos, selected.career_games, selected.exp, doc["week"], SPEC
    )
    # Young TEs can lose up to half the calendar prior as they see snaps.
    # Raw NFL files are external. Use them for an exact release check when supplied.
    te = ((selected.pos == "TE") & (selected.exp <= 2)).to_numpy()
    np.testing.assert_allclose(weight[~te], selected.prior_weight[~te])
    if te.any():
        from te_evidence import evidence, fade

        linked = board.set_index("player_id").loc[selected.player_id[te]]
        exp = season - linked.draft_class.to_numpy()
        actual = selected.prior_weight[te].to_numpy()
        progress = np.where(exp == 0, min(1, doc["week"] / 14), 1.0)
        lower = weight[te] * (1 - 0.5 * progress) if doc["week"] else weight[te]
        assert np.all((lower - 1e-12 <= actual) & (actual <= weight[te] + 1e-12))
        other = "dynasty_title_1qb.csv" if key == "sf" else "dynasty_title.csv"
        peer = pd.read_csv(current / other).set_index("player_id")
        np.testing.assert_allclose(actual, peer.loc[linked.index, "prior_weight"])
        if doc["week"] and (raw := os.environ.get("TE_EXPORT_RAW")):
            units = evidence(
                raw,
                linked.index.to_series(),
                linked.draft_class.to_numpy(),
                season,
                doc["week"],
            )
            np.testing.assert_allclose(
                actual,
                fade(weight[te], linked.pick.to_numpy(), units, doc["week"], exp),
            )

    exported = selected.set_index(["pos", "exp", "pick", "career_games"]).prior_weight
    assert exported.index.is_unique
    for row in league["players"]:
        if row.get("src") == "blend":
            assert row["t5"] == pytest.approx(sum(row["t"]), abs=0.076)
            assert row["weight"] == pytest.approx(
                exported.loc[row["p"], season - row["cls"], row["pick"], row["career"]],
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


def test_snap_fade_reaches_the_blend(monkeypatch):
    """Even without a raw snapshot, a calendar-only TE export must fail this fixture."""
    import te_evidence

    monkeypatch.setattr(te_evidence, "evidence", lambda *args: np.array([0.5]))
    draft = pd.DataFrame(
        {"player_id": ["te"], "pos": ["TE"], "draft_class": [2026], "pick": [100]}
    )
    draft[fields("sf")] = np.array([[1.0, 4, 3, 2, 1]])
    draft["title_sf"] = draft[fields("sf")].values @ (1.08 ** -np.arange(5))
    frame = draft[["player_id", "pos"]].assign(
        method="one", exp=0, career_games=8, t2027=1.0
    )
    update(frame, draft, ["t2027"], "sf", 2026, 14, raw="fixture")
    calendar = weekly_weight(["TE"], [8], 0, 14, SPEC)[0]
    expected = (calendar + 1 / 65) / 2
    assert expected < calendar
    assert frame.prior_weight[0] == pytest.approx(expected)
    assert frame.t2027[0] == pytest.approx(1 + 3 * expected)
