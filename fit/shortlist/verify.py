"""Focused sign and exposure checks, run with the original read-only caches."""

import numpy as np
import pandas as pd

import displaced
import medical
from medical import T


def scheduled(t):
    # Count at most once per scheduled team week, treating unknown teams conservatively.
    w = 14
    schedule = pd.read_parquet(
        T.RAW / "sched.parquet",
        columns=["home_team", "away_team", "week"],
        filters=[("season", "=", t), ("game_type", "=", "REG"), ("week", "<=", w)],
    )
    teams = schedule.melt(id_vars="week", value_name="team")[["team", "week"]]
    h = T.table(t, w, "injuries", ["gsis_id", "week", "team", "report_status"])
    r = T.table(t, w, "roster_weekly", ["gsis_id", "week", "team", "status"])
    a = pd.read_parquet(
        T.RAW / f"stats_player_week_{t}.parquet",
        columns=["player_id", "week"],
        filters=[("season_type", "=", "REG"), ("week", "<=", w)],
    )
    lost = pd.concat(
        [
            h[h.report_status.isin(["Out", "Doubtful"])],
            r[r.status.isin(["RES", "RSR", "PUP"])],
        ]
    )
    lost = lost.merge(teams).drop_duplicates(["gsis_id", "week"])
    absent = ~pd.MultiIndex.from_frame(lost[["gsis_id", "week"]]).isin(
        pd.MultiIndex.from_frame(a)
    )
    return lost[absent].groupby("gsis_id").size()


def check_credit():
    spec = ("role", 1, 8, 1 / 32)
    d = pd.DataFrame(
        dict(
            pos=["RB"] * 7 + ["TE"],
            age=[24] * 6 + [29, 24],
            g=[5] * 5 + [0, 5, 5],
            prev=[13] * 4 + [0, 13, 13, 13],
            lost=[0, 1, 2, 3, 3, 3, 3, 3],
        )
    )
    plus = medical.doses(d, np.full(len(d), 200), [spec])[0]
    assert plus[0] == 0 and (np.diff(plus[:4]) > 0).all() and (plus[4:] == 0).all()
    assert not T.mask(d.assign(ns=0, absence=False, kind="young"), "return").any()
    for lg in T.LG:
        v = medical.panel("later", lg)
        before = v.lost.copy()
        for t, g in v.groupby("t"):
            v.loc[g.index, "lost"] = g.player_id.map(scheduled(int(t))).fillna(0)
        assert (v.lost <= before).all()
        d, z = medical.calc(v, [spec])
        mask = d.pos.eq("RB").values
        result = T.book.combine(T.decisions(d, v, z, check=True))
        sc = medical.score(d, result, 0, mask)
        rows = d[mask][["t", "player_id"]].copy()
        rows["gain"] = result[0][mask, 0]
        means = rows.groupby("t").gain.mean()
        print("Base gains", lg, means.round(4).to_dict())
        print(
            "Leave one base out", lg, ((means.sum() - means) / (len(means) - 1)).min()
        )
        deleted = [
            rows[rows.player_id != i].groupby("t").gain.mean().mean()
            for i in rows.player_id.unique()
        ]
        print("Leave one anchor out", lg, min(deleted), max(deleted))
        main = pd.read_csv(medical.D / "medical.csv")
        ref = main.query("lg==@lg and test=='lifetime' and scope=='RB'").iloc[0]
        assert abs(sc["gain"] - ref.gain) < 1e-6 and sc["flips"] == ref.flips
        print(
            "scheduled only",
            lg,
            sc["gain"],
            sc["base_gain_lo"],
            sc["base_gain_hi"],
            sc["flips"],
        )


def check_price():
    p = displaced.p
    for lg in p.LG:
        d = p.data(lg, 2025)
        a = p.annual(p.panel(lg, 2024), lg, d)
        d = d[d.season.le(2020)]
        rates = p.measurement(d, "cash")
        changes = []
        for t in range(2021, 2025):
            x = a[a.t.lt(2021) | a.t.eq(t)].copy()

            def quote():
                te, z = p.adjust(
                    x, d, t, rates, [("marginal", "all", 500, 0.125)], True
                )
                w = (te.factor * (1 - te.weight)).to_numpy()
                f = te.nfl.to_numpy()
                return w * f + z[:, 0] * displaced.soften(f, 10)

            old = quote()
            x.loc[x.t.eq(t), "nfl"] += 1
            changes.extend(quote() - old)
        print("one dollar NFL increase", lg, len(changes), min(changes))
        assert min(changes) >= -1e-8


if __name__ == "__main__":
    check_price()
    check_credit()
