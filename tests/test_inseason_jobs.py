"""Shadow-study contracts. No network or sealed outcome dependencies."""

import os

import numpy as np
import pandas as pd
import pytest

from fit.inseason import events, folds, model, shadow
from fit.ktc.disagreement import job_inputs


def facts():
    rows = []
    for t in range(2010, 2016):
        for i in range(10):
            line = np.array(
                [[j < i, 1, i, 2 * i, i, 1, 0, j + 1] for j in range(10)], float
            )
            rows.append(
                dict(
                    player_id=str(i),
                    age0=22 + i,
                    experience=i,
                    slot=1 + 10 * i,
                    t=t,
                    week=10,
                    **events.summarize(line, np.empty((0, 8)), 1 + i % 3, False),
                )
            )
    prices = pd.DataFrame(rows)
    targets = pd.DataFrame(
        [
            {
                "player_id": str(i),
                "finish": y,
                "opener": float(i % 2),
                "starts_y": i / 16,
                "games_y": i,
                "points_y": 10 * i,
            }
            for i in range(10)
            for y in range(2011, 2021)
        ]
    )
    return model.labeled(prices, targets)


@pytest.mark.parametrize("family", ["role", "full", "shape", "local", "return"])
def test_truncate_before_fitting_and_no_calendar_feature(family):
    d = facts()
    cut = d[d.t == 2015]
    original = model.learn(d, 2015, family, 12)
    bad = d.copy()
    bad.loc[bad.finish >= 2015, ["opener", "games_y", "starts_y", "points_y"]] = 10000.0
    later = model.learn(bad, 2015, family, 12)
    truncated = model.learn(d[d.finish < 2015], 2015, family, 12)
    v = model.predict(cut, original)
    assert np.all((v > 0) & (v < 1))
    np.testing.assert_array_equal(v, model.predict(cut, truncated))
    for week in range(19):
        np.testing.assert_array_equal(v, model.predict(cut.assign(week=week), later))


def test_late_evidence_bye_and_conflicting_starter():
    when = pd.Timestamp("2024-09-10", tz="UTC")
    rows = pd.DataFrame(
        [
            ("game", "other", 1, 0, 0, when),
            ("stats", "q", 1, 0, 25, when),
            ("snaps", "q", 1, 60, 0, when),
            ("injury", "q", 1, 0, 0, when + pd.Timedelta(days=1)),
            ("game", "q", 3, 0, 0, when + pd.Timedelta(days=10)),
        ],
        columns=["kind", "id", "week", "snaps", "db", "available"],
    )
    rows = rows.assign(team="SEA", event=when, pts=18.0, status="Out")
    a = events.available(rows, when)
    x = events.lookup(events.reconcile(a))
    assert not x["injury"]
    line = events.timeline("q", x, 2)
    assert line.shape == (1, 8) and line[0, 0] == 1
    # Split participation cannot resolve the identity of a starter.
    split = pd.concat([a, a[a.kind == "snaps"].assign(id="third")], ignore_index=True)
    assert events.reconcile(split).iloc[0].id == "other"
    # Retain the listed starter if he has a snap even in a short outing.
    pair = pd.concat(
        [a, a[a.kind == "snaps"].assign(id="other", snaps=1)], ignore_index=True
    )
    assert events.reconcile(pair).iloc[0].id == "other"


@pytest.mark.parametrize("status", ["RES", "PUP", "IR", "RSR", "RSN", "Out"])
def test_injury_status_preserves_pricing_exposure(status):
    rows = pd.DataFrame(
        [
            {"kind": "game", "id": "q"},
            {"kind": "injury" if status == "Out" else "roster", "id": "q"},
        ]
    )
    rows = rows.assign(team="LV", week=1, status=status)
    x, _ = events.build(
        2022, 1, rows, {}, {"q": (2022, 4, pd.Timestamp("2000-02-02"), "QB")}
    )
    assert x[0]["medical"]
    d = pd.DataFrame(x).assign(
        play=0.7, frac=0.5, raw_games=6.3, tsurvive=0.95, tconditional=0.91
    )
    s, g = folds.signal(d, "t", 1.0)
    np.testing.assert_allclose([s[0], g[0]], [0.7, 9.0])


