"""Offline controls for the weekly pricing experiment, with no operational dependency."""

import os

import numpy as np
import pandas as pd
import pytest

from fit.inseason.smooth import forecast as f
from fit.inseason.smooth import train
from fit.inseason.smooth.decisions import score
from fit.inseason.smooth.kernel import kernel
from fit.inseason.smooth.roster import complete


def test_four_games_are_no_longer_an_entry_event():
    g = np.arange(18.0)
    assert list(train.mass(g, 0)[:5]) == [0, 0, 0, 0, 1]
    for soft in (2, 5):
        w = train.mass(g, soft)
        assert 0 < w[0] < w[-1] < 1
        assert (np.diff(w) > 0).all()
        assert (np.diff(w, n=2) < 0).all()
        assert w[4] - w[3] < 0.1
    z = pd.DataFrame(
        {
            "player_id": ["a"] * 3,
            "finish": [2024] * 3,
            "h": [1, 2, 1],
            "w": [3, 3, 4],
            "g": [0, 1, 1],
            "prev": 0,
        }
    )
    np.testing.assert_allclose(train.weights(z, 2), train.mass(z.g, 2) / [2, 2, 1])


def test_stats_on_a_partial_roster_week_cannot_imply_missing_roster():
    rows = pd.DataFrame(
        {"team": np.repeat(np.arange(32), 50), "gsis_id": np.arange(1600), "week": 1}
    )
    assert len(complete(rows)) == 1600
    assert complete(rows[rows.team != 1]).empty
    assert complete(rows.iloc[::2]).empty


def test_observation_kernel_has_no_cut_change_or_future_outcome_input():
    for b in [1, 2, 4]:
        g = np.linspace(0, 17, 1701)
        w = kernel(g, b)
        assert np.min(w) >= 0
        np.testing.assert_allclose(w.sum(axis=1), 1)
        assert abs(np.diff(w, axis=0)).max() < 0.01
        np.testing.assert_equal(np.argmax(w[::100], axis=1), np.arange(18))


@pytest.mark.parametrize("pos", ["QB", "RB", "WR", "TE"])
def test_evidence_does_not_advance_on_a_bye(pos):
    z = pd.DataFrame(
        {
            "pos": [pos] * 4,
            "career": [0, 4, 8, 20],
            "slates": [0, 4, 10, 10],
            "off": 0,
            "exp": [0, 0, 0, 1],
            "draft_pick": 25,
            "units": np.nan,
        }
    )
    w = f.path(z, 0, True)
    assert w[0] == 1
    for week in range(19):
        np.testing.assert_allclose(f.path(z, week, True), w)
    y = f.progress_weight(pos, 4, np.linspace(0, 17, 1701))
    assert (np.diff(y) <= 1e-12).all() and 0 <= y[-1] < y[0] <= 1
    for knot in (1, 4, 8, 14):
        j = knot * 100
        assert abs(y[j - 1] - 2 * y[j] + y[j + 1]) < 0.0001
    if pos == "TE":
        z.loc[3, "units"] = 0.8
        assert f.path(z, 0, True)[3] < w[3]
        assert f.path(z, 0, True)[3] == f.path(z, 1, True)[3]


def test_held_folds_ignore_late_validation_labels():
    from fit.inseason.smooth.choose import JOBS, choose

    d = pd.DataFrame(
        {
            "player_id": ["a", "b"],
            "t": [2015, 2020],
            "finish": [2016, 2021],
            "pos": "QB",
        }
    )
    for j, k in enumerate(JOBS):
        for lg in ["sf", "1qb"]:
            d[k + lg] = [j + 1, 0]
            d[k + "g" + lg] = [len(JOBS) - j, 0]
    a = choose(d, 2020)
    d.loc[1, d.columns[4:]] = 1e8
    assert choose(d, 2020) == a
    assert a["QB"]["B"] == "cut5"  # games divided by 17, PAR RMSE by 100


def test_close_sets_and_archive_prices_are_paired():
    d = pd.DataFrame(
        {
            "player_id": ["a", "b", "c"],
            "entry": 2020,
            "young": [True, False, False],
            "pos": ["QB", "RB", "RB"],
            "old": [100, 110, 150],
            "live": [98, 101, 140],
            "A": [118, 135, 20],
            "paid": [120, 60, 100],
            "earned": [75, 55, 30],
        }
    )
    r = score(d, "A", "primary")
    assert len(r) == 1 and r.pairs.iat[0] == 1
    assert r.margin.iat[0] == 60 and r.earned.iat[0] == 20
    assert score(d, "A", "all").margin.iat[0] == 0


@pytest.mark.skipif(
    not os.getenv("SMOOTH_REPLAY"), reason="Needs external weekly panels"
)
def test_evidence_and_original_quotes():
    from fit.inseason.smooth.clocks import compute

    for lg in ("sf", "1qb"):
        for w in [1, 4, 14]:
            d = compute(lg, w)
            np.testing.assert_allclose(d.fullstart, d.fullend, atol=1e-8)
            np.testing.assert_allclose(d.ABisolatedstart, d.ABisolatedend, atol=1e-8)
            assert abs(d.liveend - d.livestart).max() > 25


def test_all_clock_and_trade_control_totals():
    old = pd.read_csv(f.OUT.parent / "clock_guard.csv")
    old = old[
        (old["mode"] == "adjacent")
        & (old.years == "2015-25")
        & (old.test == "all steps")
    ].set_index("lg")
    z = pd.read_csv(f.OUT / "clock.csv")
    live = z[
        (z.era == "2015-25") & (z["case"] == "all") & (z.test == "live")
    ].set_index("lg")
    for key in ("maximum", "p95", "blocked", "n"):
        np.testing.assert_allclose(live[key], old.loc[live.index, key], atol=0.00001)
    controls = z[
        z.test.isin(["Aisolated", "ABisolated", "Kisolated", "full", "stack", "slate"])
    ]
    assert controls.test.nunique() == 6 and controls.maximum.max() == 0
    q = pd.read_csv(f.OUT / "decisions.csv")
    prev = pd.read_csv(f.OUT.parent / "returns/decisions.csv")
    for lg in ["sf", "1qb"]:
        target = q[(q.lg == lg) & (q.group == "primary")]
        ref = prev[(prev.lg == lg) & (prev.group == "primary")].iloc[0]
        assert target.pairs.eq(ref.pairs).all()
        assert target.loc[target.method == "jobs", "gain"].iat[0] == pytest.approx(
            ref.gain, abs=1e-5
        )
        assert q[(q.lg == lg) & (q.group == "all")].pairs.nunique() == 1


@pytest.mark.parametrize("lg", ["sf", "1qb"])
def test_full_gate_on_the_registered_books(lg):
    annual = pd.read_csv(f.OUT / "annual.csv")
    deals = pd.read_csv(f.OUT / "decisions.csv")
    for group in ["primary", "all"]:
        a = annual[(annual.lg == lg) & (annual.group == group)].set_index("method")
        for loss in ["mae", "rmse", "log", "brier"]:
            assert a.at["full", loss] <= a.at["live", loss] * 1.01
        d = deals[(deals.lg == lg) & (deals.group == group)].set_index("method")
        assert d.at["full", "gain"] >= 0
        for key in ("t_high", "entry_high", "player_id_high"):
            assert d.at["full", key] >= 0
    events = pd.read_csv(f.OUT / "news.csv")
    q = (
        events[(events.lg == lg) & (events.method == "full")]
        .set_index("scenario")
        .price
    )
    assert q.no_start < q.one_start < q.two_starts < q.three_starts
    assert q.out < q.benched < q.three_starts and q["return"] > q.benched
