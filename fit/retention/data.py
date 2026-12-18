"""Preserve the December cohort. Separate observed context from subsequent role labels."""

import json
import numpy as np
from verify import panel
import pandas as pd
from live import om, FIT, ID
from moves import R, NORMAL
from build import OUT, RAW

KEY = ["player_id", "t"]


def finish(b):
    whole = om.seasons(om.weekly())
    p = json.loads((FIT.parent / "maxpf/next_params.json").read_text())["by_cut"]["full"]["level"]
    d = b.pos.map({pos: p[pos]["plain"]["d"] for pos in om.POS})
    if "full_decay" in b:
        d = b.full_decay
    history = [
        whole.reindex(pd.MultiIndex.from_arrays([b.player_id, b.t - j]))
        .drop(columns="pos")
        .fillna(0)
        .reset_index(drop=True)
        for j in range(3)
    ]
    now, prev, last = history
    assert (now.g >= b.g).all()
    b["g"] = now.g
    b["avail"] = (now.g + prev.g) / (16 + 16 * ((b.exp > 0) | (prev.g > 0)).astype(int))
    b["n"] = now.g + d * prev.g + d * d * last.g
    for k in ["rec", *om.LV]:
        b[k] = (now[k] + d * prev[k] + d * d * last[k]) / b.n.clip(lower=0.01)
        if k != "rec":
            b["now" + k] = now[k] / now.g.clip(lower=1)
    return b


def opportunities():
    sched = pd.read_parquet(RAW / "sched.parquet")
    sched = sched[(sched.game_type == "REG") & sched.season.between(2009, 2025)]
    starters = pd.concat(
        [
            sched[["game_id", k + "_qb_id"]].rename(columns={k + "_qb_id": "player_id"})
            for k in ("home", "away")
        ]
    )
    starters = starters.dropna().drop_duplicates().assign(start=1.0)
    rows = []
    for t in range(2009, 2026):
        cols = "game_id player_id season_type week position team attempts carries targets receptions rushing_yards".split()
        z = pd.read_parquet(RAW / f"stats_player_week_{t}.parquet", columns=cols)
        z = z[(z.season_type == "REG") & (z.week <= (16 if t <= 2020 else 17))].copy()
        z["team"] = z.team.replace(NORMAL)
        z["t"] = t
        tm = z.groupby(["team", "game_id"])
        z["runs"] = tm.carries.transform("sum").clip(lower=1)
        z["throws"] = tm.targets.transform("sum").clip(lower=1)
        z = z[z.position.isin(om.POS)].merge(
            starters, on=["game_id", "player_id"], how="left", validate="1:1"
        )
        z["start"] = z.start.fillna(0)
        z["unit"] = np.select(
            [z.position.eq("QB"), z.position.eq("RB")], [z.start, z.carries / z.runs], z.targets / z.throws
        )
        z["involve"] = np.select(
            [z.position.eq("QB"), z.position.eq("RB")],
            [z.attempts / 35, (z.carries + 1.5 * z.targets) / 25],
            z.targets / 10,
        )
        z["g"] = 1.0
        rows.append(z)
    return pd.concat(rows, ignore_index=True).sort_values(["t", "week"])


def summarize(x):
    z = x.groupby(KEY).agg(
        g=("g", "sum"),
        team=("team", "last"),
        unit=("unit", "sum"),
        involvement=("involve", "sum"),
        lastweek=("week", "max"),
        uses=("unit", "mean"),
        first=("unit", "first"),
        targets=("targets", "sum"),
    )
    z["volume"] = z.unit / np.where(z.index.get_level_values("t") <= 2020, 15, 16)
    return z


