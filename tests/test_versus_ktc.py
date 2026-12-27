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
    d = pd.DataFrame(dict(t=2020, gid=list("abcde"), pos=["WR", "RB", "RB", "RB", "QB"], name=list("ABCDE"), ours=[50.0, 200, 210, 100, 100], exp=4, pick=1,
                          score=[100.0, 104, 130, 60, 100], won=[60.0, 150, 90, 100, 100], left_ours=0.0, left_theirs=0.0))
    return d.assign(**k)


def test_every_price_is_on_the_same_scale(vk):
    d = vk.level(pd.concat([board(), board(t=2021, won=[1.0, 2, 3, 4, 5])]))
    for c in ("O", "K", "E", "T"):
        assert np.allclose(d.groupby("t")[c].sum(), d.groupby("t").Y.sum())
    assert (d[d.pos == "QB"].E / d[d.pos == "QB"].O).to_numpy() == pytest.approx(1)      # a position's only player keeps our total


def test_a_call_needs_20_percent_and_50_dollars(vk):
    d = pd.DataFrame(dict(pos="RB", O=[121.0, 119, 100, 59, 100], K=[100.0, 100, 121, 40, 0], gid=list("abcde"), exp=[0, 1, 2, 3, 4], pick=1))
    assert list(vk.side(d, "RB", "buy").gid) == ["a", "d", "e"]
    assert list(vk.side(d, "RB", "sell").gid) == ["c"]
    assert vk.side(d.assign(O=d.O / 3, K=d.K / 3), "RB", "buy").empty
    young, old = (list(vk.side(d.assign(pos="QB"), g, "buy").gid) for g in ("young QB", "QB"))
    assert (young, old) == (["a"], ["d", "e"])                                           # three seasons, then a veteran
    early, late = (list(vk.side(d.assign(pick=[64, 1, 1, 65, 300]), g, "buy").gid) for g in ("RB", "late RB"))
    assert (early, late) == (["a"], ["d", "e"])                                          # round two ends at pick 64


def test_the_trade_pairs_players_at_the_same_ktc_price(vk):
    d = pd.DataFrame(dict(t=2020, exp=4, gid=list("vwxyz"), pos=["RB", "WR", "RB", "RB", "RB"], O=[200.0, 50, 200, 200, 110], K=[100.0, 100, 110, 125, 100],
                          Y=[30.0, 60, 150, 900, 900], pick=[65, 1, 64, 1, 1]))
    got = vk.trade(d, vk.SELL["WR"], vk.BUY)
    assert (got["years"], got["backs"], got["price"]) == ([90.0], 1, 110)                 # v went in round three, y costs too much, z is no call
    late, early = (lambda g: vk.drafted(g, "RB", False)), (lambda g: vk.drafted(g, "RB", True))
    got = vk.trade(d, late, early)
    assert (got["years"], got["backs"]) == ([495.0], 2)                                   # x and z against v, whatever we thought


def test_ranges_weigh_seasons_like_the_gain(vk):
    """One back in 2020 and a hundred in 2021 still count half each."""
    many = [f"b{i}" for i in range(100)]
    d = pd.DataFrame(dict(gid=["w", "a", "w", *many], t=[2020] * 2 + [2021] * 101, exp=4, pick=1, pos=["WR", "RB", "WR", *["RB"] * 100],
                          O=[50.0, 200, 50, *[200] * 100], K=100.0, Y=[0.0, 100, 0, *[0] * 100]))
    got = vk.trade(d, vk.SELL["WR"], vk.BUY)
    assert got["years"] == [100.0, 0.0] and got["gain"] == 50 and got["seasons"] == [0, 100] and got["players"][1] == 50
    # The mixes too: swapping 2020's two players earns $100, and 2021's hundred don't move.
    d = pd.DataFrame(dict(gid=["a", "b", *many], t=[2020] * 2 + [2021] * 100, O=[100.0, 101, *[100] * 100], Y=[100.0, 0, *[0] * 100]))
    price = np.array([101.0, 100, *[100] * 100])
    assert vk.score(d, price)["trades"] == 50
    got = vk.ranges(d, price)
    assert got["seasons"]["trades"] == [0, 100] and got["players"]["trades"][1] == 50


def test_boards_only_use_what_was_out(vk):
    days = pd.DatetimeIndex(["2020-12-10", "2020-12-17", "2020-12-24"])
    latest = vk.sys.modules["boards"].latest
    assert [latest(days, d) for d in ("2020-12-17", "2020-12-23", "2020-12-24")] == [1, 1, 2]
    assert latest(days, "2020-12-09") is None and latest(days, "2021-01-05") is None


def test_ktc_tight_end_setting_follows_the_live_rule(vk):
    """Same answer as compare_ktc.tep_value on the published list, whoever else is being looked at."""
    ktc = pytest.importorskip("compare_ktc")
    path = Path(ktc.__file__).parent / "current/ktc.csv"
    x = pd.read_csv(path)
    full = pd.DataFrame(dict(pos=x.pos, ktc=x.sf.astype(float)))
    full["rank"] = full.ktc.rank(ascending=False, method="first")
    want = ktc.tep_value(full)
    some = full.index[full.ktc > 0][::7]
    got = vk.sys.modules["boards"].tight_end_plus(full.ktc[some], full.pos[some], full.ktc[full.ktc > 0])
    assert (full.pos[some] == "TE").sum() > 5 and np.abs(got - want[some]).max() <= 1      # ties can swap a place


@pytest.mark.parametrize("key", ["sf", "1qb"])
def test_the_desk_file_comes_from_the_results(vk, key):
    res = json.loads((HERE / "results.json").read_text())[key]
    december, august = (res["main"][m]["calls"] for m in ("December", "August"))
    assert res["status"] == {c: vk.status(c, december, august) for c in december}
    assert json.loads((HERE / f"site-{key}.json").read_text()) == json.loads(json.dumps(vk.page(key, res)))
    trust = {c for c, s in res["status"].items() if s == "trust"}
    assert trust == {"buy RB", "sell WR"} | ({"sell QB"} if key == "sf" else set())       # RESULTS.md and the card's headline
    # The card's advice on two backs, and the warning not to sell an early-round one on our price.
    look = res["rounds"]["RB"]
    assert all(min(look[k]["years"]) > 0 for k in ("career", "august")) and np.mean(look["without_best3"]) > 0
    assert res["status"]["sell RB"] == "ktc" and res["status"]["buy late RB"] == "mixed"
