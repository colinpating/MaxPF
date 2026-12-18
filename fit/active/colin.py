"""Price the two live formats with the allocation trained on other leagues."""

import json
import sys

import numpy as np
import pandas as pd
from panel import cached, weekdata
from pre import RAW, S
from sim import Format, O, replay, solve

# isort: split
from maxpf.scoring import league_points


def ancillary(y, w):
    rules = json.loads((S / "api/1qb2025_config.json").read_text())["scoring_settings"]
    if y >= 2020:
        d = pd.read_csv(
            S / "sleeper_projections.csv.gz", dtype={"player_id": str}, low_memory=False
        )
        d = d[(d.season == y) & d.position.isin(["K", "DEF"]) & d.pts_half_ppr.gt(0)]
    else:
        r = pd.read_parquet(RAW / f"roster_weekly_{y}.parquet")
        sched = pd.read_parquet(RAW / "sched.parquet")
        sched = sched[(sched.game_type == "REG") & (sched.season == y)]
        _, ids = weekdata(y)
        reverse = {k: v for v, k in ids.items()}
    scores = []
    prior = {}
    for j in range(1, w + 1):
        st = cached(f"stats/nfl/regular/{y}/{j}")
        side = []
        for pos in ["K", "DEF"]:
            if y >= 2020:
                pool = (
                    d[(d.week == j) & (d.position == pos)]
                    .nlargest(12, "pts_half_ppr")
                    .player_id.tolist()
                )
            else:
                # Schedule and earlier results only. Opening-week ties random.
                teams = set(
                    sched[sched.week.eq(j)][["home_team", "away_team"]].values.flatten()
                )
                if pos == "DEF":
                    group = [
                        {"STL": "LA", "OAK": "OAK", "SD": "SD"}.get(t, t)
                        for t in sorted(teams)
                    ]
                else:
                    group = []
                    for a in r[(r.position == "K") & (r.week == j)].itertuples():
                        team = {
                            "ARZ": "ARI",
                            "HST": "HOU",
                            "BLT": "BAL",
                            "CLV": "CLE",
                            "SL": "STL",
                        }.get(a.team, a.team)
                        if team in teams and (y == 2015 or a.status == "ACT"):
                            k = (
                                reverse.get(a.gsis_id)
                                if pd.isna(a.sleeper_id)
                                else str(a.sleeper_id).split(".")[0]
                            )
                            if k:
                                group.append(k)
                rng = np.random.default_rng(y * 100 + j)
                pool = sorted(set(group))
                rng.shuffle(pool)
                pool.sort(key=lambda k: prior.get(k, 0), reverse=True)
                for k in pool:
                    prior[k] = 0.55 * prior.get(k, 0) + league_points(st.get(k), rules)
                pool = pool[:12]
            assert len(set(pool)) == 12
            side.append([league_points(st.get(k), rules) for k in pool])
        scores.append(side)
    return np.array(scores)


def calendar(p):
    # Reassign the observed divisional schedule within the two divisions.
    def read(s):
        return json.loads((S / f"api/1qb2025_{s}.json").read_text())

    records = sorted(read("rosters"), key=lambda x: x["id"])
    p.div = np.array([r["stats"]["division"] for r in records], "i")
    opp = []
    for j in range(p.reg):
        week = sorted(read("matchups_" + str(j + 1)), key=lambda x: x["roster_id"])
        opp.append(
            [
                next(
                    t
                    for t, b in enumerate(week)
                    if t != u and b["matchup_id"] == a["matchup_id"]
                )
                for u, a in enumerate(week)
            ]
        )
    p.template = np.array(opp, "i")


def run(lg, offset=0, draws=150):
    cfg = json.loads((O / "tune.json").read_text())
    data = []
    for y in range(2015, 2026):
        p = Format(lg, y)
        if lg == "1qb":
            calendar(p)
            p.kd = ancillary(y, p.W)
        result = solve(
            p,
            O / f"{lg}-{offset}-{y}.csv",
            50173 + y * 251 + offset,
            cfg["rho"],
            cfg["bids"][lg],
            draws,
        )
        print(lg, y, result.cash.mean(), flush=True)
        data.append(result)
    a = pd.concat(data, ignore_index=True)
    assert len(a) == 6318
    mode = "base" if not offset else str(offset)
    a.to_csv(O / f"{lg}_{mode}.csv", index=False)
    d = replay.fit(a, "payout")
    print(lg, d, replay.fit(a, "first"), flush=True)
    if not offset:
        (O / f"{lg}.json").write_text(json.dumps(d))


if __name__ == "__main__":
    run(sys.argv[1], *map(int, sys.argv[2:]))
