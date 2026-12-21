"""Five-horizon QB audit, deliberately outside publishing. No independent audit clock."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from fit.inseason import events
from fit.inseason.baseline import WORK, K
from fit.inseason.model import weight
from fit.inseason.report import save
from fit.ktc import disagreement


def audit(d):
    """One cut's pricing rows. Always preserve full precision through classification."""
    (t,) = d.t.unique()
    (week,) = d.week.unique()
    f = d.loc[d.young].copy()
    q = f[["player_id", "h", "recent", "starts", "medical", "week"]].assign(
        season=t,
        expected_games=f.new_games,
        opener=f.new_first,
        start_share=f.new_share,
        survival=f.new_surv,
        conditional_games=f.new_cond,
        provisional=~f.medical,
    )
    if not np.isfinite(
        q[["expected_games", "opener", "start_share", "recent"]].values
    ).all():
        raise ValueError("Incomplete shadow evidence")
    if not q.expected_games.between(0, 17).all() or not q.opener.between(0, 1).all():
        raise ValueError("Invalid forecast")
    if not np.allclose(
        q.expected_games, q.survival * q.conditional_games, rtol=0, atol=1e-10
    ):
        raise ValueError("Job and price disagree")
    jobs = disagreement.job_inputs(q, t, week, shadow=True)
    return jobs, q


def screen(d):
    # Research release sensitivity only. Existing identity, injury, role and
    # roster checks still apply in disagreement.classify.
    z = d[d.h.eq(1) & d.young & d.finish.le(2025)].copy()
    rows = []
    for group, m in [
        ("four_starts", (z.prior + z.starts >= 4)),
        ("also_80pct", (z.prior + z.starts >= 4) & (z.new_first >= 0.8)),
    ]:
        a = z[m & ~z.medical & z.recent.ge(0.75)]
        w = weight(a)
        w /= w.sum()
        rows.append(
            {
                "screen": group,
                "player_seasons": a.groupby(["player_id", "t"]).ngroups,
                "checkpoints": len(a),
                "forecast": w @ a.new_first,
                "started": w @ a.opener,
                "miss": w @ (1 - a.opener),
            }
        )
    save(rows, "screen.csv")


def run(latest):
    df = pd.read_parquet(WORK / "forecasts.parquet")
    screen(df)
    generated = []
    for (t, w), f in df.groupby(["t", "week"]):
        jobs, q = audit(f)
        generated.append(q)
    pd.concat(generated, ignore_index=True).to_parquet(
        WORK / "audit.parquet", index=False
    )
    doc = json.loads((K / "current/roster_titles.json").read_text())
    snap = json.loads(Path(latest).read_text())
    (season,) = {r["season"] for r in snap["leagues"]}
    w = doc["week"]
    raw = Path(disagreement.RAW)
    meta = (
        pd.read_parquet(raw / "players.parquet")
        .dropna(subset=["gsis_id"])
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    frames = []
    for year, end in [(season - 1, 18), (season, w)]:
        times, rows = events.feed(year, meta, end)
        snap_rows = events.reconcile(events.available(rows, times.max()))
        frames.append(
            snap_rows[snap_rows.kind == "game"][["week", "team", "id"]]
            .rename(columns={"team": "club", "id": "qb"})
            .assign(season=year)
        )
    evidence = disagreement.evidence(raw, season, w, observed=pd.concat(frames))
    this = df[df.t.eq(season) & df.week.eq(w)]
    jobs, _ = audit(this)
    # The same reconciled starts feed handoffs and the minimum-evidence rule.
    active = evidence[0]
    for r in this[this.young & this.h.eq(1)].itertuples():
        rec = active.setdefault(r.player_id, {})
        rec["meaningful"] = int(r.starts + r.prior)
    for league in doc["leagues"]:
        key = league["key"]
        (roster,) = [
            r for r in snap["leagues"] if ("superflex" in r["slots"]) == (key == "sf")
        ]
        meta = {
            "week": w,
            "market": doc["ktc_asof"],
            "built": doc["built"],
            "run": snap["generated"],
        }
        result = disagreement.build(league, roster, meta, evidence, jobs, {})
        # No KTC repricing or reapproval. Only the role and medical screen is under test.
        rows = [r for r in result["flags"] if r["pos"] == "QB"]
        (WORK / f"audit-{key}.json").write_text(json.dumps(rows, allow_nan=False))
        print(
            key,
            len(rows),
            "QBs",
            sum(r["type"] != disagreement.OK for r in rows),
            "holds",
        )


if __name__ == "__main__":
    run(sys.argv[1])
