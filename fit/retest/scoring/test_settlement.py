"""No research cache or credentials required."""

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def test_original_and_refined_tables():
    d = pd.read_csv(HERE / "scores.csv")
    assert d.code.nunique() == 72
    assert not d.duplicated(["code", "lg", "mark"]).any()
    assert len(d) == 72 * 2 * 6
    assert {"live", "market", "half", "mature", "earned", "carry"} == set(d.mark)
    assert d.groupby(["code", "lg"]).flips.nunique().max() <= 2
    assert d[d.mark != "mature"].groupby(["code", "lg"]).flips.nunique().max() == 1
    assert (d["unique"] <= d.flips).all()
    a = d[d.flips > 0]
    np.testing.assert_allclose(a.weighted * a.rate, a.book, atol=0.00002)
    assert a.win.between(0, 1).all()
    assert d[d.blocks < 2].mde.isna().all()
    assert d[d.flips == 0]["mean"].isna().all()
    assert d.cash_fraction.dropna().between(0, 1.000001).all()
    by = d[d.mark == "live"].set_index(["code", "lg"])
    assert by.loc["A71"].flips.sum() == 0
    assert by.loc[("A83", "sf"), "flips"] == 26
    assert by.loc[("A83", "1qb"), "flips"] == 38
    assert by.loc[("R83", "1qb"), "blocks"] == 1
    assert abs(by.loc[("R08", "sf"), "book"] - 18.44719) < 0.0001
    assert (
        d[d.mark == "mature"].years.str.split(",").apply(lambda a: int(a[-1])) <= 2022
    ).all()
    guard = pd.read_csv(HERE / "guard.csv")
    assert guard[guard.mark.isin(["market", "mature"])].lo.gt(0).all()
    assert not {"player_id", "pid", "peer", "name"} & set(d.columns)


def test_reprice_at_close_and_zero_change_year(tmp_path, monkeypatch):
    monkeypatch.setenv("O", str(tmp_path))
    monkeypatch.setenv("PROS", str(tmp_path))
    monkeypatch.syspath_prepend(str(HERE))
    import rescore as r

    z = pd.DataFrame(
        dict(
            player_id=["p", "a"],
            peer=["q", "b"],
            truth=[30, 31],
            earned=[10, 11],
            y=[17, 12],
            e=[7, 2],
            call=[1, -0.5],
            df=[0.5, 0.5],
            t=[2021, 2022],
            old=[5, 9],
            new=[7, 8],
            b0=[6, 8],
            b1=[6, 8],
            w=[1, 0.5],
        )
    )
    market = pd.DataFrame({"market": [20, 60]}, index=["p", "q"])
    delta = pd.DataFrame({"A08": [10, 6]}, index=["p", "q"])
    scores = r.settle(z, "A08", market, delta)
    np.testing.assert_allclose(scores["live"], [13, -9.5])
    np.testing.assert_allclose(scores["half"], [14, -9.5])
    np.testing.assert_allclose(scores["market"], [-17, -4.5])
    a = next(r.aggregate(z, [2021, 2022, 2023], "A08", scores))
    assert np.isclose(a["book"], (13 - 9.5 * 0.5) / 3)
    assert a["mean"] == 1.75 and a["blocks"] == 2 and a["win"] == 0.5
    assert a["p"] == 1 and a["drop_low"] == -9.5
    assert np.isclose(a["rate"] * a["weighted"], a["book"])
