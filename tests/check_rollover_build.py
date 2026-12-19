"""Verify one frozen offline refresh and its Desk reports without publishing.

Usage: python tests/check_rollover_build.py RAW_DIR LATEST_JSON BUILD_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

K = Path(__file__).resolve().parents[1] / "fit/ktc"
sys.path.insert(0, str(K))
import nflweek
import one_method
from credibility import weekly_weight
from prospect_years import annual_prices


def check(raw, saved, output):
    cut = nflweek.current(raw)
    nflweek.check_stats(cut, raw)
    snapshot = json.loads(saved.read_text())
    nflweek.check_snapshot(snapshot, cut)
    page = json.loads((output / "roster_titles.json").read_text())
    assert page["week"] == cut.week
    if cut.complete or cut.season != 2026:
        assert page["season"] == cut.season
        assert page["complete"] == cut.complete
        assert page["trained_through"] == cut.through
    first, second = cut.years[:2]
    years = [f"t{y}" for y in cut.years]
    recent = pd.read_csv(output / "prospect_recent.csv")
    assert recent.player_id.is_unique
    assert set(recent.draft_class) == set(range(cut.season - 3, cut.season + 1))
    weights = 1.08 ** -np.arange(5)
    picks = json.loads((output / "pick_values.json").read_text())
    spec = json.loads((K.parent / "blend/frozen.json").read_text())["winner"]
    for league in page["leagues"]:
        key = league["key"]
        assert league["years"] == cut.years and league["maxpf_next"]["season"] == first
        assert league["disc"] == .08
        assert one_method.scoring(key, cut.season) == ["100" if key == "sf" else "50"] * 5
        assert annual_prices(recent, key, recent["title_" + key]) is not None
        suffix = "" if key == "sf" else "_1qb"
        d = pd.read_csv(output / f"dynasty_title{suffix}.csv")
        assert [c for c in d if c.startswith("t") and c[1:].isdigit()] == years
        a = d[d.prior_weight.notna()]
        assert set(a.player_id) == set(recent.player_id)
        assert a.method.eq("one").all()
        np.testing.assert_allclose(
            a.prior_weight, weekly_weight(a.pos, a.career_games, a.exp, cut.week, spec)
        )
        assert d.tail_points.gt(0).any() and d.career_factor.ne(1).any()
        assert np.isfinite(d.career_factor).all() and (d.career_factor >= 0).all()
        assert {k for k in picks[key] if k.startswith("spots_") and not k.endswith("_now")} == {
            f"spots_{first}", f"spots_{second}"
        }
        pool = league["players"]
        assert {r["season"] for r in pool if r["p"] == "PICK"} == {first, second}
        assert all(r["t"][0] == 0 for r in pool if r.get("season") == second)
        # Check discounting after the career scale and blend, including draft players.
        indexed = a.set_index("name")
        checked = 0
        for row in pool:
            if row.get("src") != "blend" or row["n"] not in indexed.index:
                continue
            x = indexed.loc[row["n"]]
            if x.ndim != 1:
                continue
            assert int(x.exp) + row["cls"] == cut.season
            np.testing.assert_allclose(x[years].to_numpy(float) * weights, row["t"], atol=.00501)
            checked += 1
        assert checked > 0
        for tab in ["insights", "needs", "trades"]:
            report = json.loads((output / "desk" / f"{tab}-{key}.json").read_text())
            assert report["run"] == snapshot["generated"]
            assert report["week"] == cut.week and report["years"] == cut.years
            assert report["market"] == page["ktc_asof"] and report["discount"] == .08
        print(key, cut, first, cut.years[-1], len(a), "blended,", checked, "discounts checked")


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
