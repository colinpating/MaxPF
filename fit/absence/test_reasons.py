"""Small offline examples. The separate sanity report is never a CI gate."""

import numpy as np
import pandas as pd
import reasons
from book import arr, book4, combine
from labels import classify
from reasons import SPEC, attach, new_weight, weekly_weight


def test_injury_priority_and_active_starter_requirement():
    d = pd.DataFrame(
        {
            "player_id": list("abcdefghij"),
            "team": ["X"] * 9 + ["Y"],
            "week": 1,
            "pos": "RB",
            "depth": [1, 2, 2, 2, 2, 1, 1, 2, 2, 2],
            "carries": [9, 0, np.nan, np.nan, 0, np.nan, np.nan, 0, 7, 0],
            "offense_pct": [
                0.72,
                0.1,
                np.nan,
                np.nan,
                0.1,
                np.nan,
                np.nan,
                0.55,
                np.nan,
                0.1,
            ],
            "targets": 0,
            "attempts": 0,
            "code": ["A01"] * 3 + ["R01"] + ["A01"] * 6,
            "status": [
                "ACT",
                "ACT",
                "INA",
                "RES",
                "ACT",
                "INA",
                "ACT",
                "ACT",
                "ACT",
                "ACT",
            ],
            "report_status": ["", "Out", "Questionable", "", "", "", "", "", "", ""],
            "medical": [False, True, True, *[False] * 7],
        }
    )
    x = classify(d)
    assert list(x.reason) == [
        "normal",
        "injured",
        "injured",
        "injured",
        "blocked",
        "inactive",
        "low",
        "normal",
        "normal",
        "low",
    ]
    assert x.loc[4, "ahead"] == "a"
    d.loc[0, ["offense_pct", "carries"]] = [0.30, 2]
    assert classify(d).loc[4, "reason"] == "low"


def test_absent_is_not_healthy_and_questionable_is_not_automatically_hurt():
    a = pd.DataFrame(
        {
            "player_id": ["a", "b"],
            "pos": "WR",
            "team": "P",
            "week": 2,
            "carries": [np.nan, 0],
            "targets": 0,
            "attempts": 0,
            "offense_pct": np.nan,
            "depth": np.nan,
            "status": ["", "ACT"],
            "report_status": ["", "Questionable"],
            "code": "",
            "medical": [False, True],
        }
    )
    assert classify(a).reason.tolist() == ["unknown", "unknown"]


def test_asof(monkeypatch):
    weeks = pd.DataFrame(
        {
            "season": [2018, 2019, 2020, 2020, 2021],
            "entry": 2019,
            "week": [1, 16, 4, 5, 1],
            "player_id": "p",
            "pos": "QB",
            "reason": ["blocked", "blocked", "injured", "blocked", "injured"],
            "played": False,
            "status": "ACT",
        }
    )
    monkeypatch.setattr(reasons, "weekly", lambda: weeks)
    x = pd.DataFrame(
        {
            "t": [2019, 2020],
            "entry": 2019,
            "player_id": "p",
            "pos": "QB",
            "year": [1, 2],
        }
    )
    z = attach(x, week=4)
    assert z.injured.tolist() == [0, 1] and z.blocked.tolist() == [0, 1]


def test_no_change_without_evidence_and_bounded_ramp():
    d = pd.DataFrame(
        {
            "pos": ["QB", "TE", "RB", "WR"],
            "exp": 0,
            "career": 0,
            "year": 1,
            "injured": 0,
            "blocked": 0,
            "pick": 1,
        }
    )
    cases = {p: [0.5, 0.5, True, False] for p in d.pos}
    for week in range(15):
        live = weekly_weight(d.pos, d.career, d.exp, week, SPEC)
        np.testing.assert_array_equal(new_weight(d, cases, week), live)
        higher = new_weight(d.assign(injured=week), cases, week)
        assert (live <= higher).all() and (higher <= 1).all()
        if week == 0:
            np.testing.assert_array_equal(higher, 1)
    # More protection can mark a player down if his NFL price is the better endpoint.
    x = d.assign(injured=6, weight=live, linked=[True, True, False, True])
    for j in range(5):
        x[f"base{j}"] = 2 - live
        x[f"n{j}"] = 2.0
        x[f"p{j}"] = 1.0
    delta = reasons.prediction(x, cases) - arr(x, "base")
    assert (delta[x.linked] < 0).all() and (delta[~x.linked] == 0).all()


def test_peer_changes_self_and_horizon():
    d = pd.DataFrame({"player_id": ["x", "y"], "t": 2018, "kind": "young"})
    for j in range(5):
        d["base" + str(j)] = [1, 1.2] if j == 0 else [0, 0]
        d["cash" + str(j)] = [0, 2] if j == 0 else [np.nan, np.nan]
    pred = arr(d, "base")
    pred[1, 0] = 0.9
    gain, count, flips, *_ = combine(book4(d, d, pred[None], 1, validate=True))
    assert list(count) == [1, 1]
    assert np.all(flips == 1) and np.all(gain == -74)
