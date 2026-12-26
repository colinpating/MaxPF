"""Us or KTC: how a call and a trade are scored, and the numbers Dynasty Desk shows."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1] / "fit/versus_ktc"
sys.path.insert(0, str(HERE))


@pytest.fixture(scope="module")
def vk():
    return pytest.importorskip("versus")


def board(**k):
    """One season, five players: score is KTC's and won is everything they returned."""
    d = pd.DataFrame(dict(t=2020, gid=list("abcde"), pos=["WR", "RB", "RB", "RB", "QB"], name=list("ABCDE"), ours=[50.0, 200, 210, 100, 100], exp=4,
                          score=[100.0, 104, 130, 60, 100], won=[60.0, 150, 90, 100, 100], left_ours=0.0, left_theirs=0.0))
    return d.assign(**k)


def test_every_price_is_on_the_same_scale(vk):
    d = vk.level(pd.concat([board(), board(t=2021, won=[1.0, 2, 3, 4, 5])]))
    for c in ("O", "K", "E", "T"):
        assert np.allclose(d.groupby("t")[c].sum(), d.groupby("t").Y.sum())
    assert (d[d.pos == "QB"].E / d[d.pos == "QB"].O).to_numpy() == pytest.approx(1)      # a position's only player keeps our total


def test_a_call_needs_20_percent_and_50_dollars(vk):
    d = pd.DataFrame(dict(pos="RB", O=[121.0, 119, 100, 59, 100], K=[100.0, 100, 121, 40, 0], gid=list("abcde"), exp=[0, 1, 2, 3, 4]))
    assert list(vk.side(d, "RB", "buy").gid) == ["a", "d", "e"]
    assert list(vk.side(d, "RB", "sell").gid) == ["c"]
    assert vk.side(d.assign(O=d.O / 3, K=d.K / 3), "RB", "buy").empty
    assert list(vk.side(d.assign(pos="QB"), "QB", "buy").gid) == ["d", "e"]                # quarterbacks count from year four


def test_the_trade_pairs_players_at_the_same_ktc_price(vk):
    d = pd.DataFrame(dict(t=2020, exp=4, gid=list("wxyz"), pos=["WR", "RB", "RB", "RB"], O=[50.0, 200, 200, 110], K=[100.0, 110, 125, 100], Y=[60.0, 150, 900, 900]))
    got = vk.trade(d, "WR")
    assert (got["years"], got["backs"], got["price"]) == ([90.0], 1, 110)                 # y costs too much, z is no call
    assert vk.trade(d, "WR", mine=False)["backs"] == 2


def test_ktc_tight_end_setting_lifts_only_tight_ends(vk):
    s, pos = pd.Series([5000.0, 3000, 0]), pd.Series(["WR", "TE", "TE"])
    assert list(vk.sys.modules["boards"].tight_end_plus(s, pos)) == [5000, 3351, 0]


@pytest.mark.parametrize("key", ["sf", "1qb"])
def test_the_desk_file_comes_from_the_results(vk, key):
    res = json.loads((HERE / "results.json").read_text())[key]
    december, august = (res["main"][m]["calls"] for m in ("December", "August"))
    assert res["status"] == {c: vk.status(c, december, august) for c in december}
    assert json.loads((HERE / f"site-{key}.json").read_text()) == json.loads(json.dumps(vk.page(key, res)))
    trust = {c for c, s in res["status"].items() if s == "trust"}
    assert trust == {"buy RB", "sell WR"} | ({"sell QB"} if key == "sf" else set())       # RESULTS.md and the card's headline
