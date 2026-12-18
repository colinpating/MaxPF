"""Observed standings, matched core lineups and all-target title counterfactuals."""

import json
import sys

import numpy as np
import pandas as pd
from engine import PATH, Pool, T, bracket, frame, impacts, ledger


def load(pool):
    lg = pool.lg if pool.lg != "premium" else "sf"
    key = lg + str(pool.year)

    def read(s):
        return json.loads((PATH / f"api/{key}_{s}.json").read_text())

    ids = json.loads((PATH / "ids.json").read_text())
    # Repair stale Conklin GSIS and an omitted fullback for roster linkage only.
    ids.update({"5133": "00-0034270", "11510": "00-0038738"})
    index = {p: i for i, p in enumerate(pool.pid)}
    mapping = {k: index.get(v, -1) for k, v in ids.items()}
    records = sorted(read("rosters"), key=lambda x: x["id"])
    div = np.array([r["stats"].get("division", 0) for r in records], "i")
    own = np.full(pool.exp.shape, -1, "i")
    n = 10 if pool.sf else 8
    starters = np.full((pool.W, T, 10), -1, "i")
    total = np.zeros((pool.W, T))
    outside = total.copy()
    core = total.copy()
    matched = total.copy()
    schedule = np.zeros((1, 14, T), "i")
    miss = zero = adds = onbench = starts = 0
    weeks = []
    lid = pd.read_csv(PATH / "league/leagues.csv", dtype=str)
    lid = lid[
        lid.season.eq(str(pool.year))
        & lid.name.str.startswith("Super" if pool.sf else "Die")
    ].league_id.item()
    tx = pd.read_csv(
        PATH / "league/transactions.csv.gz", dtype={"league_id": str, "player_id": str}
    )
    good = tx[
        (tx.league_id == lid)
        & tx.type.isin(["waiver", "free_agent"])
        & tx.status.eq("complete")
        & tx.action.eq("add")
    ]
    moves = set(zip(good.roster_id, good.player_id, good.week))
    for w in range(pool.W):
        data = sorted(read("matchups_" + str(w + 1)), key=lambda x: x["roster_id"])
        weeks.append(data)
        assert len(data) == T
        for t, m in enumerate(data):
            if w < 14:
                opponent = [
                    i
                    for i, r in enumerate(data)
                    if i != t and r["matchup_id"] == m["matchup_id"]
                ]
                assert len(opponent) == 1
                schedule[0, w, t] = opponent[0]
            score = m["players_points"]
            total[w, t] = m["points"]
            assert abs(sum(score.get(i, 0) for i in m["starters"]) - m["points"]) < 0.02
            outside[w, t] = sum(score.get(i, 0) for i in m["starters"][n:])
            core[w, t] = total[w, t] - outside[w, t]
            for sid in m["players"]:
                i = mapping.get(sid, -1)
                if i >= 0:
                    assert own[w, i] < 0
                    own[w, i] = t
            for j, sid in enumerate(m["starters"][:n]):
                i = mapping.get(sid, -1)
                if i >= 0:
                    starters[w, t, j] = i
                    matched[w, t] += pool.pts[w, i]
                if w >= 14:
                    continue
                starts += 1
                miss += int(i < 0 and score.get(sid, 0) != 0)
                zero += int(i >= 0 and not pool.games[w, i])
                if (
                    w
                    and sid not in weeks[-2][t]["players"]
                    and any((t + 1, sid, k) in moves for k in (w, w + 1))
                ):
                    adds += 1
        if w < 14:
            for t, m in enumerate(data):
                onbench += sum(
                    1
                    for sid in m["players"]
                    if m["players_points"].get(sid, 0) == 0
                    and mapping.get(sid, -1) >= 0
                    and not pool.games[w, mapping[sid]]
                    and pool.spj[w, mapping[sid]] > 1
                )
    pf = total[:14].sum(0)
    wins = (total[:14] > np.take_along_axis(total[:14], schedule[0], axis=1)).sum(0)
    np.testing.assert_allclose(
        pf,
        [r["stats"]["fpts"] + r["stats"]["fpts_decimal"] / 100 for r in records],
        atol=0.02,
    )
    np.testing.assert_equal(wins, [r["stats"]["wins"] for r in records])
    path = bracket(np.pad(total, ((0, 17 - pool.W), (0, 0))), schedule, div)[0, 0]
    meta = read("winners_bracket")
    ids = path + 1
    assert set(ids[3:5]) == {meta[0]["t1"], meta[0]["t2"]}
    assert set(ids[[2, 5]]) == {meta[1]["t1"], meta[1]["t2"]}
    assert list(ids[:2]) == [meta[2]["t1"], meta[3]["t1"]]
    if pool.year < 2026:
        assert ids[6] == next(x["w"] for x in meta if x.get("p") == 1)
    return (
        own,
        starters,
        matched,
        core,
        total,
        outside,
        schedule,
        div,
        {
            "missing": miss,
            "nostat": zero,
            "adds": adds / 156,
            "slots": starts,
            "bench": onbench,
            "cut": pf[path[5]],
        },
    )


