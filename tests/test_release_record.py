"""A price change between refreshes needs its own archive record, or Wednesday's refresh stops."""
import json
import shutil
from datetime import timedelta
from pathlib import Path

import pandas as pd
import pytest

from fit.ktc import release

asof, moves = release.asof, release.moves
K = Path(release.__file__).resolve().parent
CURRENT, ARCHIVE = K / "current", K / "archive"


def last(current=CURRENT, root=ARCHIVE):
    stamp = json.loads((current / "calendar.json").read_text())["as_of"]
    return moves.read_record(root / (stamp.replace(":", "-") + ".json.gz"))


def after(record, **change):
    return {**record, "as_of": asof.utc(pd.Timestamp(record["as_of"]) + timedelta(days=7)), **change}


def test_the_next_refresh_can_start_from_the_published_prices():
    record = last()
    assert moves.previous(ARCHIVE, CURRENT, after(record)) == record, "current/ changed. Run fit/ktc/release.py"
    assert record["model_hash"] == asof.model_hash(), "The pricing code changed. Run fit/ktc/release.py"


@pytest.fixture
def rebuilt(tmp_path, monkeypatch):
    """The published build with one young back's price and one pick changed by hand."""
    shutil.copytree(CURRENT, tmp_path / "current")
    shutil.copytree(ARCHIVE, tmp_path / "archive")
    monkeypatch.setattr(asof, "pick_inputs", lambda: "slots")
    old = last()
    back = next(i for i in old["shadow_overrides"]["sf"] if old["players"]["sf"][i]["prior"])
    path = tmp_path / "current/dynasty_title.csv"
    x = pd.read_csv(path, float_precision="round_trip")
    x.loc[x.player_id == back, "t2028"] += 1
    x.to_csv(path, index=False)
    book = json.loads((tmp_path / "current/pick_values.json").read_text())
    book["1qb"]["picks"][0]["t"][1] += 2
    (tmp_path / "current/pick_values.json").write_text(json.dumps(book))
    latest = tmp_path / "latest.json"
    latest.write_text(json.dumps(dict(generated=old["provider_utc"]["rosters"])))
    return old, back, latest, dict(current=tmp_path / "current", root=tmp_path / "archive")


def test_a_rebuild_gets_its_own_record(rebuilt):
    old, back, latest, where = rebuilt
    with pytest.raises(ValueError, match="disagree with the archive"):
        moves.previous(where["root"], where["current"], after(old))
    release.main(latest, **where)
    new = last(**where)
    assert moves.previous(where["root"], where["current"], after(new)) == new
    assert new["inputs_from"] == old["as_of"] and new["games"] == old["games"]
    # The earlier back method keeps its distance from the live price.
    for y, v in old["shadow_overrides"]["sf"][back].items():
        gap = new["players"]["sf"][back]["annual"][y] - new["shadow_overrides"]["sf"][back][y]
        assert gap == pytest.approx(old["players"]["sf"][back]["annual"][y] - v)
    doc = json.loads((where["current"] / "calendar.json").read_text())
    moved = {(r["lg"], r["id"]): r for r in doc["changes"] if abs(r["price"] - r["old"]) > .01}
    assert len(moved) == 2 and doc["previous"] == old["as_of"]
    r = moved["sf", back]
    assert r["news"] == pytest.approx(37 / 1.08) and r["calendar"] == r["release"] == 0


def test_a_new_method_is_a_release_and_new_games_need_a_refresh(rebuilt, monkeypatch):
    old, back, latest, where = rebuilt
    monkeypatch.setattr(asof, "model_hash", lambda: "new method")
    new = release.build(where["current"], latest, old, "2027-01-01T00:00:00Z")
    r = next(r for r in release.pointer(old, new)["changes"] if r["id"] == back)
    assert r["news"] == 0 and r["release"] == pytest.approx(37 / 1.08)
    latest.write_text(json.dumps(dict(generated="2027-01-01T00:00:00Z")))
    with pytest.raises(ValueError, match="Run refresh.sh"):
        release.main(latest, **where)


def test_a_new_mixing_weight_needs_a_refit(rebuilt):
    """The earlier method's own NFL estimate counts for less under a heavier draft weight, so its price can't be carried over."""
    old, back, latest, where = rebuilt
    path = where["current"] / "dynasty_title.csv"
    x = pd.read_csv(path, float_precision="round_trip")
    x.loc[x.player_id == back, "prior_weight"] += .1
    x.to_csv(path, index=False)
    with pytest.raises(ValueError, match="mixing weight"):
        release.main(latest, **where)


def test_refit_uses_fresh_rb_prices_and_rejects_stale_comparisons(tmp_path):
    """New career factors require new no-overlay terms on the same players."""
    old = last()
    for lg in ("sf", "1qb"):
        d = old["shadow_overrides"][lg]
        assert d
        path = tmp_path / f"shadow-{lg}.json"
        path.write_text(json.dumps(d))
        assert release.refitted_backs(tmp_path, lg, old, old["players"][lg]) == d
        bad = json.loads(path.read_text())
        first = next(iter(bad))
        bad[first][str(old["season"] + 5)] += 1
        path.write_text(json.dumps(bad))
        with pytest.raises(ValueError, match="Inconsistent RB refit"):
            release.refitted_backs(tmp_path, lg, old, old["players"][lg])
        del bad[first]
        path.write_text(json.dumps(bad))
        with pytest.raises(ValueError, match="RB population"):
            release.refitted_backs(tmp_path, lg, old, old["players"][lg])


def test_refit_requires_the_frozen_board(rebuilt):
    old, _, latest, where = rebuilt
    with pytest.raises(ValueError, match="unchanged board"):
        release.main(latest, refit=True, **where)
