"""Dated, local feature store. No outside models fitted on future seasons."""

import os
from pathlib import Path

import urllib.request

import numpy as np
import pandas as pd

OUT = Path(os.environ.get("OUT", "/tmp/maxpf-opportunity"))
RAW = Path(os.environ.get("RAW", "/tmp/nfl/raw"))
POS = ["RB", "WR", "TE"]
KEY = ["player_id", "season"]
PLAY = "game_id posteam week season_type play_type yardline_100 down ydstogo two_point_attempt qb_kneel receiver_player_id rusher_player_id air_yards rush_touchdown pass_touchdown complete_pass yards_gained".split()
STATS = "game_id team player_id season week season_type position targets receptions receiving_yards receiving_air_yards receiving_yards_after_catch receiving_tds carries rushing_yards rushing_tds attempts sacks_suffered fantasy_points_ppr".split()


def get(file):
    p = OUT / file.split("/")[-1]
    if not p.exists():
        root = "https://github.com/nflverse/nflverse-data/releases/download/"
        with urllib.request.urlopen(root + file, timeout=120) as r:
            data = r.read()
        assert data[:4] == b"PAR1"
        p.write_bytes(data)
    return p


def plays(year):
    d = pd.read_parquet(get(f"pbp/play_by_play_{year}.parquet"), columns=PLAY)
    d = d[(d.season_type == "REG") & (d.two_point_attempt != 1) & (d.qb_kneel != 1)]
    p = d.play_type.eq("pass")
    use = (p & d.receiver_player_id.notna()) | (d.play_type.eq("run") & d.rusher_player_id.notna())
    d = d[use].copy()
    p = p[use]
    dist = d.yardline_100
    air = d.air_yards.fillna(0)
    d["player_id"] = d.receiver_player_id.where(p, d.rusher_player_id)
    d["kind"] = np.where(p, "rec", "rush")
    d["field"] = np.digitize(dist, [2, 4, 6, 11, 16, 21, 31, 51])
    d["depth"] = np.where(
        p,
        np.digitize(air, [0, 4, 8, 12, 16, 21, 31, 41]) + 10 * (air >= dist),
        (d.ydstogo <= 2).astype(int) + 2 * (d.down >= 3),
    )
    d["td"] = d.pass_touchdown.where(p, d.rush_touchdown).fillna(0)
    d["yards"] = d.yards_gained.fillna(0)
    d["catch"] = d.complete_pass.fillna(0)
    d["n"] = 1
    return d[
        [
            "game_id",
            "posteam",
            "player_id",
            "kind",
            "field",
            "depth",
            "n",
            "td",
            "yards",
            "catch",
            "yardline_100",
        ]
    ]


def attach(d, hist):
    """Shrink sparse depth cells to historical field-zone means."""
    cols = ["n", "td", "yards", "catch"]
    parent = hist.groupby(level=[0, 1]).sum()
    d = d.join(hist[cols], on=["kind", "field", "depth"], rsuffix="_old")
    d = d.join(parent[cols], on=["kind", "field"], rsuffix="_zone")
    for c in cols[1:]:
        d["x" + c] = (d[c + "_old"].fillna(0) + 20 * d[c + "_zone"] / d.n_zone) / (20 + d.n_old.fillna(0))
    assert d[["xtd", "xyards", "xcatch"]].notna().all().all()
    for name, limit in [("gl", 5), ("rz", 20)]:
        for typ in ("rush", "rec"):
            d[name + typ] = ((d.yardline_100 <= limit) & (d.kind == typ)).astype(int)
    d["xrec"] = d.xtd * (d.kind == "rec")
    d["xrun"] = d.xtd - d.xrec
    d["xry"] = d.xyards * (d.kind == "rec")
    d["xcy"] = d.xyards - d.xry
    return d


