"""Build a dated draft universe and pregame ranks, keeping old outcome keys separate."""

import os
import runpy
import sys
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(os.environ["S"])
O = Path(os.environ["O"])
RAW = Path(os.environ["RAW"])
POS = ["QB", "RB", "WR", "TE"]


def ranks(a, y, r, pids, pos, schedule):
    # The only current-season inputs here are archived weekly forecasts, rosters,
    # injury reports and an explicitly truncated ledger of preceding weeks.
    model = a["model"]
    hist = a["S_IDX"]
    meta = a["meta"]
    n = len(pids)
    reg = 13 if y <= 2020 else 14
    W = reg + 3
    pre = np.zeros(n)
    exp = np.zeros((W, n))
    if y < 2020:
        d = a["d"]
        prev = {
            k: [
                (int(v.week), v.pts, v.xpts if v.has_ep else None)
                for v in g.sort_values("week").itertuples()
            ]
            for k, g in d[d.season.eq(y)].groupby("player_id")
        }
    for i, (pid, z) in enumerate(zip(pids, pos)):
        past = []
        for yr in range(y - 1, y - 4, -1):
            if (pid, yr) in hist.index:
                row = hist.loc[pid, yr]
                past.append((row.ppg, row.g))
            else:
                past.append((0.0, 0.0))
        m = meta.loc[pid] if pid in meta.index else None
        age = (
            (pd.Timestamp(f"{y}-09-01") - m.birth_date).days / 365.25
            if m is not None and pd.notna(m.birth_date)
            else np.nan
        )
        M = a["pm"].get((y - 1, z), np.nan)
        start = (
            next(
                (k for k in [m.draft_year, m.rookie_season] if pd.notna(k) and k <= y),
                y - 3,
            )
            if m is not None
            else y - 3
        )
        rookie = start == y
        pick = (m.draft_pick if pd.notna(m.draft_pick) else 300) if rookie else None
        pre[i], rel = model.preseason_level(z, past, age, M, y - start, pick=pick)
        if y >= 2020:
            exp[:, i] = [a["SPROJ"].get((pid, y, w + 1), 0.0) for w in range(W)]
        else:
            tier = model.tier_of(z, pre[i], M)
            for w in range(W):
                exp[w, i] = model.inseason_level(
                    z,
                    pre[i],
                    rel,
                    [q for q in prev.get(pid, []) if q[0] < w + 1],
                    W=model.history_weight(z, past),
                    rookie=rookie,
                    started=w > 0,
                    tier=tier,
                )[0]
    # Opening roster is the only admission rule for the draft. Midyear call-ups
    # remain free agents until an eligible week.
    ix = dict(zip(pids, range(n)))
    draft = np.zeros(n, bool)
    for x in r[r.week.eq(1)].itertuples():
        if x.gsis_id in ix and (
            y == 2015 or x.status not in ("CUT", "RET", "UFA", "TRD")
        ):
            draft[ix[x.gsis_id]] = True
    if y < 2020:
        inj = pd.read_parquet(RAW / f"injuries_{y}.parquet")
        out = set(
            zip(
                inj.gsis_id[inj.report_status.isin(["Out", "Doubtful"])],
                inj.week[inj.report_status.isin(["Out", "Doubtful"])],
            )
        )
        eligible = np.zeros_like(exp, bool)
        for w in range(W):
            teams = set(
                schedule.loc[
                    schedule.week.eq(w + 1), ["home_team", "away_team"]
                ].values.flatten()
            )
            for team, g in r[(r.week == w + 1) & (r.status == "ACT")].groupby("team"):
                if team not in teams:
                    continue
                qb = []
                for pid in g.gsis_id:
                    if (
                        y == 2015
                        and w >= 3
                        and not any(w - 2 <= q[0] <= w for q in prev.get(pid, []))
                    ):
                        continue
                    if pid not in ix or (pid, w + 1) in out:
                        continue
                    i = ix[pid]
                    if pos[i] == "QB":
                        qb.append(i)
                    else:
                        eligible[w, i] = True
                if qb:
                    # Prior appearance, then prior projection. No current stat line.
                    def key(i, w=w):
                        last = [q[0] for q in prev.get(pids[i], []) if q[0] < w + 1]
                        return (max(last, default=0), exp[w, i])

                    eligible[w, max(qb, key=key)] = True
        exp *= eligible
    return pre, np.maximum(exp, 0), draft


def run(lg):
    sys.argv = ["calibrate", str(RAW), str(S), str(S / f"{lg}.json"), str(O / lg)]
    os.environ["CL_SEASONS"] = ",".join(map(str, range(2015, 2026)))
    a = runpy.run_path(str(S / "old/fit/calibrate_levels.py"))
    sched = pd.read_parquet(RAW / "sched.parquet")
    for y in range(int(os.getenv("LAST", "2025")), 2014, -1):
        r = pd.read_parquet(RAW / f"roster_weekly_{y}.parquet")
        if y == 2015:
            # Old team abbreviations and retrospectively updated status fields.
            r["team"] = r.team.replace(
                {"ARZ": "ARI", "HST": "HOU", "BLT": "BAL", "CLV": "CLE", "SL": "STL"}
            )
            r["status"] = "ACT"
        r = r[r.game_type.eq("REG") & r.gsis_id.notna()].sort_values("week")
        z = r[r.position.isin(POS)].drop_duplicates("gsis_id")
        names = dict(zip(z.gsis_id, z.position))
        old = np.load(S / f"{lg}{y}.npz")
        # Frozen outcome cohort also includes a few players absent in the roster file.
        for k, v in zip(old["pid"], old["pos"]):
            names.setdefault(k, v)
        pid = np.array(sorted(names))
        pos = np.array([names[k] for k in pid])
        pre, exp, draft = ranks(
            a, y, r, pid, pos, sched[(sched.season == y) & (sched.game_type == "REG")]
        )
        loc = pd.Index(pid).get_indexer(old["pid"])
        assert (loc >= 0).all() and np.isfinite(pre).all()
        np.savez(
            O / f"{lg}{y}.npz", pid=pid, pos=pos, pre=pre, exp=exp, draft=draft, loc=loc
        )
        print(
            lg,
            y,
            len(pid),
            draft.sum(),
            (exp > 0).sum(),
            ((exp[:, loc] > 0) & ~old["games"]).sum(),
            flush=True,
        )


if __name__ == "__main__":
    run(sys.argv[1])
