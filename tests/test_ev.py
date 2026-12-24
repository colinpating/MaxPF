"""Adoption, forecast direction, pinning and rollback contract."""

import gzip
import json
import os
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from fit.ev.runtime import MODEL, apply, features, predict
from fit.ev.evaluate import robust
from fit.ktc import nflweek, rollback

ROOT = Path(__file__).resolve().parents[1]
K = ROOT / "fit/ktc"


def test_earlier_fold_coefficients_and_shape():
    cfg = json.loads(MODEL.read_text())
    assert cfg["through"] == 2025 and cfg["season"] == 2026
    assert len(cfg["model"]) == 3
    for h in cfg["model"]:
        assert np.min(h["prices"]) >= 0
        for k, _, b in h["parts"]:
            assert k > 0 and np.min(b) >= 0
            assert np.sum(b[6:]) > 0


def test_delete_two_handles_negative_shared_pair():
    i = np.array([0, 1, 2, 3, 0])
    j = np.array([1, 2, 3, 0, 2])
    g = np.array([3, -6, 4, 7, 1.0])
    result = robust(np.arange(4), i, j, g)
    assert result[0] == min(g[(i != x) & (j != x)].sum() for x in range(4))
    assert result[1] == min(
        g[~np.isin(i, [x, y]) & ~np.isin(j, [x, y])].sum()
        for x in range(4)
        for y in range(4)
    )


def test_release_matches_rule():
    d = pd.read_csv(MODEL.parent / "factorial.csv")
    e = d[(d.start == 2021) & (d.before == "-") & (d.after == "E")]
    assert set(e.lg) == {"sf", "1qb"}
    assert (e.rmse1 <= e.rmse0).all() and (e.min2 > 0).all()
    assert (e.expectation > 0).all() and (e.market > 0).all()
    np.testing.assert_allclose(e.gain * 0.5, e.expectation, atol=1.0e-6)
    for drop in ["EDS", "ECS", "ECD"]:
        part = d[(d.before == drop) & (d.after == "ECDS")]
        assert len(part) == 2 and (part.min2 < 0).any()


def test_archive_signed_off_pair():
    releases = sorted((K / "archive").glob("*.json.gz"))
    old, new = [json.load(gzip.open(p)) for p in releases[:2]]
    assert new["picks"] == old["picks"] and old["board_version"] == new["board_version"]
    for lg in ("sf", "1qb"):
        assert len(new["shadow_overrides"][lg]) == 62
        for pid, asset in old["players"][lg].items():
            if asset["method"] != "one":
                continue
            shadow = new["shadow_overrides"][lg].get(
                pid, new["players"][lg][pid]["annual"]
            )
            assert shadow == asset["annual"]
            for year in ["2030", "2031"]:
                assert new["players"][lg][pid]["annual"][year] == shadow[year]


def test_no_double_count_floor_or_moving_late_years():
    years = list("abcde")
    frame = pd.DataFrame(
        dict(
            player_id=["a", "b"],
            pos=["RB", "WR"],
            method="one",
            **{y: [1.0, 1.0] for y in years},
        )
    )
    change = {
        "a": np.array([[10.0, 5.0], [-40.0, 5.0], [0.0, 5.0]]),
        "b": np.ones((3, 2)),
    }
    apply(frame, years, "sf", 0.1, [1.2, 1.2], change)
    np.testing.assert_allclose(frame[years], [[2.2, 0, 1, 1, 1], [1] * 5])


def test_rollback_requires_mature_distinct_weekly_closes():
    players = {str(i): dict(method="one", annual={"2027": 2}) for i in range(100)}
    history = [
        dict(
            as_of=str(j),
            season=2026,
            week=j,
            players={"sf": players},
            shadow_overrides={"sf": {i: {"2027": 1} for i in players}},
        )
        for j in range(1, 9)
    ]
    assert "Pending" in rollback.check(history, "sf", {})
    cash = {2027: {i: 37 for i in players}}
    assert "Pending" in rollback.check(history[:7] * 2, "sf", cash)
    assert "REVIEW ROLLBACK" in rollback.check(history, "sf", cash)
    assert "Keep monitoring" in rollback.check(
        history, "sf", {2027: {i: 74 for i in players}}
    )


