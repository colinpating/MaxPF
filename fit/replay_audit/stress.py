"""Separate availability, scoring and waiver realism checks."""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from engine import PATH, Pool, T, bracket
from real import load


def one(a, fx, div):
    W = len(a)
    t = np.tile(np.arange(T), W)
    b = np.broadcast_to(a, (T * W, W, T)).copy()
    b[np.arange(len(t)), np.repeat(np.arange(W), T), t] += 1
    deltas = (bracket(b, fx, div)[:, :, 6] == t[:, None]).reshape(W, T, -1).mean(
        (1, 2)
    ) - 1 / T
    return {
        "one": 100 * deltas.mean(),
        "one_reg": 100 * deltas[:-3].mean(),
        "one_po": 100 * deltas[-3:].mean(),
    }


def snapmask(p):
    path = Path(os.environ["RAW"])
    snap = pd.read_parquet(path / f"snap_counts_{p.year}.parquet")
    lookup = (
        pd.read_parquet(path / "players.parquet")
        .dropna(subset=["pfr_id"])
        .drop_duplicates("pfr_id")
        .set_index("pfr_id")
        .gsis_id
    )
    rows = snap[(snap.game_type == "REG") & (snap.offense_snaps > 0)]
    active = (
        rows.groupby(["week", rows.pfr_player_id.map(lookup)])
        .size()
        .unstack()
        .reindex(index=range(1, p.W + 1), columns=p.pid)
    )
    return active.notna().values


def talent(p, own, base):
    skill = np.argsort(-p.pts[:14].sum(0))
    top = base[:14].sum(0).argsort()[-3:]
    same = np.isin(np.broadcast_to(own, p.games.shape)[:14], top)
    return {
        "scores": same[:, skill[:24]].mean(),
        "within": np.mean(
            [same[:, skill[p.p[skill] == i][:24]].mean() for i in range(4)]
        ),
    }


def real_usage(pool, pr):
    teamweeks = T * 14
    lg = pool.lg if pool.lg != "premium" else "sf"
    last = set()
    kept = {}
    count = points = 0
    for week in range(1, 15):
        data = json.loads(
            (PATH / f"api/{lg}{pool.year}_matchups_{week}.json").read_text()
        )
        updated = {}
        for m in data:
            for player in m["players"]:
                pair = (player, m["roster_id"])
                updated[pair] = kept.get(pair, week > 1 and player not in last)
            for player in m["starters"][: 10 if pool.sf else 8]:
                if (
                    updated.get((player, m["roster_id"]))
                    and pr.get((player, pool.year, week), 0) > 0.5
                ):
                    count += 1
                    points += m["players_points"][player]
        kept = updated
        last = {pid for pid, _ in kept}
    return {"pickup": count / teamweeks, "pickpts": points / teamweeks}


def audit(lg, year, pr):
    p = Pool(lg, year)
    own, _starters, matched, _core, total, _outside, opp, div, _extra = load(p)
    obs = p.simulate(own)[0]
    mask = snapmask(p) & ~p.games
    plus = np.where(mask, p.spj, p.exp)
    signed = p.raw.astype(float)

    def stress(owner, wa, base):
        return {
            "active": (p.simulate(owner, wa, exp=plus)[0][:14] - base[:14]).mean(),
            "signed": (p.simulate(owner, wa, pts=signed)[0][:14] - base[:14]).mean(),
        }

    rows = []
    row = dict(
        lg=lg,
        year=year,
        kind="observed",
        **real_usage(p, pr),
        **talent(p, own, matched),
        **stress(own, None, obs),
    )
    row["noscore"] = int((mask[:14] & (own[:14] >= 0) & (p.spj[:14] > 0.5)).sum())
    if year < 2026:
        row.update(one(total, opp, div))
    rows.append(row)
    rows.append(
        dict(
            lg=lg,
            year=year,
            kind="projected",
            **talent(p, own, obs),
            **(one(obs, opp, None) if year < 2026 else {}),
        )
    )
    for mode, w in [("base", 0.0), ("fix", float((PATH / "weight").read_text()))]:
        if lg == "premium" and mode == "fix":
            continue
        for j, slots, _, fx in p.cases(150):
            owner = p.cluster(slots, w, year * 10000 + j)
            wa = p.waivers(owner)
            base, _, star, *_ = p.simulate(owner, wa)
            flags = (star[:14, :, :, None] == wa[:14, None, None, :]).any(-1) & (
                star[:14] >= 0
            )
            dup = (star[:14, :, :, None] == wa[:14, None, None, :]).any(2).sum(1)
            ids = star[:14]
            pts = p.pts[np.arange(14)[:, None, None], ids]
            u = flags.sum() / 168
            record = dict(
                lg=lg,
                year=year,
                kind=mode,
                pickup=u,
                pickpts=pts[flags].sum() / 168,
                shared=np.maximum(0, dup - 1).sum() / 168,
                **talent(p, owner, base),
                **stress(owner, wa, base),
            )
            if year < 2026:
                record.update(one(base, fx, np.full(T, -1, "i")))
            rows.append(record)
    return pd.DataFrame(rows).groupby(["lg", "year", "kind"], as_index=False).mean()


if __name__ == "__main__":
    df = pd.read_csv(
        PATH / "sleeper_projections.csv.gz",
        dtype={"player_id": str},
        usecols=["player_id", "season", "week", "pts_half_ppr"],
    )
    pr = df.set_index(["player_id", "season", "week"]).pts_half_ppr.to_dict()
    all_data = [
        audit(lg, y, pr)
        for lg, years in [
            ("1qb", range(2023, 2027)),
            ("sf", [2025, 2026]),
            ("premium", [2025]),
        ]
        for y in years
    ]
    pd.concat(all_data).to_csv(PATH / "stress.csv", index=False)
