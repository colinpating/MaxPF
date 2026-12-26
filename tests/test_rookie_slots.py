"""Every exact slot in next year's rookie draft has a price, discounted once."""
import json
from pathlib import Path

import pytest

from tools.copy_redux import slots

CURRENT = Path(__file__).resolve().parents[1] / "fit/ktc/current"


def test_slots_discount_each_later_season_once(tmp_path):
    (tmp_path / "pick_values.json").write_text(json.dumps(dict(sf=dict(spots_2027=[[1, 1.08, 0, 0, 0], [0, 0, 1.1664, 0, 0]]))))
    assert slots(tmp_path, "sf") == [74, 37]


@pytest.mark.parametrize("key", ["sf", "1qb"])
def test_settled_picks_agree_with_their_slot(key):
    prices = slots(CURRENT, key)
    assert len(prices) == 60 and prices == sorted(prices, reverse=True)
    league, = [x for x in json.loads((CURRENT / "roster_titles.json").read_text())["leagues"] if x["key"] == key]
    settled = [p for p in league["players"] if p["p"] == "PICK" and p["season"] == 2027 and p.get("lo") == p.get("hi")]
    assert settled
    for p in settled:
        assert abs(prices[12 * (p["rd"] - 1) + int(p["x"].split(".")[1]) - 1] - 37 * sum(p["t"])) < 5, p["n"]
