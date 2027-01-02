"""Mock year-end roster sensitivity, using backtest_league's roster and scoring helpers."""

import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

FIT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(FIT), str(FIT.parent)]
from maxpf import model, nextseason as ns
from maxpf.sim import Team, Player
from maxpf.lineup import parse_slots


def harness(raw):
    # Same read-only setup as backtest_next_fair. Exclude its top-level simulation.
    path = FIT / "backtest_league.py"
    scope = {"__file__": str(path)}
    saved = sys.argv
    try:
        sys.argv = [str(path), raw, "1"]
        exec(compile(path.read_text().split("rows, slot_rows = [], []")[0], str(path), "exec"), scope)
    finally:
        sys.argv = saved
    return scope


def run(raw, out, reps=10, sims=1000, oracle=0, seed_offset=0):
    h = harness(raw)
    meta, pm, df = h["meta"], h["pm"], h["d"]
    pred = pd.read_parquet(out / "league.parquet").set_index(["season", "player_id"])
    assert pred.index.is_unique
    results = []
    for year in range(2021, 2025):
        rng = np.random.default_rng(11 + year)
        pool = h["build_pool"](year)
        rookies = (
            meta[(meta.rookie_season == year + 1) & meta.position.isin(h["POS"])]
            .dropna(subset=["draft_pick"])
            .sort_values("draft_pick")
            .head(36)
        )
        stats = {}
        for y in (year, year + 1):
            d = df[df.season == y]
            points = dict(zip(zip(d.player_id, d.week), d.pts))
            stats[y, False] = points, dict.fromkeys(points, True)
            premium = d.pts + 0.75 * d.receptions.fillna(0) * (d.position == "TE")
            stats[y, True] = dict(zip(zip(d.player_id, d.week), premium)), stats[y, False][1]
        team = df[df.season == year].groupby("player_id").team.agg(lambda x: x.mode().iat[0]).to_dict()
        M = {pos: pm[year, pos] for pos in h["POS"]}
        for rep in range(reps):
            noisy = pool.assign(value=pool.value * np.exp(rng.normal(0, 0.25, len(pool))))
            r = h["draft"](
                noisy.sort_values(["value", "pid"], ascending=[False, True]).reset_index(drop=True)
            )
            sched = [h["round_robin"](12, range(1, 15), rng) for _ in range(2)]
            for fmt in ("sf", "1qb"):
                bonus = fmt == "sf"
                M["TE"] = pred.loc[year + 1].M_tep.dropna().iloc[0] if bonus else pm[year, "TE"]
                slots = ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "FLEX"]
                h["SLOTS"] = parse_slots(slots + (["FLEX", "SUPER_FLEX"] if fmt == "sf" else []))

                def actual(roster, idx):
                    mx, act = h["team_lineups"](roster, *stats[year + idx, bonus], range(1, 18))
                    return h["actual_outcome"](mx, act, sched[idx])[:2]

                order = np.argsort(actual(r, 0)[1])
                lg = SimpleNamespace(
                    teams=[Team(i, str(i)) for i in range(12)],
                    slots=h["SLOTS"],
                    reg_end=14,
                    playoff_teams=6,
                    sim=SimpleNamespace(playoff_rounds=h["PO"]),
                    M=M,
                    M_now=M,
                )
                ps, alt = [], []
                for x in r.itertuples():
                    pos = x.pos
                    key = (year + 1, x.pid)
                    lost, miss, lv, new = 0.0, None, x.pre, x.pre
                    sd = x.rel
                    if key in pred.index:
                        q = pred.loc[key]
                        lv, new = (
                            (q.mix_td_tep, q.trend_tep)
                            if bonus and q.position == "TE"
                            else (q.mix_td, q.trend)
                        )
                        assert np.isfinite([lv, new]).all()
                        tier = model.tier_of(pos, lv, M[pos])
                        lost = np.clip(q.p0_mix, 0.0, 0.98)
                        share = np.clip(q.g_mix2 / ((1 - lost) * 17), 0.2, 0.995)
                        miss = model.miss_rate_for(pos, tier, share)
                        hist = [(getattr(q, f"p{j}") * q.M, getattr(q, f"g{j}")) for j in (1, 2, 3)]
                        _, sd = model.preseason_level(
                            pos, hist, q.age, M[pos], q.yrs if pd.notna(q.yrs) else 3
                        )
                    else:
                        tier = model.tier_of(pos, lv, M[pos])
                        lost = model.next_season_out(pos, tier, x.age + 1)
                    ps.append(
                        Player(
                            x.pid,
                            x.name,
                            pos,
                            team.get(x.pid, "FA"),
                            x.owner,
                            lv,
                            sd,
                            tier,
                            model.first_game(None, pos, tier)[0],
                            0,
                            lost,
                            miss=miss,
                        )
                    )
                    alt.append(replace(ps[-1], level=new))
                for i, (pid, x) in enumerate(rookies.iterrows()):
                    pos = x.position
                    lv, lost = ns.rookie_level(pos, x.draft_pick, M[pos])
                    tier = model.tier_of(pos, lv, M[pos])
                    ps.append(
                        Player(
                            pid,
                            x.display_name,
                            pos,
                            f"ROOKIE.{i}",
                            order[i % 12],
                            lv,
                            model.params()["rookie"][pos]["rel_sd"],
                            tier,
                            model.first_game(None, pos, tier)[0],
                            0,
                            lost,
                        )
                    )
                    alt.append(ps[-1])
                assert all(replace(a, level=b.level) == b for a, b in zip(ps, alt, strict=True))
                assert len(set(p.pid for p in ps)) == len(ps)
                roster = pd.DataFrame(
                    [(p.pid, p.owner, p.level, p.pos) for p in ps], columns=["pid", "owner", "pre", "pos"]
                )
                truth, slot = actual(roster, 1)

                # Substitute entire weekly paths by source. Keep every player in place for all draws.
                def versions():
                    yield "live", ps
                    yield "trend", alt
                    if oracle:
                        actual_pts = stats[year + 1, bonus][0]
                        fixed = [
                            replace(p, fixed={w: actual_pts.get((p.pid, w), 0.0) for w in range(1, 15)})
                            for p in ps
                        ]
                        group = [
                            (
                                4
                                if p.nfl_team.startswith("ROOKIE.")
                                else 2 if year - meta.at[p.pid, "rookie_season"] < 2 else 1
                            )
                            for p in ps
                        ]
                        for mask in range(1, 8):
                            yield str(mask), [q if mask & g else p for g, p, q in zip(group, ps, fixed)]

                for name, players in versions():
                    rr = ns.simulate_next(lg, players, sims, seed=1000 * year + rep + seed_offset, learn_starters=False)
                    if name == "7":
                        assert np.max(abs(rr.maxpf - truth)) < 0.01
                    lo, hi = np.percentile(rr.maxpf, [10, 90], axis=0)
                    prob = rr.slot_probs()
                    results.append(
                        pd.DataFrame(
                            dict(
                                year=year + 1,
                                rep=rep,
                                fmt=fmt,
                                name=name,
                                team=np.arange(12),
                                error=rr.maxpf.mean(0) - truth,
                                coverage=(truth >= lo) & (truth <= hi),
                                brier=(prob[:, :3].sum(1) - (slot <= 3)) ** 2,
                                log=np.log(np.maximum(prob[np.arange(12), slot - 1], 0.001)),
                            )
                        )
                    )
            print(year, rep, flush=True)
    d = pd.concat(results)
    d.to_parquet(out / f"teams_{oracle}_{seed_offset}.parquet")
    if oracle:
        for fmt, g in d.groupby("fmt"):
            mse = g.assign(sq=g.error**2).groupby("name").sq.mean().rename(index={"live": "0"})
            for bit in (1, 2, 4):
                changes = [
                    ((mse[str(k)] - mse[str(k + bit)]) / mse["0"]) / (3 if k in (0, 7 - bit) else 6)
                    for k in range(8)
                    if not k & bit
                ]
                print(fmt, "whole weekly path share", bit, sum(changes))
    d = d[d.name.isin(["live", "trend"])]
    for fmt, g in d.groupby("fmt"):
        xy = g.assign(sq=g.error**2).groupby(["year", "name"]).sq.mean().unstack().values
        samples = xy[np.random.default_rng(441).integers(4, size=(10000, 4))].mean(1)
        print(fmt, "season delta 95%", np.percentile(np.diff(np.sqrt(samples), axis=1), [2.5, 97.5]))
    for by in [["fmt", "name"], ["fmt", "year", "name"]]:
        print(
            d.assign(rmse=d.error**2)
            .groupby(by)[["rmse", "error", "coverage", "brier", "log"]]
            .mean()
            .assign(rmse=lambda x: np.sqrt(x.rmse))
        )


if __name__ == "__main__":
    run(sys.argv[1], Path(sys.argv[2]), *map(int, sys.argv[3:]))
