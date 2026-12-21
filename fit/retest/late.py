"""Closed-board information and prior opportunities of teammates currently out."""

from nfl import *


def main():
    rs = []
    xs = []
    for lg in T.LG:
        v = panel("later", lg)
        v["old"] = T.book.arr(v, "base") @ T.W * 37
        v["truth"] = (v.paidcash + v.balance) * 37
        v["earned"] = v.paidcash * 37
        ids = (
            pd.read_parquet(T.RAW / "players.parquet")
            .drop_duplicates("gsis_id")
            .set_index("gsis_id")
        )
        v["name"] = v.player_id.map(ids.display_name)
        for t, g in v.groupby("t"):
            path = Path(os.environ["BOOK"]) / f"{lg}-{t+1}-open.pkl"
            if path.exists():
                v.loc[g.index, "close"] = g.player_id.map(
                    pd.read_pickle(path).set_index("player_id").inc
                )
            stats = pd.read_parquet(
                raw / f"stats_player_week_{t}.parquet",
                filters=[("week", "<=", 14), ("season_type", "=", "REG")],
            )
            injury = T.table(
                t, 14, "injuries", ["gsis_id", "week", "team", "report_status"]
            )
            reserve = T.table(
                t, 14, "roster_weekly", ["gsis_id", "week", "team", "status"]
            )
            out = pd.concat(
                [
                    injury[
                        injury.report_status.isin(["Out", "Doubtful"])
                        & injury.week.ge(13)
                    ],
                    reserve[
                        reserve.status.isin(["RES", "PUP", "RSR"]) & reserve.week.eq(14)
                    ],
                ]
            )
            stats["oppg"] = stats.targets + stats.carries
            d = (
                stats.sort_values("week")
                .groupby(["team", "position", "player_id"])
                .agg(work=("oppg", "mean"), gp=("week", "size"), last=("week", "max"))
                .reset_index()
            )
            d["absent"] = pd.MultiIndex.from_frame(d[["team", "player_id"]]).isin(
                pd.MultiIndex.from_frame(out[["team", "gsis_id"]])
            )
            pool = d[d.absent].groupby(["team", "position"]).work.sum()
            active = (
                d[~d.absent]
                .sort_values("last")
                .drop_duplicates("player_id", keep="last")
                .copy()
            )
            active["extra"] = (
                active.work
                / active.groupby(["team", "position"])
                .work.transform("sum")
                .clip(lower=1)
                * pool.reindex(pd.MultiIndex.from_frame(active[["team", "position"]]))
                .fillna(0)
                .values
            )
            v.loc[g.index, "extra"] = g.player_id.map(
                active.set_index("player_id").extra
            )
        for k in ["vacated", "offseason"]:
            m = (
                (v.extra.gt(0) & v.pos.isin(["RB", "WR", "TE"]))
                if k == "vacated"
                else v.close.notna()
            )
            for step in ([0.05, 0.1, 0.2] if k == "vacated" else [0.25, 0.5, 1]):
                x = (
                    v.extra.clip(0, 15) / 15 * (v.old + 37)
                    if k == "vacated"
                    else v.close - v.old
                )
                v["new"] = v.old + step * x.where(m, 0)
                a = paired(v[m], v)
                rs.append(review(a, k, lg, step))
                if step == (0.1 if k == "vacated" else 1):
                    xs.append(a.assign(id=k, lg=lg))
    save(rs, xs, D, "late")


if __name__ == "__main__":
    main()
