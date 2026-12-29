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
    assert trust == {"buy RB", "sell WR", *(["sell QB"] if key == "sf" else ["buy young QB", "sell late RB"])}      # RESULTS.md and the card's headline
    # The card's advice on two backs, and the warning not to sell an early-round one on our price.
    look = res["rounds"]["RB"]
    assert all(min(look[k]["years"]) > 0 for k in ("career", "august")) and np.mean(look["without_best3"]) > 0
    assert res["main"]["December"]["calls"]["sell RB"]["each"] > .5 and res["status"]["buy late RB"] == "mixed"
    assert [c for c, s in res["status"].items() if s == "ktc"] == (["buy QB"] if key == "sf" else [])


@pytest.mark.parametrize("key", ["sf", "1qb"])
def test_what_the_timing_card_says(vk, key):
    site = json.loads((HERE / f"site-{key}.json").read_text())
    when = site["timing"]
    assert when == json.loads(json.dumps(vk.timing.shown(json.loads((HERE / "timing.json").read_text())[key])))
    backs = dict(zip(when["days"], when["change"]["RB"]))
    assert when["years"] == 6 and backs["05-10"][1] == backs["08-28"][1] == 0                  # down by May and still down in August, every time
    assert site["drift"]["sell WR"][1] == 5 and site["drift"]["sell WR"][0] < site["drift"]["buy RB"][0] - .05
    left = json.loads((HERE / "own_team.json").read_text())[key]["ktc"]
    assert site["moved"] == left["one_season"]
    for part in ("one_season", "one_season_plain_points"):                                      # KTC overpays except at quarterback
        assert all(left[part][p][0] < left[part][p][1] - .1 and left[part][p][2] >= 4 for p in ("RB", "WR", "TE"))


@pytest.mark.parametrize("key", ["sf", "1qb"])
def test_what_is_left_leaves_the_team_signs_out(vk, key):
    """Otherwise the signs would be graded partly with their own prices."""
    current = HERE.parent / "ktc/current"
    book = next(x for x in json.loads((current / "roster_titles.json").read_text())["leagues"] if x["key"] == key)
    d = pd.read_csv(current / f"dynasty_title{'' if key == 'sf' else '_1qb'}.csv").set_index("player_id")
    ours = pd.Series(vk.left(key, book)[0])
    price = pd.Series(37 * d.filter(regex=r"^t20\d\d$").to_numpy() @ 1.08 ** -np.arange(5), d.index)[ours.index]
    keep, some = d.keep_later[ours.index], price > 5
    assert ours.sum() == pytest.approx(price.sum(), rel=1e-3)
    assert (ours / price)[some & (keep < .9)].min() > 1 > (ours / price)[some & (keep == 1)].max()


@pytest.fixture(scope="module")
def own():
    try:
        return pytest.importorskip("own_team")
    except FileNotFoundError:
        pytest.skip("needs the roster files")


def test_an_extension_during_a_season_counts_once_it_was_signed(own):
    for (i, year), week in own.LATE.items():
        signed = lambda season, w: any(y == year for _, y in own.deals(season, w)[i])
        assert not signed(year, week - 1) and signed(year, week) and signed(year + 1, 0)


def test_midseason_prices_use_the_cuts_from_the_season_before(own):
    d, size = pd.DataFrame(dict(t=[2020, 2021])), pd.DataFrame(dict(moved=[1.0, 1], rival=[0.0, 0]))
    cuts = {t: ((k, k), (1, 1)) for t, k in {2019: .9, 2020: .8, 2021: .7}.items()}
    assert own.keep(d, size, cuts, week=15)[:, 0] == pytest.approx([.9, .8])                    # this season's prizes aren't in yet
    assert own.keep(d, size, cuts)[:, 0] == pytest.approx([.8, .7])


@pytest.fixture(scope="module")
def fixes():
    return pytest.importorskip("fixes")