def weekly(year, p, ids, ng):
    z = pd.read_parquet(RAW / f"stats_player_week_{year}.parquet", columns=STATS)
    z = z[(z.season_type == "REG") & (z.week <= (16 if year <= 2020 else 17))].copy()
    tm = ["game_id", "team"]
    keys = ["game_id", "player_id"]
    side = (
        z.groupby(tm)[["attempts", "sacks_suffered", "carries", "targets", "receiving_air_yards"]]
        .sum()
        .rename(columns={"carries": "rush", "targets": "passes", "receiving_air_yards": "air"})
    )
    side["drop"] = side.attempts + side.sacks_suffered
    z = z[z.position.isin(POS)].drop(columns=["attempts", "sacks_suffered"]).join(side, on=tm)
    assert not z.duplicated(keys).any()
    inside = ["glrush", "glrec", "rzrush", "rzrec"]
    zones = p.groupby(["game_id", "posteam"])[inside].sum().add_prefix("tm")
    one = p.groupby(keys)[inside + ["xrun", "xrec", "xry", "xcy", "xcatch", "n"]].sum()
    z = z.join(zones, on=tm).join(one, on=keys)
    assert z.tmglrush.notna().mean() > 0.995
    z[one.columns] = z[one.columns].fillna(0)
    z["observed"] = 0
    z["snaps"] = 0.0
    z["routes"] = 0.0
    z["snaptargets"] = 0.0
    z["snapyards"] = 0.0
    z["snapdrop"] = 0.0
    if year >= 2013:
        x = pd.read_parquet(
            RAW / f"snap_counts_{year}.parquet", columns=["game_id", "pfr_player_id", "offense_pct"]
        )
        z["pfr_player_id"] = z.player_id.map(ids)
        share = z.join(
            x.dropna().groupby(["game_id", "pfr_player_id"]).offense_pct.max(),
            on=["game_id", "pfr_player_id"],
        ).offense_pct
        assert share.notna().mean() > 0.9 and share.max() <= 1
        z["observed"] = share.notna().astype(float)
        z["snaps"] = share.fillna(0)
        z["routes"] = np.maximum(z.targets, z["drop"] * share).fillna(0.0)
        z["snaptargets"] = z.targets * z.observed
        z["snapyards"] = z.receiving_yards * z.observed
        z["snapdrop"] = z["drop"] * z.observed
    z = z.join(ng, on=KEY + ["week"])
    z["g"] = 1
    z["fp"] = (z.fantasy_points_ppr - 0.5 * z.receptions).clip(lower=0)
    z["xfp"] = (z.xry + z.xcy) * 0.1 + z.xcatch * 0.5 + 6 * (z.xrec + z.xrun)
    z["tdgap"] = z.receiving_tds + z.rushing_tds - z.xrec - z.xrun
    z["fpgap"] = z.fp - z.xfp
    z["opp"] = z.targets + z.carries
    assert abs(z.n.sum() / z.opp.sum() - 1) < 0.002
    print(
        year,
        len(z),
        round(z.observed.mean(), 3),
        round(z.n.sum() / z.opp.sum(), 4),
        z.ryoe.count(),
        flush=True,
    )
    return z


def aggregate(d):
    a = d.groupby(KEY).sum(numeric_only=True).drop(columns="week")
    for key, num, den in [
        ("target_share", "targets", "passes"),
        ("air_share", "receiving_air_yards", "air"),
        ("route_share", "routes", "snapdrop"),
        ("tpr", "snaptargets", "routes"),
        ("ypr", "snapyards", "routes"),
        ("ypt", "receiving_yards", "targets"),
        ("catch_rate", "receptions", "targets"),
        ("yac_per_catch", "receiving_yards_after_catch", "receptions"),
        ("carry_share", "carries", "rush"),
        ("ryoe_per_att", "ryoe", "ngatt"),
        *((k + "_share", k, "tm" + k) for k in ("glrec", "glrush", "rzrec", "rzrush")),
    ]:
        a[key] = a[num] / a[den].where(a[den] > 0)
    a.loc[a.ngatt == 0, "ryoe"] = np.nan
    return a


def build():
    OUT.mkdir(exist_ok=True, parents=True)
    info = pd.read_parquet(RAW / "players.parquet", columns=["gsis_id", "pfr_id"])
    ids = info.drop_duplicates("gsis_id").set_index("gsis_id").pfr_id
    ng = pd.read_parquet(get("nextgen_stats/ngs_rushing.parquet")).rename(
        columns={"player_gsis_id": "player_id", "rush_yards_over_expected": "ryoe", "rush_attempts": "ngatt"}
    )
    ng = ng[(ng.week > 0) & (ng.season_type == "REG") & ng.ryoe.notna()].set_index(KEY + ["week"])[
        ["ryoe", "ngatt"]
    ]
    assert ng.index.is_unique
    hist = None
    frames = []
    for y in range(2009, 2026):
        p = plays(y)
        if y >= 2010:
            frames.append(weekly(y, attach(p, hist), ids, ng))
        current = p.groupby(["kind", "field", "depth"])[["n", "td", "yards", "catch"]].sum()
        hist = current if hist is None else hist.add(current, fill_value=0)
    d = pd.concat(frames, ignore_index=True)
    for name, rows in [("full", d), ("cut", d[d.week <= 14]), ("recent", d[d.week.between(9, 14)])]:
        aggregate(rows).to_parquet(OUT / f"{name}.parquet")


if __name__ == "__main__":
    build()
