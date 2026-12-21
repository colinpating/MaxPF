"""Join event facts to the first usable cut. No end-of-season roster backfill."""

import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from fit.inseason.baseline import RAW, WORK, release_cut
from fit.young_qb.medical import MEDICAL_RESERVE

HOLD = MEDICAL_RESERVE | {"IR"}


def clock(schedule):
    # Weekly releases without observation logs get a conservative slate-close proxy.
    dates = pd.to_datetime(schedule.gameday, utc=True)
    c = dates.groupby(schedule.week).max() + pd.Timedelta(hours=42)
    c.loc[0] = dates.min() - pd.Timedelta(days=1)
    return c.sort_index()


def available(df, stamp):
    return df.loc[df.available.le(stamp) & df.event.le(stamp)].copy()


def feed(t, meta, end):
    sched = pd.read_parquet(
        RAW / "sched.parquet",
        filters=[("game_type", "=", "REG"), ("season", "=", t), ("week", "<=", end)],
    )
    sched = sched[sched.home_score.notna()]
    if not len(sched):
        if end:
            raise ValueError("No completed game by the requested cut")
        kickoff = pd.read_parquet(
            RAW / "sched.parquet",
            filters=[("game_type", "=", "REG"), ("season", "=", t)],
            columns=["gameday"],
        ).gameday.min()
        times = pd.Series({0: pd.to_datetime(kickoff, utc=True) - pd.Timedelta(days=1)})
    else:
        times = clock(sched)
    games = pd.concat(
        [
            sched[["week", side + "_team", side + "_qb_id"]].set_axis(
                ["week", "team", "id"], axis=1
            )
            for side in ("away", "home")
        ]
    )
    games["kind"] = "game"

    def read(prefix):
        path = RAW / f"{prefix}_{t}.parquet"
        if not path.exists():
            return pd.DataFrame()
        a = pd.read_parquet(path, filters=[("week", "<=", end)])
        return a[
            (a["season_type" if prefix.startswith("stats") else "game_type"] == "REG")
            & a.position.eq("QB")
        ].copy()

    rows = [games]
    z = read("stats_player_week")
    rows.append(
        z.assign(
            kind="stats",
            id=z.player_id,
            pts=(z.fantasy_points_ppr.fillna(0) - 0.5 * z.receptions.fillna(0)).clip(
                lower=0
            ),
            db=z.attempts.fillna(0) + z.sacks_suffered.fillna(0),
        )[["kind", "week", "team", "id", "pts", "db"]]
    )
    r = read("roster_weekly")
    if len(r):
        rows.append(
            r.assign(kind="roster", id=r.gsis_id)[
                ["kind", "week", "team", "id", "status"]
            ]
        )
    inj = read("injuries")
    if len(inj):
        time = (
            pd.to_datetime(inj["date_modified"], utc=True, errors="coerce")
            if "date_modified" in inj
            else pd.NaT
        )
        rows.append(
            inj.assign(
                kind="injury", id=inj.gsis_id, status=inj.report_status, reported=time
            )[["kind", "week", "team", "id", "status", "reported"]]
        )
    snap = read("snap_counts")
    if len(snap):
        keys = (
            meta.reset_index()
            .dropna(subset=["pfr_id"])
            .drop_duplicates("pfr_id", keep=False)
            .set_index("pfr_id")
            .gsis_id
        )
        rows.append(
            snap.assign(
                kind="snaps", id=snap.pfr_player_id.map(keys), snaps=snap.offense_snaps
            )[["kind", "week", "team", "id", "snaps"]]
        )
    path = (
        Path(
            os.environ.get("DEPTH", "/tmp/roles")
            if 2010 <= t <= 2025
            else os.environ.get("EXTRA", "/tmp/football_process")
        )
        / f"depth_charts_{t}.parquet"
    )
    if path.exists():
        d = pd.read_parquet(path)
        if "dt" in d:
            d = d[d.pos_abb.eq("QB")].copy()
            event = pd.to_datetime(d.dt, utc=True)
            d = d.assign(
                week=np.searchsorted(times.to_numpy(), event.to_numpy()),
                depth=d.pos_rank,
                event=event,
            )
        else:
            d = d[(d.game_type == "REG") & d.position.eq("QB")].copy()
            d = d.assign(
                team=d.club_code, depth=pd.to_numeric(d.depth_team, errors="coerce")
            )
        rows.append(
            d.assign(kind="depth", id=d.gsis_id)[
                ["kind", "week", "team", "id", "depth"]
                + (["event"] if "event" in d else [])
            ]
        )
    events = pd.concat(rows, ignore_index=True)
    events["team"] = events.team.replace(
        {
            "SD": "LAC",
            "OAK": "LV",
            "STL": "LA",
            "SL": "LA",
            "ARZ": "ARI",
            "BLT": "BAL",
            "CLV": "CLE",
            "HST": "HOU",
        }
    )
    # Roster and depth teams can have a bye or be awaiting kickoff.
    # Validate only observed stat lines in timeline().
    events = events[
        events.week.isin(times.index) & (events.id.notna() | events.kind.eq("game"))
    ].copy()
    events.week = events.week.astype(int)
    if "event" not in events:
        events["event"] = events.week.map(times)
    events["event"] = events.event.fillna(events.week.map(times))
    events["available"] = events.event
    if "reported" in events:
        events["available"] = events.event.where(
            ~(pd.to_datetime(events.reported, utc=True) > events.event),
            pd.to_datetime(events.reported, utc=True),
        )
    return times, events.sort_values(["week", "event"], kind="stable")


