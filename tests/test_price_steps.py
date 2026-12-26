"""The price breakdown must end at the published price and compare each player with ones who score like him."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
CURRENT = ROOT / "fit/ktc/current"
sys.path[:0] = [str(ROOT / "fit/ktc"), str(ROOT)]


def players(n, **k):
    d = dict(player_id=[f"p{i}" for i in range(n)], pos="RB", ppg=10.0, age=25.0, exp=3.0, pick=50.0, rec=2.0, g=14.0, prev=16.0,
             n=30.0, avail=1.0, now=10.0, last=10.0)
    return pd.DataFrame({**d, **k})


def test_typical_is_the_middle_of_those_who_score_alike():
    ps = pytest.importorskip("price_steps")
    pool = pd.concat([players(61, age=np.linspace(22, 28, 61), pick=np.arange(61.0)), players(200, ppg=25.0, age=40.0),
                      players(200, pos="WR", age=40.0)], ignore_index=True)
    me = players(1, age=31.0, now=18.0, last=4.0, rec=5.0)
    usual = ps.typical(pool, me)
    assert usual.age[0] == pytest.approx(25, abs=0.1) and usual.pick[0] == pytest.approx(30, abs=1)
    assert (usual.now[0], usual.last[0], usual.ppg[0]) == (10, 10, 10)
    steps = ps.swapped(me, usual)
    assert len(steps) == 1 + len(ps.SWAPS)
    pd.testing.assert_frame_equal(steps[-1][me.columns], me, check_dtype=False)     # ends as himself
    for a, b, group in zip(steps, steps[1:], ps.SWAPS):
        assert {c for c in me.columns if a[c][0] != b[c][0]} <= set(group)


@pytest.mark.parametrize("key", ["sf", "1qb"])
def test_steps_end_at_the_published_price(key):
    path = CURRENT / "price_steps.json"
    if not path.exists():
        pytest.skip("no price steps in this build")
    doc = json.loads(path.read_text())
    assert doc["week"] == json.loads((CURRENT / "roster_titles.json").read_text())["week"]
    with (CURRENT / ("dynasty_title" + ("_1qb" if key == "1qb" else "") + ".csv")).open() as source:
        rows = {r["player_id"]: r for r in csv.DictReader(source)}
    assert len(doc[key]) > 400
    for pid, step in doc[key].items():
        price = 37 * sum(float(rows[pid][f"t{y}"]) / 1.08 ** i for i, y in enumerate(range(2027, 2032)))
        last = step.get("draft", step.get("role", step.get("job", step["s"][-1])))
        assert abs(last - price) <= 1.01, (rows[pid]["name"], last, price)
        assert ("draft" in step) == bool(rows[pid]["prior_weight"]), rows[pid]["name"]
        assert len(step["s"]) == 6 and len(step["i"]) == 8 and len(step["u"]) == 3 and min(step["s"]) >= 0
