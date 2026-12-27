"""Ownership is mutable. Asset identity and valuations are independent of ownership."""

from copy import deepcopy
import pytest
from tools import desk_values
from tools.desk_values import profile_basis

REPORT = dict(run="time", market="date", built="date", week=14, levels={}, years=[2027])
ROSTER = dict(
    season=2026,
    last_scored=14,
    trade_deadline=11,
    rosters=[
        dict(name="Example", owner=1, pid="12", pos="RB", yexp=1),
    ],
)
LEAGUE = dict(
    key="sf",
    players=[
        dict(n="Example", p="RB", o=1, g=0, r=0, f="none"),
        dict(n="First", p="PICK", season=2027, rd=1, frm=3, o=2),
    ],
)


def test_transfer_and_missing_price():
    before = profile_basis(LEAGUE, REPORT, ROSTER)
    league, roster = deepcopy(LEAGUE), deepcopy(ROSTER)
    league["players"][0]["o"] = roster["rosters"][0]["owner"] = 4
    league["players"][1]["o"] = 5
    after = profile_basis(league, REPORT, roster)
    assert list(before["rows"]) == list(after["rows"]) == ["n12", "sf-2027-1-3"]
    assert after["rows"]["n12"] == dict(n="Example", p="RB", o=4, g=0, r=0, f="none", entry=2025)
    assert after["rows"]["sf-2027-1-3"]["o"] == 5


def test_collision():
    roster = deepcopy(ROSTER)
    roster["rosters"] *= 2
    with pytest.raises(ValueError, match="Ambiguous"):
        profile_basis(LEAGUE, REPORT, roster)
    league = deepcopy(LEAGUE)
    league["players"].append(league["players"][1])
    with pytest.raises(ValueError, match="Duplicate"):
        profile_basis(league, REPORT, ROSTER)


def test_a_quarterback_marked_down_keeps_his_price_chart(monkeypatch):
    # The starters list is the last step, after the draft estimate. Each chart must end at the price beside it.
    built = dict(s=[60, 58, 55, 52, 50, 48], draft=50, out=23)
    monkeypatch.setattr(desk_values, "price_steps", lambda key, week: {"00-1": built})
    league, roster = deepcopy(LEAGUE), deepcopy(ROSTER)
    roster["rosters"][0]["gsis"] = "00-1"
    for total, shown in ((23, True), (50, False)):
        league["players"][0]["t"] = [total / 37]
        assert ("steps" in profile_basis(league, REPORT, roster)["rows"]["n12"]) == shown
    assert desk_values.last_step({k: v for k, v in built.items() if k != "out"}) == 50
    assert desk_values.last_step(dict(s=built["s"])) == 48
