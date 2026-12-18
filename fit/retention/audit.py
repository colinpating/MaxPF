"""Diagnostics only. The first regular week is never a feature or a filter for scores."""

import pandas as pd
import numpy as np
from score import trade, metrics
from moves import R, RAW, NORMAL
from evaluate import interval


def teams():
    a = pd.read_parquet(R / "aug.parquet")
    a = a[a.h == 1]
    rows = []
    for y in range(2017, 2026):
        r = pd.read_parquet(
            RAW / f"roster_weekly_{y}.parquet", columns=["gsis_id", "game_type", "week", "team"]
        )
        r = r[(r.game_type == "REG") & (r.week == 1)].dropna().drop_duplicates(["gsis_id", "team"])
        r = r[~r.gsis_id.duplicated(False)]
        f = a[a.t == y - 1]
        z = f.merge(
            r[["gsis_id", "team"]].rename(columns={"team": "observed"}),
            left_on="player_id",
            right_on="gsis_id",
            validate="1:1",
        )
        week = z.observed.replace(NORMAL)
        rows.append(
            dict(
                year=y,
                eligible=len(f),
                rostered=len(z),
                changed=(z.old_team != week).sum(),
                flagged=z.move.sum(),
                correct=((z.move == 1) & (z.team == week)).sum(),
                agreement=(z.team == week).mean(),
            )
        )
    return pd.DataFrame(rows)


def comparison(x, base, arm):
    e = x[[base, arm]].to_numpy() - x.truth.to_numpy()[:, None]
    w = np.ones((len(e), 1))
    d = np.diff(np.sqrt((e**2).mean(0)))[0]
    results = dict(delta=d)
    for block in ["t", "player_id"]:
        lo, hi = interval(x, e, w, block)[:, 1]
        results.update({block + "_lo": lo, block + "_hi": hi})
    return results


def attribution():
    panel = pd.read_parquet(R / "paired.parquet")
    arms = "live season_end news matched_news aug_games aug_rate update".split()
    for era, b in [("early", panel[panel.t <= 2020]), ("late", panel[panel.t >= 2021])]:
        for lg, z in b.groupby("league"):
            for name, x in [("PAR", z[z.h == 1]), ("trade", trade(z, arms))]:
                out = dict(era=era, league=lg, metric=name)
                mse = x[arms].sub(x.truth, axis=0).pow(2).mean()
                net = mse.live - mse["update"]
                gp = (mse.live - mse.aug_games + mse.aug_rate - mse["update"]) / 2
                rate = (mse.live - mse.aug_rate + mse.aug_games - mse["update"]) / 2
                assert np.isclose(gp + rate, net)
                for arm in ["live", "season_end", "news", "matched_news"]:
                    yield dict(
                        **out, base=arm, **comparison(x, arm, "update"), total_net=net, games=gp, rate=rate
                    )


def incumbents():
    # A diagnostic subset chosen after scoring. Never used for selection.
    panel = pd.read_parquet(R / "paired.parquet")
    b = panel[(panel.week_load >= 0.5) & panel.pos.isin(["QB", "RB"])]
    arms = ["live", "week_role", "season_end", "news", "role"]
    t = pd.concat(metrics(b, arms, "incumbent"))
    return t[(t.base == 0) & t.pos.ne("all") & t.metric.isin(["PAR", "games", "trade"])]


if __name__ == "__main__":
    incumbents().to_csv(R / "incumbents.csv", index=False)
    teams().to_csv(R / "teams.csv", index=False)
    pd.DataFrame(attribution()).to_csv(R / "attribution.csv", index=False)
