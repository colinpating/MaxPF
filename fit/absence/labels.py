"""Build local, dated player-week evidence without prices or subsequent outcomes."""

import os
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(os.getenv("RAW", "."))
DEPTH = Path(os.getenv("DEPTH", RAW))
T = Path(os.getenv("T", "/tmp/absence"))
POS = ("QB", "RB", "WR", "TE")
KEY = ["player_id", "team", "week"]
TEAMS = {"OAK": "LV", "STL": "LA", "LAR": "LA", "SD": "LAC", "JAC": "JAX", "WSH": "WAS"}
REASONS = ("injured", "blocked", "inactive", "low", "unknown", "normal")


def schedule(y, limit):
    s = pd.read_parquet(RAW / "sched.parquet")
    s = s[(s.season == y) & (s.game_type == "REG") & (s.week <= limit)].copy()
    s["kick"] = (
        pd.to_datetime(s.gameday + " " + s.gametime)
        .dt.tz_localize("US/Eastern")
        .dt.tz_convert("UTC")
        .astype("datetime64[ns, UTC]")
    )
    s = s.melt(
        id_vars=["week", "kick"],
        value_vars=["home_team", "away_team"],
        value_name="team",
    ).drop(columns="variable")
    s["team"] = s.team.replace(TEAMS)
    return s.sort_values("kick")


def depth(y, s):
    f = f"depth_charts_{y}.parquet"
    d = pd.read_parquet(DEPTH / f if (DEPTH / f).exists() else T / f)
    if y < 2025:
        d = d[(d.game_type == "REG") & (d.formation == "Offense")].rename(
            columns={
                "depth_team": "depth",
                "depth_position": "role",
                "club_code": "team",
            }
        )
    else:
        d["team"] = d.team.replace(TEAMS)
        d["dt"] = pd.to_datetime(d.dt, utc=True).astype("datetime64[ns, UTC]")
        dates = d[["dt", "team"]].drop_duplicates().sort_values("dt")
        choose = pd.merge_asof(
            s,
            dates,
            left_on="kick",
            right_on="dt",
            by="team",
            direction="backward",
            allow_exact_matches=False,
            tolerance=pd.Timedelta("10 days"),
        ).dropna(subset=["dt"])
        assert (choose.dt < choose.kick).all()
        d = choose.merge(d, on=["dt", "team"]).rename(
            columns={"pos_rank": "depth", "pos_abb": "role"}
        )
    d["role"] = d.role.str.strip().replace(
        {"LWR": "WR", "RWR": "WR", "HB": "RB", "SE": "WR", "FL": "WR"}
    )
    d["depth"] = pd.to_numeric(d.depth, errors="coerce")
    return d[d.role.isin(POS) & (d.depth >= 1)].sort_values("depth")


def classify(d):
    q = d.pos.eq("QB")
    cutoff = np.where(q, 5, 3)
    touch = d.carries.fillna(0) + np.where(q, d.attempts.fillna(0), d.targets.fillna(0))
    d["opp"] = touch
    d["played"] = d.offense_pct.notna() | d.carries.notna()
    d["small"] = np.where(d.offense_pct.notna(), d.offense_pct < 0.25, touch <= cutoff)
    starter = d.depth.eq(1) & (d.offense_pct.ge(0.40) | (touch > cutoff))
    d["starter"] = d.player_id.where(starter)
    d["ahead"] = d.groupby(["team", "week", "pos"]).starter.transform("first")
    d["inactive"] = d.status.isin(["INA", "DEV", "RES", "RSR", "PUP"]) & ~d.played
    d["ir"] = ~d.played & (d.status.eq("PUP") | (d.status.eq("RES") & d.code.eq("R01")))
    d["question"] = ~d.played & d.report_status.eq("Questionable") & d.medical
    hurt = d.ir | d.question | (d.report_status.isin(["Out", "Doubtful"]) & d.medical)
    uncertain = d.report_status.isin(
        ["Questionable", "Doubtful", "Out"]
    ) | d.status.isin(
        ["CUT", "RET", "SUS", "NWT", "TRD", "TRC", "RES", "RSR", "DEV", "PUP"]
    )
    blocked = d.depth.gt(1) & d.ahead.notna() & ~uncertain
    low = (d.played | d.status.eq("ACT")) & ~uncertain
    d["reason"] = np.select(
        [~d.small, hurt, blocked, d.inactive, low],
        ["normal", "injured", "blocked", "inactive", "low"],
        "unknown",
    )
    return d