def history(lg, year, summary_only=False):
    pool = Pool(lg, year)
    own, starters, matched, core, total, outside, opp, div, extra = load(pool)
    allteams = np.arange(T, dtype="i")
    tar = np.tile(allteams, len(pool.test))
    players = np.repeat(pool.test, T)
    kw = {"players": players, "target": tar} if year < 2026 and not summary_only else {}
    base, mx, chosen, A, Z, dm = pool.simulate(own, **kw)
    rows = []
    # Broaden eligibility to include projected players with no eventual stat line.
    # This is an availability stress test, not a historical pre-kickoff feed.
    mask = (pool.spj > 0.5) & ~pool.games
    unaware = np.where(mask, pool.spj, pool.exp)
    naive, _, blind, *_ = pool.simulate(own, exp=unaware)
    for label, a, s in [
        ("actual", total, starters),
        ("core", core, starters),
        ("matched", matched, starters),
        ("projected", base, chosen),
        ("blind", naive, blind),
    ]:
        row = pool.describe(own, a, mx, s)
        if label == "actual":
            row.update(extra)
            row["pickup"] = extra["adds"]
        if year < 2026:
            row.update(ledger(a, 14, opp, div if label == "actual" else None))
        rows.append(dict(lg=lg, year=year, kind=label, **row))
    if not kw:
        return rows
    rng = np.random.default_rng(202612)
    permutations = np.array([rng.permutation(T) for _ in range(256)])
    fixtures = permutations[
        np.arange(len(permutations))[:, None, None],
        opp[0][np.arange(14)[None, :, None], np.argsort(permutations)[:, None, :]],
    ].astype("i")
    assert (np.take_along_axis(fixtures, fixtures, axis=2) == np.arange(T)).all()
    for label, fx, d, add in [
        ("exact", opp, None, 0),
        ("league", opp, div, outside),
        ("mix", fixtures, None, 0),
        ("mixleague", fixtures, div, outside),
    ]:
        res = impacts(A + add, Z + add, tar, fx, d)
        out = frame(pool, np.column_stack([res, dm]).reshape(-1, T, 3).mean(1))
        out.to_csv(PATH / f"{label}_{pool.key}.csv", index=False)
        rows.append(dict(lg=lg, year=year, kind=label, **ledger(base, 14, fx, d, add)))
    return rows


if __name__ == "__main__":
    train = sys.argv[1] == "train"
    data = []
    for lg, y in (
        [("1qb", 2023), ("1qb", 2024)]
        if train
        else [("1qb", v) for v in range(2023, 2027)]
        + [("sf", 2025), ("sf", 2026), ("premium", 2025)]
    ):
        data.extend(history(lg, y, train))
        print(lg, y, flush=True)
    df = pd.DataFrame(data)
    if train:
        ref = df[df.kind == "projected"][["psd", "gap", "share"]].mean()
        grid = (
            pd.read_csv(PATH / "grid_summary.csv")
            .groupby("weight")[ref.index.tolist()]
            .mean()
        )
        loss = ((grid / ref - 1) ** 2).mean(axis=1)
        print(ref, loss)
        (PATH / "weight").write_text(str(loss.idxmin()))
    else:
        df.to_csv(PATH / "real.csv", index=False)
