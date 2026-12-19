"""Extend matched payout replays. Keep pools and cash outcomes outside the repository."""

import inspect
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd

FIT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(FIT), str(FIT / "active"), str(FIT.parent)]
from history import weekly, seasons, pool_means
from maxpf import model
from pre import RAW, S, O, POS, ranks
from sf_gap import Format, deal
from sim import solve
from colin import calendar, ancillary

out = Path(os.environ["OUT"])
mapping = {
    "BLT": "BAL",
    "HST": "HOU",
    "ARZ": "ARI",
    "SL": "STL",
    "CLV": "CLE",
    "LA": "STL",
    "LAC": "SD",
    "LV": "OAK",
}


def pseudo(y, stats, draft):
    old = stats[stats.season.eq(y - 1)].drop_duplicates("player_id", keep="last")
    known = old[["player_id", "position", "team"]].rename(
        columns={"player_id": "gsis_id"}
    )
    named = pd.concat([known, draft.loc[draft.season == y, known.columns]]).dropna()
    obs = stats[stats.season.eq(y)]
    frames = []
    for w in range(1, 17):
        past = obs[obs.week < w].rename(columns={"player_id": "gsis_id"})
        rows = pd.concat([named, past[named.columns]]).drop_duplicates(
            "gsis_id", keep="last"
        )
        rows["status"] = np.where(
            (w <= 3) | rows.gsis_id.isin(past[past.week >= w - 3].gsis_id), "ACT", "RES"
        )
        frames.append(rows.assign(week=w))
    return pd.concat(frames)


def build():
    sched = pd.read_parquet(RAW / "sched.parquet")
    meta = (
        pd.read_parquet(RAW / "players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    meta["birth_date"] = pd.to_datetime(meta.birth_date, errors="coerce")
    draft = pd.read_csv(sys.argv[1], low_memory=False)
    raw = weekly(RAW, 1999, 2014)
    ns = dict(ranks.__globals__)
    exec(
        inspect.getsource(ranks).replace(
            'inj = pd.read_parquet(RAW / f"injuries_{y}.parquet")',
            'inj = pd.read_parquet(RAW / f"injuries_{y}.parquet") if y>=2009 else pd.DataFrame(columns=["week","report_status","gsis_id"])',
        ),
        ns,
    )
    for lg in ["sf", "1qb"]:
        d = raw.copy()
        if lg == "sf":
            for k in ["pts", "xpts"]:
                d[k] += 0.5 * d.receptions.fillna(0) * d.position.eq("TE")
        ts = seasons(d)
        a = dict(
            model=model,
            S_IDX=ts.set_index(["player_id", "season"]),
            pm=pool_means(ts),
            meta=meta,
            d=d,
        )
        for y in range(2014, 2001, -1):
            file = S / f"{lg}{y}.npz"
            if file.exists():
                continue
            g = d[d.season.eq(y) & d.week.le(16)]
            r = (
                pd.read_parquet(RAW / f"roster_weekly_{y}.parquet")
                if y >= 2008
                else pseudo(y, d, draft)
            )
            r = r[r.position.isin(POS) & r.gsis_id.notna()].copy()
            r["team"] = r.team.replace(mapping)
            name = dict(zip(r.gsis_id, r.position))
            name.update(dict(zip(g.player_id, g.position)))
            pid = np.array(sorted(name))
            pos = np.array([name[x] for x in pid])
            pre, exp, mask = ns["ranks"](
                a, y, r, pid, pos, sched[sched.season.eq(y) & sched.game_type.eq("REG")]
            )
            rawpts = np.zeros_like(exp)
            games = np.zeros_like(exp, dtype=bool)
            ix = (g.week - 1, pd.Index(pid).get_indexer(g.player_id))
            rawpts[ix] = g.pts.fillna(0)
            games[ix] = True
            assert np.isfinite(pre).all() and np.isfinite(exp).all()
            np.savez(
                O / file.name,
                pid=pid,
                pos=pos,
                exp=exp,
                pre=pre,
                draft=mask,
                loc=np.arange(len(pid)),
            )
            np.savez(
                file,
                pid=pid,
                pos=pos,
                pre=pre,
                exp=exp,
                raw=rawpts,
                pts=rawpts.clip(0),
                games=games,
            )
            print(lg, y, mask.sum(), (exp > 0).sum(), flush=True)


class Rebalanced(Format):
    def claims(self, own, seed, bids):
        return deal(self.template_pool, seed, "move:0.2:0.4")


def run():
    for y in range(2014, 2001, -1):
        for lg in ["sf", "1qb"]:
            file = out / f"{lg}{y}.csv"
            if file.exists():
                continue
            if lg == "sf":
                p = Rebalanced(lg, y)
                p.template_pool = Format(lg, y)
                p.template_pool.prep()
            else:
                p = Format(lg, y)
                calendar(p)
                p.kd = ancillary(2015 + y % 5, 16)
            result = solve(p, file, 50173 + y * 251, 0.1, 0.3, 240)
            print(y, lg, len(result), result.cash.mean(), flush=True)


if __name__ == "__main__":
    build()
    run()