def reconcile(rows):
    """After prefixing, correct only single-QB contradictions with two witnesses.

    No snap credit for the listed starter AND no box line. A single QB
    must have both snaps and dropbacks. Never guess in multi-QB games.
    """
    stats = {(r.id, r.week) for r in rows[rows.kind.eq("stats")].itertuples()}
    passes = {
        (r.id, r.week) for r in rows[rows.kind.eq("stats")].itertuples() if r.db > 0
    }
    active = defaultdict(set)
    for r in rows[rows.kind.eq("snaps")].itertuples():
        if r.snaps > 0:
            active[r.team, r.week].add(r.id)
    corrected = rows.copy()
    for r in rows[rows.kind.eq("game")].itertuples():
        known = active[r.team, r.week]
        if r.id in known or (r.id, r.week) in stats or len(known) != 1:
            continue
        (only,) = known
        if (only, r.week) in passes:
            corrected.at[r.Index, "id"] = only
    return corrected


def lookup(rows):
    data = defaultdict(dict)
    for r in rows.itertuples():
        if r.kind == "game":
            data["game"][r.team, r.week] = r.id if pd.notna(r.id) else ""
            data["last"][r.team] = r.week
            data["start"][r.id, r.week] = r.team
        else:
            data[r.kind][r.id, r.week] = r
            if r.kind == "depth":
                data["rank"][r.id] = r
    return data


def timeline(p, data, week):
    line = []
    for w in range(1, week + 1):
        key = (p, w)
        row = data["roster"].get(key)
        stat = data["stats"].get(key)
        team = stat.team if stat else data["start"].get(key, row.team if row else None)
        if (team, w) not in data["game"]:
            assert not stat, (p, w, team)
            continue
        start = int(data["game"][team, w] == p)
        report = data["injury"].get(key)
        med = bool((row and row.status in HOLD) or (report and report.status == "Out"))
        snap = data["snaps"].get(key)
        line.append(
            (
                start,
                int(stat is not None),
                stat.db if stat else 0.0,
                stat.pts if stat else 0.0,
                snap.snaps if snap else 0.0,
                int(snap is not None),
                int(med),
                w,
            )
        )
    return np.array(line, dtype=float).reshape(-1, 8)


def summarize(cur, prev, depth, medical):
    # start, statistical appearance, dropbacks, points, snaps, snap feed, medical, week
    line = np.vstack((prev, cur))
    s, g, db, pts, snaps, known, absent, _ = line.T
    recent = s[-4:]
    weight = 0.72 ** np.arange(len(s))[::-1]
    job = weight @ s / (weight.sum() + 0.8)
    relief = ((1 - s) * snaps).sum()
    starts = np.flatnonzero(cur[:, 0])
    tenure = len(cur) - starts[0] if len(starts) else 0
    return {
        "recent": recent.sum() / max(1, len(recent)),
        "last": s[-1] if len(s) else 0,
        "ew": job,
        "opportunity": tenure,
        "starts": cur[:, 0].sum(),
        "prior": prev[:, 0].sum(),
        "team_games": len(cur),
        "prior_team": len(prev),
        "previous_games": prev[:, 1].sum(),
        "appear": cur[:, 1].sum(),
        "count": len(line),
        "db": db.sum() / 500,
        "relief": relief / 200,
        "snap_starts": s @ snaps / 900,
        "snap_seen": known.sum() / max(1, g.sum()),
        "absences": absent.sum() / 5,
        "depth": 1 / max(1, depth) if np.isfinite(depth) else 0.5,
        "listed": float(np.isfinite(depth)),
        "medical": bool(medical),
        "score": (pts.sum() - 12 * g.sum()) / (6 * (g.sum() + 4)),
        "pace": (db.sum() - 21 * g.sum()) / (20 * (g.sum() + 4)),
        "share": cur[:, 0].sum() / (2 + len(cur)),
        "held": cur[:, 0].sum() / (2 + tenure),
    }


