"""Offline inputs. Use private cache directories. 2026 is a feature row only."""

import os
from pathlib import Path
import numpy as np
import pandas as pd

EXTRA = Path(os.environ.get("EXTRA", "/tmp/rbe/extra"))
RAW = Path(os.environ.get("RAW", "/tmp/rbe/raw"))
PBP = Path(os.environ.get("PBP", "/tmp/rbe/pbp"))
ID = "player_id"
K = [ID, "t"]
FEATS = ["ypc", "success", "explosive", "ngs", "contact", "ypt"]
VOLS = ["carries", "runs", "runs", "tracked", "chart", "targets"]
ROLE = ["carry", "target", "games"]
PAR = ["sf", "1qb"]
BARS = [8.437903582395217, 9.113088536103884]


def weekly(t, raw=None, cut=None):
    a = pd.read_parquet(
        (raw or (EXTRA if t == 2026 else RAW)) / f"stats_player_week_{t}.parquet"
    )
    a = a[
        (a.season_type == "REG")
        & a.week.le(cut if cut is not None else 15 if t == 2026 else 16 if t <= 2020 else 17)
    ].copy()
    assert a.season.eq(t).all() and not a.duplicated([ID, "week"]).any()
    a["pts"] = (a.fantasy_points_ppr.fillna(0) - 0.5 * a.receptions.fillna(0)).clip(
        lower=0
    )

    a["rbcar"] = a.carries.where(a.position.eq("RB"), 0)
    a["rbyds"] = a.rushing_yards.where(a.position.eq("RB"), 0)
    a["qbc"] = a.carries.where(a.position.eq("QB"), 0)
    return a.sort_values("week")


def volume(a):
    # A missed team game is a lost opportunity. For a trade, prorate club totals
    # by appearances so a player does not get charged for two full rosters.
    cols = ["carries", "targets", "qbc", "rbcar", "rbyds", "passing_yards", "attempts"]
    team = a.groupby("team")[cols].sum()
    team["weeks"] = a.groupby("team").week.nunique()
    b = a[a.position.eq("RB")].copy()
    g = b.groupby(ID)
    v = g[
        ["carries", "targets", "receptions", "rushing_yards", "receiving_yards", "pts"]
    ].sum()
    v["team"] = g.team.last()
    v["games"] = g.size()
    for label, bar in zip(PAR, BARS):
        v[label] = (v.pts - bar * v.games).clip(lower=0)
    v["ppg"] = v.pts / v.games
    v["cpg"] = v.receptions / v.games
    v["last"] = b.week.max() - g.week.max()
    v["work"] = (v.carries + v.targets) / v.games
    v["short"] = (
        b.loc[b.week.gt(b.week.max() - 4)]
        .groupby(ID)[["carries", "targets"]]
        .sum()
        .sum(axis=1)
        .reindex(v.index, fill_value=0)
        / 4
    )
    vol = team.reindex(b.team).set_axis(b.index).groupby(b.player_id).mean()
    v["carry"] = v.carries / vol.carries
    v["target"] = v.targets / vol.targets
    v["qb"] = vol.qbc / vol.carries
    v["pass"] = vol.passing_yards / vol.attempts
    v["pace"] = (vol.attempts + vol.carries) / vol.weeks
    # Leave the subject out before pooling teammates, even on a trade.
    other = team.reindex(b.team).set_axis(b.index)[["rbyds", "rbcar"]]
    other -= b.groupby([ID, "team"])[["rbyds", "rbcar"]].transform("sum")
    o = other.groupby(b.player_id).mean()
    v["mates"] = (o.rbyds + 4.2 * 40) / (o.rbcar + 40)
    v["other"] = o.rbyds / o.rbcar.clip(lower=1)
    v["room"] = o.rbcar
    return v