def test_final_regular_season_only(tmp_path):
    s = pd.DataFrame(
        dict(
            season=2026,
            week=np.repeat([17, 18], 16),
            game_type="REG",
            home_score=10.0,
            away_score=20.0,
            home_team="a",
            away_team="b",
        )
    )
    f = tmp_path / "sched.parquet"
    s.loc[31, "home_score"] = np.nan
    s.to_parquet(f)
    assert nflweek.evidence_week(tmp_path, 2026) == 17
    s.fillna(10).to_parquet(f)

    def publish(n):
        pd.DataFrame(dict(team=range(n), season_type="REG", week=18)).to_parquet(
            tmp_path / "stats_player_week_2026.parquet"
        )

    publish(31)
    with pytest.raises(ValueError, match="ahead"):
        nflweek.evidence_week(tmp_path, 2026)
    publish(32)
    assert nflweek.evidence_week(tmp_path, 2026) == 18


@pytest.mark.skipif(not os.getenv("REDUX_REFIT"), reason="Pinned NFL inputs")
def test_frozen_football_and_calendar():
    cfg = json.loads(MODEL.read_text())
    a = features(Path(os.environ["RAW"]), 2026, 15, cfg)
    assert len(a) == 66
    pred = predict(a, cfg)
    for rate in ["hybrid", "success", "explosive", "contact", "ypt", "yprr", "tprr"]:
        better = a.copy()
        better[rate] += 0.2
        assert (predict(better, cfg) >= pred - 1e-9).all(), rate
    for clock in range(19):
        np.testing.assert_allclose(predict(a.assign(week=clock), cfg), pred, atol=1e-10)
    # No direct penalty just because his teammates ran well. They may still
    # predict the role in both methods and interact with a physical bound.
    assert cfg["role"] < 0
    assert np.max(abs(predict(a.assign(blocking=1.0), cfg) - pred)) < 1e-10
    assert np.max(abs(predict(a.assign(hybrid=a.hybrid - 0.5), cfg) - pred)) > 0.1


def test_context_uses_only_earlier_games():
    from fit.ev.situation import role

    p = pd.DataFrame(
        {"player_id": list("aabbab"), "team": ["LV"] * 6, "week": [1, 1, 2, 2, 2, 3]}
    )
    first = role(p)
    assert first[0] == first[1] == 1 / 3
    assert first[2] == first[3] == 5 / 17
    assert first[4] == 7 / 17
    p.loc[5, "player_id"] = "a"
    np.testing.assert_array_equal(first[:5], role(p)[:5])


@pytest.mark.skipif(not os.getenv("REDUX_REFIT"), reason="Pinned Week 15 inputs")
def test_fixed_evidence_week15():
    from fit.ktc.reprice import prices
    from fit.ktc.moves import limit, vectors

    last = prices(K / "current", 15, 14)
    current = prices(K / "current", 15, 15)
    for lg, suffix in [("sf", ""), ("1qb", "_1qb")]:
        old = vectors(last[lg], 2026)
        new = vectors(current[lg], 2026)
        ref = (
            pd.read_csv(K / "current" / f"dynasty_title{suffix}.csv")
            .query('method=="one"')
            .set_index("player_id")
        )
        assert set(old) == set(new) == set(ref.index)
        np.testing.assert_allclose(
            np.stack([current[lg][p] for p in ref.index]),
            ref.filter(regex="^t20").values,
            atol=1e-7,
            rtol=0,
        )
        assert all(abs(new[p] - v) <= limit(v) for p, v in old.items())


def test_week15_research_rerun_matches_backs(tmp_path):
    """Replay all seven arms from raw PAR deltas, without the external fold caches."""
    from fit.ev.optimize import MODES
    from fit.rb_efficiency.scoring import quotes

    # t=2026 rows from each arm's prediction parquet, before price conversion.
    fixture = Path(__file__).parent / "fixtures/ev_deltas.csv"
    pred = pd.read_csv(fixture, float_precision="round_trip")
    rows = []
    for arm in [*MODES, "selected", "previous"]:
        for lg in ("sf", "1qb"):
            quotes(lg, pred[pred.arm == arm], tmp_path)
            current = pd.read_csv(tmp_path / f"current-{lg}.csv")
            rows.append(current.assign(arm=arm, league=lg))
    actual = pd.concat(rows).to_csv(index=False, float_format="%.5f")
    assert actual.encode() == (MODEL.parent / "backs.csv").read_bytes()