def build(t, week, data, previous, people):
    d = lookup(data)
    out = []
    injured = {
        p
        for (p, w), r in d["injury"].items()
        if w == d["last"].get(r.team) and r.status == "Out"
    }
    reserve = {p for (p, w), r in d["roster"].items() if w == week and r.status in HOLD}
    ids = (
        set(previous)
        | {p for p, w in d["stats"]}
        | {p for p, m in people.items() if 0 <= t - m[0] <= 3 and m[1] < 300}
    )
    lines = {}
    for p in sorted(ids):
        if p not in people:
            continue
        draft, pick, birth, name = people[p]
        cur = timeline(p, d, week)
        if len(cur):
            lines[p] = cur
        prev = previous.get(p, np.empty((0, 8)))
        exp = t - draft
        if not (
            cur[:, 1].sum() + prev[:, 1].sum() >= 4 or (0 <= exp <= 3 and pick < 300)
        ):
            continue
        rank = d["rank"].get(p)
        values = summarize(
            cur, prev, rank.depth if rank else np.nan, p in injured | reserve
        )
        age = (
            (pd.Timestamp(t, 9, 1) - birth).days / 365.25
            if pd.notna(birth)
            else 23 + exp
        )
        out.append(
            dict(
                player_id=p,
                t=t,
                week=week,
                name=name,
                age0=age,
                experience=exp,
                slot=pick,
                **values,
            )
        )
    return out, lines


def run(today=False, schedule_only=False):
    meta = (
        pd.read_parquet(RAW / "players.parquet")
        .dropna(subset=["gsis_id"])
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    people = {
        i: (
            (
                m.draft_year
                if pd.notna(m.draft_year)
                else m.rookie_season
                if pd.notna(m.rookie_season)
                else 1990
            ),
            m.draft_pick if pd.notna(m.draft_pick) and m.draft_pick > 0 else 300,
            pd.to_datetime(m.birth_date),
            m.display_name,
        )
        for i, m in meta[meta.position.eq("QB")].iterrows()
    }
    tab = []
    targets = []
    previous = {}
    for t in range(2025, 2027) if today else range(2008, 2026):
        print("events", t, flush=True)
        times, events = feed(t, meta, release_cut() if t == 2026 else 18)
        for w in (
            [times.index.max()] if t == 2008 or (today and t == 2025) else times.index
        ):
            prefix = available(events, times.loc[w])
            if not schedule_only:
                orig = prefix
                prefix = reconcile(orig)
                if w == times.index.max():
                    print("corrected", t, (orig.id != prefix.id).sum(), flush=True)
            rows, lines = build(t, w, prefix, previous, people)
            if t > 2008 and (not today or t == 2026):
                tab.extend(rows)
        previous = lines
        if not today:
            for p, a in lines.items():
                f = a[a[:, -1] <= (16 if t <= 2020 else 17)]
                targets.append(
                    {
                        "player_id": p,
                        "finish": t,
                        "opener": float(bool(len(a) and a[0, 7] == 1 and a[0, 0])),
                        "starts_y": a[:, 0].sum() / (16 if t <= 2020 else 17),
                        "games_y": f[:, 1].sum(),
                        "points_y": f[:, 3].sum(),
                    }
                )
    pd.DataFrame(tab).to_parquet(
        WORK / ("current.parquet" if today else "evidence.parquet"), index=False
    )
    if not today:
        pd.DataFrame(targets).to_parquet(WORK / "targets.parquet", index=False)


if __name__ == "__main__":
    run(
        "--today" in sys.argv,
        "--schedule-only" in sys.argv or os.environ.get("SCHEDULE_ONLY") == "1",
    )
