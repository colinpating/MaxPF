"""Release gate. Set REDUX_REPLAY to a fresh offline run on the pinned inputs."""

import gzip
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fit.ktc import asof

K = asof.K
C = K / "current"


def test_append_only(tmp_path):
    row = {"as_of": "2026-12-21T03:00:00+03:00", "n": 2.235132312321394}
    f = asof.write_once(tmp_path, row)
    assert f == asof.write_once(tmp_path, row)
    with pytest.raises(FileExistsError):
        asof.write_once(tmp_path, dict(row, n=3))
    assert f.name == "2026-12-21T00-00-00Z.json.gz"
    assert json.loads(gzip.decompress(f.read_bytes())) == row
    assert f.read_bytes() == asof.write_once(tmp_path / "second", row).read_bytes()
    assert asof.utc(row["as_of"]) == "2026-12-21T00:00:00Z"
    with pytest.raises(ValueError):
        asof.utc("2026-12-21")


def test_existing_plain_release_is_immutable(tmp_path):
    row = {"as_of": "2026-12-21T00:00:00Z"}
    plain = tmp_path / "2026-12-21T00-00-00Z.json"
    plain.write_text(json.dumps(row, separators=(",", ":")) + "\n")
    assert asof.write_once(tmp_path, row) == plain
    with pytest.raises(FileExistsError):
        asof.write_once(tmp_path, dict(row, different=True))
    assert list(tmp_path.iterdir()) == [plain]


@pytest.mark.parametrize("key", ["sf", "1qb"])
def test_release_vectors(key):
    active = json.loads((C / "roster_titles.json").read_text())
    suffix = "_1qb" if key == "1qb" else ""
    name = f"dynasty_title{suffix}.csv"
    ref = pd.read_csv(C / name).set_index("player_id")
    projected = ref.filter(regex="^t20")
    eligible = (ref.g + ref.g_prev >= 4) | ref.prior_weight.notna()
    assert ref.method.eq(np.where(eligible, "one", "old")).all()
    assert projected.shape[1] == 5 and np.isfinite(projected[eligible]).all().all()
    assert (projected[eligible] >= 0).all().all()
    assert ref.loc[~eligible, [*projected.columns, "title3", "title5"]].isna().all().all()
    archived = asof.amounts(C, key, range(2027, 2032))
    assert all(len(archived[i]["annual"]) == (5 if ok else 0) for i, ok in eligible.items())
    if active["built"] == "2026-12-20" and active["week"] == 14:
        assert ref.method.value_counts().to_dict() == {"one": 709, "old": 94}
    # Even without the NFL cache, verify the annual arithmetic of the public comparison.
    quoted = pd.read_csv(C / f"ktc_vs_dynasty_title{suffix}.csv").set_index("player_id")
    i = ref.index[ref.method == "one"].intersection(quoted.title5.dropna().index)
    assert len(i) > 100
    np.testing.assert_allclose(
        projected.loc[i].values @ (1.08 ** -np.arange(5)),
        quoted.loc[i, "title5"],
        atol=0.001,
        rtol=0,
    )
    if "REDUX_REPLAY" not in os.environ:
        return
    directory = Path(os.environ["REDUX_REPLAY"])
    fresh = json.loads((directory / "roster_titles.json").read_text())
    assert fresh["week"] == active["week"]
    got = pd.read_csv(directory / name).set_index("player_id")
    assert ref.index.is_unique and got.index.is_unique
    assert set(got.index) == set(ref.index)
    got = got.loc[ref.index]
    assert ref.method.equals(got.method)
    np.testing.assert_allclose(
        got[projected.columns], projected, atol=1e-8, rtol=0, equal_nan=True
    )
    np.testing.assert_allclose(got.title5, ref.title5, atol=1e-8, rtol=0)
    np.testing.assert_allclose(got.prior_weight, ref.prior_weight, equal_nan=True)

    def league(doc):
        return next(l for l in doc["leagues"] if l["key"] == key)

    for k in ["players", "teams", "ktc_picks", "years", "disc"]:
        assert league(fresh)[k] == league(active)[k], k
    assert (
        json.loads((directory / "pick_values.json").read_text())[key]
        == json.loads((C / "pick_values.json").read_text())[key]
    )
    assert (
        json.loads((directory / "display.json").read_text())[key]
        == json.loads((C / "display.json").read_text())[key]
    )


@pytest.mark.parametrize("league", ["sf", "1qb"])
@pytest.mark.skipif(
    not os.environ.get("REDUX_REFIT"), reason="Needs the pinned NFL cache"
)
def test_fit_from_archived_inputs(tmp_path, league):
    """Rebuild player metadata and both league fits from the pinned vintage."""
    import subprocess
    import sys

    doc = json.loads((C / "roster_titles.json").read_text())
    week = doc["week"]
    if os.environ.get("REDUX_EXPECT_WEEK"):
        assert week == int(
            os.environ["REDUX_EXPECT_WEEK"]
        ), "No reference for the requested release"
    name = "dynasty_title" + ("_1qb" if league == "1qb" else "") + ".csv"
    frame = pd.read_csv(C / name, float_precision="round_trip")
    cols = list(frame.filter(regex="^t20"))
    metadata = tmp_path / "player_metadata.csv"
    subprocess.run(
        [sys.executable, "-I", str(K / "player_metadata.py"), str(metadata), str(week)],
        check=True,
        cwd=tmp_path,
    )
    env = dict(os.environ, PROSPECTS_FILE=str(C / "prospect_recent.csv"))
    subprocess.run(
        [
            sys.executable,
            str(K / "one_method.py"),
            league,
            str(tmp_path / name),
            str(week),
            "--metadata",
            str(metadata),
        ],
        check=True,
        cwd=tmp_path,
        env=env,
    )
    result = pd.read_csv(tmp_path / name).set_index("player_id")
    assert result.index.is_unique and set(result.index) == set(frame.player_id)
    result = result.loc[frame.player_id]
    pd.testing.assert_frame_equal(
        result[["name", "pos", "g", "g_prev", "prior_weight"]],
        frame.set_index("player_id")[["name", "pos", "g", "g_prev", "prior_weight"]],
    )
    np.testing.assert_allclose(result[cols], frame[cols], rtol=0, atol=1e-8)
    assert result.method.tolist() == frame.method.tolist()
