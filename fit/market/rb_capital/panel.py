"""Inputs for the capital study. Keep all individual data outside the repository."""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import false_discovery_control

HOME = Path(__file__).resolve().parent
K = HOME.parents[1] / "ktc"
sys.path.insert(0, str(K))
import one_method as om
from credibility import weekly_weight

LG = ("sf", "1qb")
POS = ("RB", "WR", "TE")
TIERS = ("R1", "R2-3", "Late")
LAST = 2025
RAW = Path(os.environ.get("RAW", "/tmp/nfl/raw"))
SEED = 191226
B = 10000


def save(a, name):
    pd.DataFrame(a).to_csv(HOME / (name + ".csv"), index=False, float_format="%.7g")


def bh(p):
    return false_discovery_control(np.where(np.isfinite(p), p, 1.0))


def production():
    meta = pd.read_parquet(
        RAW / "players.parquet",
        columns=[
            "gsis_id",
            "draft_round",
            "draft_year",
            "draft_pick",
            "rookie_season",
            "birth_date",
        ],
    ).rename(columns={"gsis_id": "id"})
    meta = meta[meta.id.notna()]
    meta = meta[~meta.id.duplicated(False)].copy()
    meta["undrafted"] = (
        meta[["draft_round", "draft_pick", "draft_year"]].isna().all(axis=1)
    )
    meta = meta[
        meta.undrafted | (meta.draft_round.isin(range(1, 8)) & meta.draft_year.notna())
    ].copy()
    meta["entry"] = meta.draft_year.fillna(meta.rookie_season)
    meta = meta[meta.entry.between(2008, 2024)].copy()
    meta["entry"] = meta.entry.astype(int)
    meta["tier"] = np.select(
        [meta.draft_round.eq(1), meta.draft_round.isin([2, 3])],
        TIERS[:2],
        default=TIERS[2],
    )
    meta["high"] = meta.tier != "Late"
    cols = [
        "player_id",
        "season",
        "week",
        "season_type",
        "position",
        "fantasy_points_ppr",
        "receptions",
        "targets",
        "carries",
    ]
    x = pd.concat(
        [
            pd.read_parquet(RAW / f"stats_player_week_{y}.parquet", columns=cols)
            for y in range(2008, LAST + 1)
        ],
        ignore_index=True,
    )
    x = (
        x[
            x.position.isin(POS)
            & x.season_type.eq("REG")
            & x.week.between(1, np.where(x.season <= 2020, 16, 17))
        ]
        .rename(columns={"player_id": "id"})
        .copy()
    )
    assert not x.duplicated(["id", "season", "week"]).any()
    for lg in LG:
        x[lg] = (
            x.fantasy_points_ppr.fillna(0)
            - 0.5 * x.receptions.fillna(0) * (~x.position.eq("TE") if lg == "sf" else 1)
        ).clip(lower=0)
    x["opp"] = x.carries.fillna(0) + x.targets.fillna(0)
    x["touch"] = x.carries.fillna(0) + x.receptions.fillna(0)
    keys = ["id", "season"]
    count = (
        x.groupby(keys + ["position"])
        .size()
        .rename("n")
        .reset_index()
        .sort_values(["n", "position"], ascending=[False, True])
    )
    modal = count.drop_duplicates(keys).set_index(keys).position
    lines = (
        x.groupby(keys)
        .agg(
            sf=("sf", "sum"),
            qb=("1qb", "sum"),
            games=("week", "size"),
            opp=("opp", "mean"),
            touch=("touch", "mean"),
        )
        .rename(columns={"qb": "1qb"})
        .assign(pos=modal)
    )
    data = lines.reset_index().merge(meta, validate="m:1", on="id")
    data["age"] = (
        pd.to_datetime(data.season.astype(str) + "-09-01")
        - pd.to_datetime(data.birth_date)
    ).dt.days / 365.25
    data = data[data.age.notna()].copy()
    data["year"] = data.season - data.entry + 1
    data["start"] = data.season + 1
    return data, lines


def inputs(lg, data):
    a = data.copy()
    a["par"] = a[lg] / a.games - a.pos.map(om.LV[om.RULE[lg][0]])
    a["pospar"] = a.par.clip(lower=0)
    a["total"] = a.games * a.par
    a["strong"] = (a.par > 0) & (a.games >= 8)
    prior = ["par", "games", "opp"]
    rook = a[a.year == 1].set_index("id")[prior].add_prefix("y1_")
    a = a.join(rook, on="id")
    a[rook.columns] = a[rook.columns].fillna(0)
    return a


def payouts(lg):
    def cash(path):
        a = pd.read_csv(path)
        np.testing.assert_allclose(
            a.cash,
            3700 * a["first"] + 1250 * a.second + 500 * a.third + 40 * a.high,
            atol=1e-7,
        )
        return a.set_index(["pid", "season"]).cash

    old = pd.concat(
        [cash(Path(os.environ["OLD"]) / f"{lg}{y}.csv") for y in range(2009, 2015)]
    )
    current = (
        pd.read_csv(K / f"replay_payout_{lg}.csv").set_index(["pid", "season"]).cash
    )
    redraw = cash(
        Path(os.environ["REDRAW"])
        / ("correct" if lg == "sf" else "clean")
        / f"{lg}_54000.csv"
    )
    assert current.index.sort_values().equals(redraw.index.sort_values())
    p = pd.concat(
        {"cash": pd.concat([old, current]), "redraw": pd.concat([old, redraw])}, axis=1
    )
    assert (
        p.index.is_unique
        and p.notna().all().all()
        and set(p.index.get_level_values(1)) == set(range(2009, LAST + 1))
    )
    return p


def outcomes(a, p):
    d = a.copy()
    key = lambda j: pd.MultiIndex.from_arrays([d.id, d.season + j])
    next_state = a.set_index(["id", "season"]).strong
    d["repeat"] = np.where(
        d.start <= LAST,
        100 * next_state.reindex(key(1), fill_value=False).astype(float).values,
        np.nan,
    )
    for h in (1, 2, 4):
        v = sum(
            p.reindex(key(i + 1), fill_value=0.0).values / (1.08**i) for i in range(h)
        )
        v[d.season + h > LAST] = np.nan
        d[[f"cash{h}", f"redraw{h}"]] = v
    return d


def audit():
    data, lines = production()
    spec = json.loads((K.parent / "blend/frozen.json").read_text())["winner"]
    for yr in (1, 2):
        games = np.array([8, 12, 16]) * yr
        print(yr, games, weekly_weight(["RB"] * 3, games, yr - 1, 17, spec))
    rows = []
    for lg in LG:
        a = inputs(lg, data)
        p = payouts(lg)
        observed = lines.join(p.rename_axis(index=["id", "season"]), how="left")
        for y in range(2009, LAST + 1):
            q = observed.xs(y, level="season")
            missing = q.cash.isna()
            lv = q.pos.map(om.LV[om.RULE[lg][0]])
            rows.append(
                {
                    "lg": lg,
                    "season": y,
                    "stat_lines": len(q),
                    "unpriced": missing.sum(),
                    "unpriced8": (missing & q.games.ge(8)).sum(),
                    "unpriced_strong": (
                        missing & q.games.ge(8) & (q[lg] / q.games > lv)
                    ).sum(),
                }
            )
        print(lg, "anchor eligibility by entry and capital")
        print(
            a[(a.year == 1) & a.strong & (a.pos == "RB")]
            .groupby(["entry", "tier"])
            .size()
            .unstack()
            .fillna(0)
            .astype(int)
        )
    save(rows, "coverage")


if __name__ == "__main__":
    audit()