def profiles(b, weekly, aug):
    x = b[b.h == 1].copy().reset_index(drop=True)
    full = summarize(weekly)
    end = np.where(weekly.t <= 2020, 16, 17) if aug else 14
    cut = summarize(weekly[weekly.week <= end])
    recent = summarize(weekly[(weekly.week <= end) & (weekly.week > end - 4)])

    def align(db, offset=0):
        return db.reindex(pd.MultiIndex.from_arrays([x.player_id, x.t + offset])).reset_index(drop=True)

    today = align(cut)
    last = align(full, -1)
    late = align(recent)
    lead = align(full, 1)
    assert (today.g.fillna(0) == x.g).all()
    x["actual_role"] = lead.volume.fillna(0).clip(0, 1)
    x["old_team"] = today.team.fillna(last.team)
    assert x.old_team.notna().all()
    x["team"] = x.old_team
    if aug:
        change = align(pd.read_parquet(R / "moves.parquet").set_index(KEY))
        x["team"] = change.team.fillna(x.old_team)
    x["move"] = x.team.ne(x.old_team).astype(float)
    if aug:
        draft = pd.read_parquet(R / "draft.parquet").reset_index()
        x = x.merge(draft, on=["t", "team", "pos"], how="left", validate="m:1")
        for k in ["draft", "first", "high"]:
            x[k] = x[k].fillna(0.0)
    for frame in [today, late, last]:
        frame.fillna({k: 0.0 for k in frame if k != "team"}, inplace=True)
    x["usage"] = today.uses
    x["load"] = today.unit / (np.where(x.t <= 2020, 15, 16) if aug else 13)
    x["oldload"] = last.volume
    x["recent"] = late.unit / 4
    x["start_share"] = today["first"]
    x["usage_change"] = late.uses - today.uses
    x["opps"] = today.involvement / (x.g + 3)
    x["receiving"] = today.targets / (x.g + 4) / 5
    x["gone"] = ((np.where(x.t <= 2020, 16, 17) if aug else 14) - today.lastweek).clip(0, 6) / 6
    x["capital"] = np.log(301 / x.pick.clip(1, 300)) / 4 * np.exp(-x.exp / 2)
    x["young"] = np.exp(-x.exp / 2)
    x["older"] = (x.age - 27).clip(0, 12) / 5
    x["season_g"] = x.g / 16
    x["past_g"] = x.prev / 16
    x["skill"] = (x["50"] * x.n + 4 * x.pos.map(om.TYPICAL)) / (x.n + 4) / 10
    roster = []
    for y in range(2010, 2025):
        status = pd.read_parquet(
            RAW / f"roster_weekly_{y}.parquet", columns=["week", "game_type", "gsis_id", "status"]
        )
        w = (16 if y <= 2020 else 17) if aug else 14
        status = status[(status.week == w) & (status.game_type == "REG")]
        roster.append(status.assign(t=y).rename(columns={"gsis_id": "player_id"}))
    q = align(pd.concat(roster).drop_duplicates(KEY).set_index(KEY))
    x["reserve"] = q.status.isin(["PUP", "RES", "SUS", "RSN"]).astype(float)
    x["released"] = q.status.isin(["CUT", "RET", "DEV"]).astype(float)
    x["others"] = x.groupby(["t", "team", "pos"]).load.transform("sum") - x.load
    x["oldothers"] = x.groupby(["t", "old_team", "pos"]).load.transform("sum") - x.load
    x["incoming"] = x.groupby(["t", "team", "pos"]).capital.transform("sum") - x.capital
    x["crowded"] = x.others * x.load
    x["swing"] = x.others - x.oldothers
    if aug:
        x["threat"] = x.draft * x.load
        x["bigmove"] = x.move * x.load
    return x


def build():
    weekly = opportunities()
    for mode in ("week", "aug"):
        b = panel().reset_index(drop=True)
        if mode == "aug":
            b = finish(b)
        x = profiles(b, weekly, mode == "aug")
        assert not x.duplicated(KEY).any()
        print(
            mode,
            x.groupby("pos").agg(
                usage=("usage", "mean"), move=("move", "sum"), next_role=("actual_role", "mean")
            ),
        )
        print(x.groupby("t").move.sum().values)
        assert x.notna().all().all()
        b = b.merge(x[KEY + [c for c in x if c not in b]], on=KEY, how="left", validate="m:1")
        b.to_parquet(R / f"{mode}.parquet")


if __name__ == "__main__":
    build()
