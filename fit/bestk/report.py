"""Paired statistics for the frozen recipes. No outcome-based filters."""

import itertools
import json
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
from features import K, om
from study import KEY, collapse

ERAS = {"2016–20": (2016, 2020), "2021–24": (2021, 2024)}
BASE = KEY[:2]


def missed(weekly):
    # An inactive tag alone can reflect roster decisions. Require injury evidence.
    marks = []
    for t in range(2016, 2025):
        a = pd.read_parquet(f"{om.RAW}/injuries_{t}.parquet")
        a = a[
            (a.game_type == "REG")
            & a.week.between(1, 14)
            & (a.report_status == "Out")
            & a.report_primary_injury.notna()
        ]
        marks.append(
            a[["season", "week", "gsis_id"]].rename(columns={"gsis_id": "player_id"})
        )
    key = ["player_id", "season", "week"]
    flags = (
        pd.concat(marks)
        .drop_duplicates()
        .merge(weekly[key], on=key, how="left", indicator=True, validate="1:1")
    )
    return flags[flags._merge == "left_only"].groupby(["player_id", "season"]).size()


def groups(x, lg, whole, out):
    r = om.RULE[lg][0]
    p = whole.reset_index()
    p = p[p.g >= 8].copy()
    p["par"] = (p[r] / p.g - p.pos.map(om.LV[r])).clip(lower=0)
    p["top"] = (p.par > 0) & (
        p.groupby(["season", "pos"]).par.rank(ascending=False, method="min") <= 12
    )
    p = p.set_index(["player_id", "season", "pos"])
    old = [
        p.reindex(pd.MultiIndex.from_arrays([x.player_id, x.t - j, x.pos]))
        for j in (1, 2)
    ]
    star = old[0].top.eq(True).values | old[1].top.eq(True).values
    peak = np.maximum(*[a.par.fillna(0).values for a in old])
    current = (x["now" + r] - x.pos.map(om.LV[r])).clip(lower=0)
    short = x.g < 9
    down = star & (short | (current < 0.7 * peak))
    injury = (
        out.reindex(pd.MultiIndex.from_arrays([x.player_id, x.t])).fillna(0).values >= 2
    )
    rb, wr = x.pos == "RB", x.pos == "WR"
    oldrb, oldwr = rb & (x.age >= 29), wr & (x.age >= 31)
    return {
        "All": x.t > 0,
        **{p: x.pos == p for p in om.POS},
        "Established": x.exp >= 2,
        "Down": down,
        "Down RB": down & rb,
        "Down WR": down & wr,
        "Star RB 0–4": star & rb & (x.g <= 4),
        "Star 1–4": star & x.g.between(1, 4),
        "Star RB 1–4": star & rb & x.g.between(1, 4),
        "Short": short,
        "Injury": short & injury,
        "Injured star": star & short & injury,
        "RB 29+": oldrb,
        "WR 31+": oldwr,
        "Older": oldrb | oldwr,
        "Good WR 28+": wr & (x.age >= 28) & (peak >= 3),
    }


@cache
def draws(n):
    # Every ordered draw of whole years with replacement, including repeats.
    return np.array(list(itertools.product(range(n), repeat=n)), dtype=np.int8)


def paired(d, col, years):
    e = d[["live", col]].to_numpy() - d.v.to_numpy()[:, None]
    w = d.get("weight", pd.Series(np.ones(len(d)))).to_numpy()
    if not len(d):
        return {"n": 0}
    s = pd.DataFrame(np.column_stack([w[:, None] * e**2, w])).groupby(d.t.values).sum()
    s = s.reindex(years, fill_value=0).values
    if len(years) > 5:
        assert len(years) == 9
        sums = (
            s[:5][draws(5)].sum(1)[:, None, :] + s[5:][draws(4)].sum(1)[None, :, :]
        ).reshape(-1, 3)
    else:
        sums = s[draws(len(years))].sum(1)
    sums = sums[sums[:, 2] > 0]
    delta = np.diff(np.sqrt(sums[:, :2] / sums[:, 2:]), axis=1)
    lo, hi = np.quantile(delta, [0.025, 0.975], method="inverted_cdf")
    old, new = np.sqrt(np.average(e**2, axis=0, weights=w))
    b0, b1 = np.average(e, axis=0, weights=w)
    return {
        "n": len(d),
        "ids": d.player_id.nunique(),
        "old": old,
        "new": new,
        "delta": new - old,
        "lo": lo,
        "hi": hi,
        "b0": b0,
        "b1": b1,
    }


def data(folder, lg, selected, panel):
    z = panel[(panel.h == 1) & panel.t.between(2016, 2024)].set_index(BASE)
    for name in ["live", *selected]:
        h = pd.read_parquet(folder / f"{lg}_{name}.parquet")
        h = h[h.t.between(2016, 2024)]
        assert not h.duplicated(KEY).any() and h.value.notna().all()
        n = h.groupby(BASE).size()
        assert np.array_equal(
            n.values, np.minimum(5, 2025 - n.index.get_level_values("t"))
        )
        prices = collapse(h).set_index(BASE)
        assert (
            prices.index.is_unique
            and prices.index.difference(z.index).empty
            and len(z) == len(prices)
        )
        prices = prices.reindex(z.index)
        assert (prices.pos == z.pos).all()
        if name == "live":
            z["v"] = prices.v
        assert (z.v == prices.v).all()
        z[name] = prices.value
    return z.reset_index()


def report(folder):
    selected = json.loads((folder / "selected.json").read_text())
    winner = selected[0]
    weekly = om.weekly()
    out = missed(weekly)
    b, s = om.panel(14, pd.read_csv(K / "current/dynasty_title.csv"))
    result = []
    for lg in om.RULE:
        z = data(folder, lg, selected, b)
        masks = groups(z, lg, s, out)
        for key, m in masks.items():
            z[key] = m
        z.to_parquet(folder / f"detail_{lg}.parquet")
        for era, (start, end) in {**ERAS, "Both": (2016, 2024)}.items():
            years = list(range(start, end + 1))
            for name in selected:
                if (
                    era == "Both"
                    and name != winner
                    and not name.startswith(("drop4_", "total3_add", "rate4_add"))
                ):
                    continue
                subset = (
                    masks
                    if name == winner
                    else {
                        k: masks[k]
                        for k in [
                            "All",
                            "Down RB",
                            "Injury",
                            "Older",
                            "WR",
                            "QB",
                            "Good WR 28+",
                            "Star RB 1–4",
                        ]
                    }
                )
                for group, m in subset.items():
                    d = z[m & z.t.between(start, end)]
                    stat = paired(d, name, years)
                    result.append(dict(lg=lg, era=era, name=name, group=group, **stat))
        for t, d in z.groupby("t"):
            result.append(
                dict(
                    lg=lg,
                    era=str(t),
                    name=winner,
                    group="All",
                    **paired(d, winner, [t]),
                )
            )
    d = pd.DataFrame(result)
    d.to_csv(folder / "results.csv", index=False)
    print(
        d[(d.name == winner) & (d.era.isin([*ERAS, "Both"]))]
        .drop(columns="name")
        .round(4)
        .to_string(index=False)
    )
    a = d[(d.name == winner) & (d.group == "All") & d.era.isin(ERAS)]
    assert a.n.tolist() == [2920, 2387] * 2
    np.testing.assert_allclose(a.old, [4.60906, 3.11421, 4.23907, 2.99788], atol=1.0e-5)

    print(
        "Meets the overall RMSE condition in all four comparisons:",
        bool((a.lo <= 0).all()),
    )


if __name__ == "__main__":
    report(Path(sys.argv[1]))
