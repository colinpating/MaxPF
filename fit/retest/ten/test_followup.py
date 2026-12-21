"""Run against checked-in aggregates. No access to private panels required."""

import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent


def load(file):
    spec = importlib.util.spec_from_file_location("checks_" + file, D / f"{file}.py")
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def test_influence_includes_peer_and_repeated_settlements():
    e = load("evaluate")
    d = pd.DataFrame(
        [
            (2019, "a", "c", 1),
            (2019, "a", "c", 3),
            (2019, "a", "b", 3),
            (2019, "b", "a", 3),
            (2019, "b", "a", 7),
            (2019, "d", "a", 4),
            (2019, "d", "b", 9),
            (2020, "d", "c", 5),
            (2020, "a", "b", 4),
        ],
        columns=["t", "player_id", "peer", "gain"],
    )
    _, scores = e.influence(d)
    for p, value in scores.items():
        z = d[(d.peer != p) & (d.player_id != p)]
        exact = z.groupby(["t", "player_id"]).gain.mean().groupby(level=0).mean().mean()
        np.testing.assert_allclose(value, exact)


def test_same_book():
    r = load("report")
    original = dict(
        A02=("previous", "med"),
        A03=("previous", "disp"),
        A08=("nfl", "qseat"),
        A13=("nfl", "relief"),
        A14=("nfl", "pedigree"),
        A24=("markets", "crowd"),
        A31=("late", "offseason"),
        A42=("nfl", "guard"),
        A60=("starts", "floor"),
        A83=("markets", "swap"),
    )
    assert set(r.arms) == set(original)
    for k, (file, key, _) in r.arms.items():
        df = pd.read_csv(D / (file + ".csv")).query("id==@key").sort_values("lg")
        base, code = original[k]
        ref = (
            pd.read_csv(D.parent / (base + ".csv"))
            .query("id==@code")
            .drop_duplicates("lg")
            .sort_values("lg")
        )
        cols = ["n", "pairs", "matched", "years", "rmse0", "bias0"]
        np.testing.assert_allclose(df[cols], ref[cols], atol=2e-6)
        assert (
            df.matched.le(df.n).all()
            and df.cover1.between(0, 1).all()
            and df.width1.gt(0).all()
        )
        assert df.plo.le(df.phi).all() and df.lo.le(df.hi).all()
        assert df.without.between(df.dropPlayerLow, df.dropPlayerHigh).all()
        np.testing.assert_allclose(df.mde, (df.hi - df.lo) / 1.4, atol=2e-6)
        years = pd.read_csv(D / (file + "-years.csv")).query("id==@key")
        assert years.year.max() <= 2025
        for row in df.itertuples():
            y = years[years.lg == row.lg]
            assert len(y) == row.years
            np.testing.assert_allclose(y.gain.mean(), row.gain, atol=2.0e-6)
            np.testing.assert_allclose(
                y.without, (y.gain.sum() - y.gain) / (len(y) - 1), atol=2.0e-6
            )
    assert (D / "TABLES.md").read_text() == r.render()


def test_zero_signal_is_not_a_power_claim():
    a = pd.read_csv(D / "market.csv")
    z = a[a.id == "A83"]
    assert z.flips.eq(0).all() and z.mde.isna().all()
    assert z.driver.eq("none").all()


def test_no_reward_for_sitting_or_mop_up_without_a_job():
    for lg in ["sf", "1qb"]:
        v = pd.read_csv(D / f"passer-{lg}.csv")
        assert len(v) == 32 and v.safe0.le(v.safe1).all() and v.safe1.le(v.safe3).all()
        assert v.loc[v.name.eq("Josh Rosen"), "support"].item() == 0
        assert (
            v.loc[v.name.eq("Patrick Mahomes"), "safe1"].item()
            > v.loc[v.name.eq("Patrick Mahomes"), "safe0"].item()
        )
    a = pd.read_csv(D / "direction.csv")
    z = a[a.id == "cameos"]
    assert (z.driver == "Lamar Jackson").all() and (z.without > 0).all()
    assert z.flips.lt(a[a.id == "guarded"].flips.to_numpy()).all()


def test_charges_started_busts():
    a = pd.read_csv(D / "lineup-slopes.csv")
    costs = a[a.arm == "A60"].groupby(["lg", "pos"])[["slope1", "slope2"]].sum()
    assert (costs.slope1 > costs.slope2).all()
    assert costs.slope2.gt(0).all()  # multiplied by a negative loss