def test_audit_has_same_signal_at_all_cuts_and_rejects_missing_horizon():
    value = 11.245678901
    for week in range(19):
        d = pd.DataFrame(
            {
                "h": [1, 2, 3, 4, 5],
                "new_games": value - np.arange(5),
                "player_id": "id",
                "t": 2020,
                "week": week,
                "new_first": 0.912375,
                "starts": 3,
                "medical": False,
                "recent": 0.75,
                "young": True,
                "new_surv": 0.9,
                "new_share": 0.6,
            }
        )
        d["new_cond"] = d.new_games / d.new_surv
        jobs, q = shadow.audit(d)
        assert jobs["id"]["exposure"] == d.new_games.tolist()
        assert jobs["id"]["opener"] == 0.912375
        assert jobs["id"]["risk"] == pytest.approx(0.087625)
        with pytest.raises(ValueError):
            job_inputs(q.iloc[:-1], 2020, week, shadow=True)
        with pytest.raises(ValueError):
            job_inputs(q, 2020, week + 1, shadow=True)


@pytest.mark.skipif(
    not os.environ.get("INSEASON_REPLAY"), reason="Needs the historical cache"
)
def test_corrupt_later_real_events_outcomes_and_reprice():
    from fit.inseason import baseline, prices

    raw = baseline.RAW
    p = (
        pd.read_parquet(raw / "players.parquet")
        .dropna(subset=["gsis_id"])
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    times, full = events.feed(2024, p, 18)
    _, prev = events.feed(2023, p, 18)
    who = "00-0039150"
    players = {who: (2023, 1, pd.Timestamp(p.loc[who, "birth_date"]), "QB")}
    earlier = {who: events.timeline(who, events.lookup(events.reconcile(prev)), 18)}
    train = model.history()
    forecasts = pd.read_parquet(baseline.WORK / "forecasts.parquet")
    first = forecasts[
        (forecasts.player_id == who) & (forecasts.week == 8) & (forecasts.t == 2024)
    ].copy()
    assert len(first) == 5

    def quote(data, tr):
        obs = events.reconcile(events.available(data, times[8]))
        a, _ = events.build(2024, 8, obs, earlier, players)
        assert len(a) == 1
        x = first.assign(**a[0])
        for family in ("role", "full", "return"):
            param = 0 if family == "return" else 2
            x[[model.code(family, param) + j for j in model.PARTS]] = model.predict(
                x, model.learn(tr, 2024, family, param)
            )
        q = folds.apply(x, {"rule": "role2", "trust": 1.0})
        restored = folds.apply(x, {"rule": "return0", "trust": 1.0})
        return np.r_[
            restored.new_games.to_numpy(),
            q.new_games.to_numpy(),
            q.full2first_y.to_numpy(),
            *[
                prices.price(row, k, prices.pricing(k, 2024), "new")[1].ravel()
                for k in baseline.LEAGUES
                for row in (q, restored)
            ],
        ]

    expected = quote(full, train)
    changed = full.copy()
    late = changed.available > times[8]
    assert late.any()
    changed.loc[late, ["team", "id", "status"]] = ["XX", "wrong", "Out"]
    changed.loc[late, ["db", "pts", "snaps", "depth"]] = 1000.0
    train.loc[train.finish >= 2024, ["opener", "games_y", "points_y", "starts_y"]] = (
        999.0
    )
    np.testing.assert_array_equal(expected, quote(changed, train))


@pytest.mark.parametrize("family", ["local", "return"])
def test_contrast_constraints_use_original_feature_scales(family):
    from fit.inseason.local import contrasts, evidence

    params = model.learn(facts(), 2015, family, 4)
    _, _, sd, co = params
    delta, start = contrasts(family == "return")
    assert np.min((delta / np.r_[1.0, sd]) @ co.T - 0.04 * start[:, None]) >= -1e-7
    for h in range(1, 6):

        def response(s, bench=0, h=h):
            a = pd.DataFrame(
                [dict(slot=1, h=h, experience=0, age0=23, **evidence(9, s, bench))]
            )
            return model.predict(a, params)

        assert np.all(np.diff(np.vstack([response(n) for n in range(5)]), axis=0) > 0)
        assert np.all(response(3, 1) <= response(3) + 1e-7)


def test_player_bootstrap_preserves_schedule_weights():
    from fit.inseason.support import contributions

    # Two QBs in one cut, then one QB the next year. Repeated identity stays together.
    d = pd.DataFrame(
        {
            "t": [2020, 2020, 2021],
            "week": [1, 1, 1],
            "player_id": ["a", "b", "a"],
            "margin": [4, 12, 10],
        }
    )
    a, ci = contributions(d)
    assert a.loc["a", "weight"] == 0.75
    assert a.dollars.sum() == 9
    np.testing.assert_allclose(ci, [8, 12])
