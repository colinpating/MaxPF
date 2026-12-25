"""Does losing early-season carries, like Ashton Jeanty in 2026, predict lower prizes than our price assumes?

Replayed prizes (fit/ktc/replay_payout_*.csv) after each back's season, five years at 8%. Seasons still unplayed are
left out year by year, so later horizons rest on fewer backs.

usage: python3 fit/rb_efficiency/role_loss.py WEEKLY_DIR PLAYERS.csv
WEEKLY_DIR holds nflverse stats_player_week_<year>.csv for 2016-2025.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

KTC = Path(__file__).resolve().parents[1] / "ktc"
JEANTY = dict(ppg=16.2, pick=6, age=23.0, tgt=6.0, car=12.8)  # 2026 through Week 15, PPR


def seasons(folder, players):
    rows = []
    for year in range(2016, 2026):
        w = pd.read_csv(folder / f"stats_player_week_{year}.csv", low_memory=False)
        w = w[(w.season_type == "REG") & (w.week <= 15) & (w.position == "RB")].copy()
        w["team_car"] = w.groupby(["team", "week"]).carries.transform("sum")
        g = w.groupby("player_id")
        early, late = (w[m].groupby("player_id") for m in (w.week <= 4, w.week >= 5))
        n = g.week.nunique()
        rows.append(pd.DataFrame(dict(
            g=n, ppg=g.fantasy_points_ppr.mean(), car=g.carries.sum() / n, tgt=g.targets.sum() / n,
            att=g.carries.sum(), ypc=g.rushing_yards.sum() / g.carries.sum(), share=g.carries.sum() / g.team_car.sum(),
            drop=late.carries.sum() / late.team_car.sum() - early.carries.sum() / early.team_car.sum(),
            season=year)).reset_index())
    p = players[["gsis_id", "draft_pick", "rookie_season", "birth_date"]].drop_duplicates("gsis_id")
    d = pd.concat(rows).merge(p, left_on="player_id", right_on="gsis_id", how="left")
    d["pick"] = d.draft_pick.fillna(262)
    d["exp"] = d.season - d.rookie_season + 1
    d["age"] = (pd.to_datetime(d.season.astype(str) + "-12-15") - pd.to_datetime(d.birth_date)).dt.days / 365.25
    return d


def value(d, w=None):
    w = np.ones(len(d)) if w is None else w
    years = [np.average(d[h][d[h].notna()], weights=w[d[h].notna()]) for h in range(1, 6)]
    return round(sum(v / 1.08**i for i, v in enumerate(years)))


if __name__ == "__main__":
    base = seasons(Path(sys.argv[1]), pd.read_csv(sys.argv[2], low_memory=False))
    for lg in ("sf", "1qb"):
        cash = pd.read_csv(KTC / f"replay_payout_{lg}.csv").set_index(["pid", "season"]).cash
        d = base[base.season <= 2024].copy()
        for h in range(1, 6):
            d[h] = [cash.get((i, s + h), 0.0) if s + h <= 2025 else np.nan for i, s in zip(d.player_id, d.season)]
        young = d[(d.age < 25) & (d.g >= 10) & d.ppg.between(14, 19) & (d.pick <= 40)]
        slow = d[(d.age < 25) & (d.g >= 10) & d.ppg.between(13, 19) & (d.ypc < 3.9)]
        near = d[(d.age < 26) & (d.g >= 8)]
        z = (((near.ppg - JEANTY["ppg"]) / 2.5) ** 2 + ((np.log(near.pick) - np.log(JEANTY["pick"])) / 1.3) ** 2
             + ((near.age - JEANTY["age"]) / 1.2) ** 2 + ((near.tgt - JEANTY["tgt"]) / 1.5) ** 2 + ((near.car - JEANTY["car"]) / 4) ** 2)
        full = young[young.season <= 2020]
        total = sum(full[h] / 1.08 ** (h - 1) for h in range(1, 6))
        print(lg, "top-40 picks", len(young), value(young), "| matched on usage", value(near, np.exp(-z / 2).to_numpy()),
              "| under 3.9 a carry", len(slow), value(slow), "| median full career window", round(total.median()), len(full))
        q = d[(d.exp <= 3) & (d.g >= 8) & (d.att >= 60)].dropna(subset=["drop", "age"])
        for h in (1, 2, 3):
            x = q[q[h].notna()]
            X = np.c_[np.ones(len(x)), x.ppg, x.ppg**2 / 20, -np.log(x.pick), x.age, x.g, x.share, x["drop"]]
            b = np.linalg.lstsq(X, x[h], rcond=None)[0]
            e, H = x[h].to_numpy() - X @ b, np.linalg.inv(X.T @ X)
            se = np.sqrt(np.diag(H @ (X.T * e**2) @ X @ H))
            print(f"   year {h}: a 26-point fall in carry share changes prizes by ${-0.26 * b[-1]:.0f} (standard error ${0.26 * se[-1]:.0f}, n {len(x)})")