def test_a_job_is_read_from_who_started(fixes):
    line = lambda who, season, weeks, team: [dict(player_id=who, season=season, week=w, team=team) for w in weeks]
    late = range(10, 16)
    top = pd.DataFrame(line("kept", 2020, late, "A") + line("kept", 2021, [2], "A")             # his team's first game came in Week 2
                       + line("neither", 2021, [3], "A") + line("back", 2020, range(1, 10), "B") + line("lost", 2020, late, "B")
                       + line("won", 2021, [1], "B") + line("back", 2021, [1], "C") + line("hurt", 2020, late, "D") + line("sub", 2021, [1], "D")
                       + line("hurt", 2021, [2], "D") + line("early", 2020, late, "E") + line("early", 2021, [1], "E")).sort_values("week")
    names = ["kept", "back", "won", "lost", "neither", "hurt", "early", "kept"]
    d = pd.DataFrame(dict(gid=names, t=2020, pos=["QB"] * 7 + ["RB"]))
    hurt = {(2020, "hurt"), (2020, "early")}                                                       # early opened anyway, so he kept the job
    assert list(fixes.jobs(d, top, hurt)) == ["kept", "back", "won", "lost", "neither", "hurt", "kept", ""]
    assert fixes.jobs(d, top)[5] == "lost"


def test_job_factors_only_use_what_had_happened_by_then(fixes):
    n = fixes.PULL                                                                       # as many earlier cases as the pull toward 1
    d = pd.DataFrame(dict(t=[2015] * 2 * n + [2016, 2016], O=100.0, ours=193.0, y1=100.0, y2=100.0, y3=0.0, y4=0.0, y5=0.0, r1=[40.0] * n + [160.0] * n + [0, 0],
                          r2=9e9, r3=9e9, r4=9e9, r5=9e9))                                # 2016 has seen one season from the 2015 price, not the next
    job = np.array(["lost"] * n + ["kept"] * n + ["lost", "kept"])
    price, _ = fixes.move(d, job, [("lost",)])
    soon = 1 / (1 + 1 / 1.08)
    assert price[-2:].tolist() == pytest.approx([100 * (.7 * soon + 1 - soon), 100])      # halfway from 1 to 0.4 next season, and nobody else moves
    cheap = fixes.move(d.assign(ours=[19.0] * n + [193.0] * (n + 2)), job, [("lost",)])[0]
    assert cheap[-2] == pytest.approx(100)                                               # cases we had under $20 then don't count, however they turned out


def test_what_is_left_covers_players_nobody_rosters(vk):
    d = pd.read_csv(vk.ROOT / "fit/ktc/current/dynasty_title.csv")
    book = next(x for x in json.loads((vk.ROOT / "fit/ktc/current/roster_titles.json").read_text())["leagues"] if x["key"] == "sf")
    ours, theirs = vk.left("sf", book)
    held = {(p["n"], p["p"]): (37 * sum(p["t"]), p.get("k")) for p in book["players"] if p["p"] != "PICK" and p.get("t")}
    seen = d[d.keep_later == 1]
    seen = seen[[x in held and held[x][0] >= 20 for x in zip(seen.name, seen.pos)]]
    off = [ours[g] / held[n, p][0] for g, n, p in zip(seen.player_id, seen.name, seen.pos)]
    assert len(seen) > 100 and .92 < min(off) and max(off) < 1       # his published price, less the raise that pays for the team signs
    assert sum(ours[g] >= 20 for g, x in zip(d.player_id, zip(d.name, d.pos)) if g in ours and x not in held) > 5
    assert set(ours) == set(theirs) and min(theirs.values()) == 0


def test_a_position_total_can_be_held_at_an_older_split(vk):
    """Scaling a position's money moves his winnings and what he has left by the same share."""
    d = pd.DataFrame(dict(gid=["a"], pos=["RB"], cls=[vk.om.NOW]))
    size = pd.DataFrame(dict(RB=[.5, .25]), index=[vk.om.NOW, "left"])
    with pytest.MonkeyPatch.context() as m:
        m.setattr(vk.rookies, "dollars", lambda lg, pos, latest: ({("a", vk.om.NOW): 100.0}, None, None))
        m.setattr(vk, "left", lambda lg, book: ({"a": 40.0}, {"a": 50.0}))
        plain, held = vk.returned("sf", d, None), vk.returned("sf", d, None, size)
    assert [float(h[0] / p[0]) for h, p in zip(held, plain)] == pytest.approx([.5, .25, .25])