def runs(t, w, feed=None):
    cols = [
        "rusher_player_id",
        "epa",
        "rush_attempt",
        "season_type",
        "yards_gained",
        "week",
        "two_point_attempt",
        "down",
        "ydstogo",
        "yardline_100",
    ]
    a = pd.read_parquet(
        (feed or (EXTRA if t == 2026 else PBP)) / f"play_by_play_{t}.parquet", columns=cols
    )
    a = a[
        (a.season_type == "REG")
        & (a.week <= w)
        & (a.rush_attempt == 1)
        & a.two_point_attempt.ne(1)
        & a.epa.notna()
    ].copy()
    a["good"] = a.epa.gt(0)
    a["big"] = a.yards_gained.ge(10)
    a["goal"] = a.yardline_100.le(5)
    a["shortyard"] = a.ydstogo.le(2)
    return a.groupby("rusher_player_id").agg(
        runs=("good", "size"),
        good=("good", "sum"),
        big=("big", "sum"),
        goal=("goal", "sum"),
        shortyard=("shortyard", "sum"),
    )


def efficiency(v, t, w, ngs, pfr, feed=None):
    v = v.join(runs(t, w, feed))
    if t >= 2018:
        r = ngs[
            (ngs.season == t) & ngs.week.between(1, w) & ngs.season_type.eq("REG")
        ].dropna(subset=["rush_yards_over_expected"])
        assert not r.duplicated(["player_gsis_id", "week"]).any()
        v = v.join(
            r.groupby("player_gsis_id").agg(
                tracked=("rush_attempts", "sum"),
                roe=("rush_yards_over_expected", "sum"),
            )
        )
        a = pd.read_parquet((feed or EXTRA) / f"advstats_week_rush_{t}.parquet")
        a = a[a.week.between(1, w) & a.game_type.eq("REG")].dropna(
            subset=["rushing_yards_after_contact"]
        )
        v = v.join(
            a.groupby(a.pfr_player_id.map(pfr)).agg(
                chart=("carries", "sum"), yac=("rushing_yards_after_contact", "sum")
            )
        )
    else:
        v[["tracked", "roe", "chart", "yac"]] = 0
    v = v.fillna(0)
    v["goal"] /= v.runs + 10
    v["shortyard"] /= v.runs + 10
    for k, n, c in zip(
        FEATS, ["rushing_yards", "good", "big", "roe", "yac", "receiving_yards"], VOLS
    ):
        v[k] = v[n] / v[c].replace(0, np.nan)
    return v


def build():
    players = (
        pd.read_parquet(RAW / "players.parquet")
        .dropna(subset=["gsis_id"])
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    pfr = players.reset_index().dropna(subset=["pfr_id"]).set_index("pfr_id").gsis_id
    assert pfr.index.is_unique
    ngs = pd.read_csv(EXTRA / "ngs_rushing.csv.gz")
    panel = []
    full = []
    for t in range(2008, 2027):
        a = weekly(t)
        if t < 2026:
            full.append(volume(a).assign(t=t))
        for w in ([14, 17] if t == 2025 else [15] if t == 2026 else [14]):
            c = a[a.week <= w]
            v = efficiency(volume(c), t, w, ngs, pfr)
            v["name"] = players.display_name.reindex(v.index)
            v["pick"] = players.draft_pick.reindex(v.index).fillna(300)
            v["exp"] = t - players.draft_year.fillna(players.rookie_season).reindex(
                v.index
            )
            v["age"] = (
                pd.Timestamp(t, 9, 1)
                - pd.to_datetime(players.birth_date.reindex(v.index))
            ).dt.days / 365.25
            panel.append(v.assign(t=t, week=w))
    z = pd.concat(panel).rename_axis(ID).reset_index()
    whole = pd.concat(full).rename_axis(ID).reset_index().set_index(K)
    for h in [-1, 1, 2, 3]:
        cols = ROLE + PAR + ["ppg", "work", "cpg"]
        prior = (
            whole[cols]
            .reindex(pd.MultiIndex.from_arrays([z.player_id, z.t + h]))
            .fillna(0)
        )
        prior.index = z.index
        prior.loc[z.t + h > 2025] = np.nan
        if h > 0:
            assert prior.loc[z.t == 2026].isna().all().all()
        z = z.join(prior.add_suffix(str(h)))
    z = z[(z.carries + z.targets > 0) & z.exp.between(0, 2)].copy()
    z["age"] = z.age.fillna(23 + z.exp)
    assert z.t.max() == 2026
    z.to_parquet(EXTRA / "panel.parquet", index=False)


if __name__ == "__main__":
    build()
