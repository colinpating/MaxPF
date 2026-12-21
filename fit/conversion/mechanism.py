"""Compare actual production with actual production, without using residual quotes."""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from prepare import LG, OUT, RAW, D, H, W, annual, draft, live_rate
from results import SEED, N


def pairs(d, young):
    """Greedy matching without replacement inside position × season."""
    ids = []
    for _, group in d[d.seasonal.gt(0)].groupby(["pos", "season"]):
        a = group[young.loc[group.index]]
        b = group[~young.loc[group.index]]
        dg = abs(a.g.to_numpy()[:, None] - b.g.to_numpy())
        dp = abs(a.seasonal.to_numpy()[:, None] - b.seasonal.to_numpy())
        band = np.maximum(3, 0.1 * a.seasonal.to_numpy()[:, None])
        i, j = np.where((dg <= 1) & (dp <= band))
        used = set()
        for k in np.argsort((dg + dp / band)[i, j], kind="stable"):
            u, v = a.index[i[k]], b.index[j[k]]
            if {u, v}.isdisjoint(used):
                ids.append((u, v))
                used.update((u, v))
    i, j = map(list, zip(*ids))
    a, b = d.loc[i].reset_index(drop=True), d.loc[j].reset_index(drop=True)
    assert a.season.equals(b.season) and a.pos.equals(b.pos)
    return a, b


def interval(diff, unit):
    groups = diff.groupby(unit).agg(["sum", "size"])
    w = np.random.default_rng(SEED).multinomial(
        len(groups), np.ones(len(groups)) / len(groups), N
    )
    return np.quantile(
        (w @ groups["sum"].values) / (w @ groups["size"].values), [0.025, 0.975]
    )


def measure(lg):
    meta = pd.read_parquet(
        RAW / "players.parquet", columns=["gsis_id", "rookie_season"]
    )
    d = pd.concat(
        [
            pd.read_pickle(Path(os.environ["B"]) / f"{lg}{y}.pkl")
            for y in range(2015, 2026)
        ],
        ignore_index=True,
    )

    def rate(d):
        return d.seasonal @ d.cash / (d.seasonal @ d.seasonal)

    k = rate(d)
    d["year"] = (
        1
        + d.season
        - d.pid.map(meta.drop_duplicates("gsis_id").set_index("gsis_id").rookie_season)
    )
    valid = d[d.year >= 1]
    for n in [5, 1]:
        young = valid.year <= n
        a, b = pairs(valid, young)
        diff = a.cash - b.cash - k * (a.seasonal - b.seasonal)
        lo, hi = interval(diff, a.season)
        plo, phi = interval(diff, a.pid)
        yield dict(
            lg=lg,
            through=n,
            n_young=young.sum(),
            n_older=(~young).sum(),
            all_rate=k,
            young_rate=rate(valid[young]),
            older_rate=rate(valid[~young]),
            pairs=len(a),
            **{
                c: (a[c] - b[c]).mean()
                for c in [
                    "g",
                    "seasonal",
                    "sd",
                    "starts",
                    "marginal",
                    "marginalreg",
                    "marginalpost",
                    "weekly",
                    "cash",
                ]
            },
            adjusted=diff.mean(),
            lo=lo,
            hi=hi,
            plo=plo,
            phi=phi,
        )


def bridge(lg):
    # Reconstruct the original total-balancing equation on the seven held classes.
    a = pd.read_pickle(OUT / f"{lg}-archive-rook.pkl")
    r = a.drop(columns="par").melt(
        id_vars=["start", "player_id", "pos"],
        value_vars=H,
        var_name="j",
        value_name="par",
    )
    r["h"] = r.j.str[1:].astype(int) + 1
    w = W[r.h - 1]
    r["season"] = r.start + r.h - 1
    d = pd.concat(
        [
            pd.read_pickle(Path(os.environ["B"]) / f"{lg}{y}.pkl")
            for y in range(2015, 2026)
        ],
        ignore_index=True,
    )
    r = r.merge(
        d[["pid", "season", "seasonal", "cash"]],
        left_on=["player_id", "season"],
        right_on=["pid", "season"],
        how="left",
        validate="1:1",
    )
    r["v"] = r.cash.fillna(0) / 37
    r["actual"] = r.seasonal.fillna(0)
    assert np.isclose(w @ r.v * 37, a.five.sum())
    slope, b = json.loads(
        (Path(os.environ["PROS"]) / "boards/trade_par.json").read_text()
    )[lg]["live"]
    k = live_rate(r, b)
    fitted = annual(r.par.values, k, r.pos.map(b).values)
    np.testing.assert_allclose(w @ fitted, w @ r.v)
    # A drafted WR can become an NFL TE. Separate that small target difference
    # from any effect attributed to converting PAR to money.
    original = np.empty((len(a), len(H)))
    seasons = draft.seasons()
    assert np.array_equal(a.index, np.arange(len(a)))
    for _, group in a.groupby("pos"):
        original[group.index] = draft.targets(group, seasons, lg)
    actual = r.actual.values.reshape(len(H), -1).T
    total = 37 * (w @ r.v)
    np.testing.assert_allclose(k, slope, atol=1e-7)
    return {
        "lg": lg,
        "n": len(a),
        "realized_slope": 37 * (w * r.actual) @ r.v / (w @ r.actual.pow(2)),
        "cash_per_realized": total / (w @ r.actual),
        "cash_per_projected": total / (w @ r.par),
        "balanced": 37 * k,
        "published": 37 * slope,
        "forecast_over_realized": (w @ r.par) / (w @ r.actual),
        "forecast_over_draft_position": (w @ r.par) / (original @ W).sum(),
        "different_targets": (abs(actual - original) > 1e-4).sum(),
    }


if __name__ == "__main__":
    pd.DataFrame([row for lg in LG for row in measure(lg)]).to_csv(
        D / "matched.csv", index=False, float_format="%.6f"
    )
    pd.DataFrame([bridge(lg) for lg in LG]).to_csv(
        D / "bridge.csv", index=False, float_format="%.6f"
    )