def season(y, players):
    limit = 14 if y == 2026 else (16 if y <= 2020 else 17)
    s = schedule(y, limit)

    def read(typ):
        file = f"{typ}_{y}.parquet"
        d = pd.read_parquet(RAW / file if (RAW / file).exists() else T / file)
        return d[
            (d["season_type" if typ == "stats_player_week" else "game_type"] == "REG")
            & (d.week <= limit)
        ]

    def keyed(d, cols):
        d = (
            d.rename(columns={"gsis_id": "player_id"})[KEY + cols]
            .dropna(subset=KEY)
            .copy()
        )
        d["team"] = d.team.replace(TEAMS)
        return d.drop_duplicates(KEY).set_index(KEY)

    r = (
        read("roster_weekly").rename(columns={"status_description_abbr": "code"})
        if y >= 2002
        else pd.DataFrame(columns=[*KEY, "status", "code"])
    )
    i = (
        read("injuries").copy()
        if y >= 2009
        else pd.DataFrame(
            columns=[*KEY, "report_status", "report_primary_injury"], dtype=str
        )
    )
    i["medical"] = i.report_primary_injury.fillna("").str.strip().ne(
        ""
    ) & ~i.report_primary_injury.str.contains(
        "rest|personal|not injury|non.injury", case=False, na=False
    )
    stats = read("stats_player_week")
    if 2003 <= y <= 2008:
        # The archived target column is nearly empty even though catches are present.
        # Catches give a lower bound for proving ordinary usage. Do not infer low usage.
        stats = stats.assign(targets=stats[["targets", "receptions"]].max(axis=1))
    frames = [
        keyed(depth(y, s), ["depth", "role"]),
        keyed(stats, ["carries", "targets", "attempts"]),
    ]
    if y >= 2009:
        frames.insert(0, keyed(i, ["report_status", "medical"]))
    if y >= 2002:
        frames.insert(0, keyed(r, ["status", "code"]))
    if y >= 2012:
        ids = (
            pd.concat([players[["pfr_id", "gsis_id"]], r[["pfr_id", "gsis_id"]]])
            .dropna()
            .drop_duplicates()
            .drop_duplicates("pfr_id", keep=False)
        )
        snaps = read("snap_counts").merge(
            ids, left_on="pfr_player_id", right_on="pfr_id"
        )
        frames.append(keyed(snaps, ["offense_pct"]))
    d = (
        pd.concat(frames, axis=1)
        .reset_index()
        .merge(s, on=["week", "team"], validate="many_to_one")
    )
    if y < 2012:
        d["offense_pct"] = np.nan
    d = d.merge(
        players.rename(columns={"gsis_id": "player_id"}),
        on="player_id",
        validate="many_to_one",
    )
    if y < 2009:
        d["report_status"] = np.nan
        d["medical"] = False
    if y < 2002:
        d["code"] = np.nan
        d["status"] = np.nan
    d["medical"] = d.medical.eq(True)
    d.loc[d.role.notna() & d.role.ne(d.pos), "depth"] = np.nan
    d = d.drop_duplicates(["player_id", "week"], keep=False).copy()
    d = classify(d)
    if 2003 <= y <= 2008:
        unknown = d.pos.ne("QB") & d.small & d.reason.isin(["low", "blocked"])
        d.loc[unknown, "reason"] = "unknown"
    d["season"] = y
    d["week"] = d.week.astype(int)
    return d[d.entry.between(y - 3, y)].drop(columns=["starter", "kick", "pfr_id"])


def main():
    T.mkdir(parents=True, exist_ok=True)
    p = pd.read_parquet(RAW / "players.parquet")
    p = (
        p[p.position.isin(POS)]
        .dropna(subset=["gsis_id"])
        .drop_duplicates("gsis_id", keep=False)
        .copy()
    )
    p["entry"] = p.draft_year.fillna(p.rookie_season)
    p = p.rename(columns={"position": "pos"})[
        ["gsis_id", "pfr_id", "pos", "entry", "display_name", "draft_pick"]
    ]
    allweeks = pd.concat([season(y, p) for y in range(2009, 2027)], ignore_index=True)
    assert not allweeks.duplicated(["season", "week", "player_id"]).any()
    allweeks.to_parquet(T / "weeks.parquet")
    a = allweeks[allweeks.season - allweeks.entry <= 1]
    archive = pd.concat([season(y, p) for y in range(2001, 2009)], ignore_index=True)
    archive.to_parquet(T / "pre-injury-weeks.parquet")
    a = pd.concat([archive[archive.season - archive.entry <= 1], a], ignore_index=True)
    counts = pd.crosstab(a.season, a.reason)
    counts["depth_listed"] = a.groupby("season").depth.count()
    counts["snaps_observed"] = a.groupby("season").offense_pct.count()
    counts["players"] = a.groupby("season").player_id.nunique()
    counts["last_week"] = a.groupby("season").week.max()
    early_rb = a[a.pos.eq("RB") & a.draft_pick.le(100) & a.reason.eq("blocked")]
    counts["early_rb_blocks"] = (
        early_rb.groupby("season").size().reindex(counts.index, fill_value=0)
    )
    hurt = a[a.reason.eq("injured")].groupby(["season", "player_id"]).size()
    counts["six_medical_weeks"] = (
        hurt.ge(6).groupby(level=0).sum().reindex(counts.index, fill_value=0)
    )
    counts.to_csv(Path(__file__).with_name("coverage.csv"))
    print(counts)
    print(
        a.groupby("season").agg(
            charts=("depth", "count"),
            reports=("report_status", "count"),
            snap=("offense_pct", "count"),
            rows=("week", "size"),
        )
    )


if __name__ == "__main__":
    main()
