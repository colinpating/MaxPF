"""Reopen same archived decisions and settle only on completed payments and a common model close."""

from score import D, paired, review, save, np, pd
import os, sys
from pathlib import Path
from nfl import panel, T

BOOK = Path(os.environ["BOOK"])
L = Path(os.environ["L"])
ROOT = Path(os.environ["POSDIR"])
DP = Path(os.environ["DP"])
cols = ["v" + str(i) for i in range(5)]


def run(lg, tight=False):
    market = pd.read_parquet(DP / f"published-{lg}.parquet")
    market = market[
        (market.kind == "published") & market.use & ~market.pick & (market.price > 0)
    ]
    ids = (
        pd.read_parquet(T.RAW / "players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    terminal = pd.read_parquet(
        Path(os.environ["T"]) / "week-17.parquet",
        filters=[("lg", "=", lg), ("t", "=", 2025)],
    )
    assert terminal.closed.all()
    mark = terminal.set_index("player_id")[cols] @ T.W * 37
    q = {}
    stamp = {}
    for y in range(2021 if lg == "sf" else 2019, 2026):
        w = 16 if y <= 2021 else 17
        z = pd.read_pickle(BOOK / f"{lg}-{y}-open.pkl").set_index("player_id")
        full = pd.read_parquet(
            ROOT / ("100" if lg == "sf" else "50") / f"base-{w}-{y-1}.parquet"
        ).set_index("player_id")
        q[y] = z.inc.combine_first(full[cols] @ T.W * 37)
        stamp[y] = market.loc[
            (market.date.dt.year == y) & (market.date.dt.month == 8), "date"
        ].max()
    grouped = {}
    for k, h in dict(
        older="H3",
        disagree="H1",
        lag="H2",
        hype="A",
        prime="prime",
        lateTE="C",
        lateQB="D" if lg == "sf" else "QB",
        cheap="E",
        depthWR="depth",
        swap="swap",
        posWR="WR",
        posRB="RB",
        posQB="QB",
        posTE="TE",
    ).items():
        ratio = "1.025" if tight else "1.05"
        x = pd.read_parquet(L / f"{lg}-{h}-{ratio}.parquet")
        x = x[x.paida.notna() & x.paidb.notna()].copy()
        if k == "lateQB" and lg == "1qb":
            age = (
                x.year
                - pd.to_datetime(x.a.map(ids.birth_date), errors="coerce").dt.year
            )
            x = x[age >= 30]
        for side in "ab":
            x["base" + side] = [q[y].get(i, np.nan) for y, i in zip(x.year, x[side])]
            x["cash" + side] = x["paid" + side] + x[side].map(mark).fillna(
                0
            ) * 1.08 ** (
                -(pd.Timestamp("2026-08-28") - x.year.map(stamp)).dt.days / 365.25
            )
        x = x.dropna(subset=["basea", "baseb"])
        grouped[k] = x
    rr = []
    ex = []
    for step in ([0.1] if tight else [0.05, 0.1, 0.2]):
        for k, x in grouped.items():
            a = x.copy()
            if k == "disagree":
                # Compare paying market with a bid tilted toward the model. Measure incremental
                # value of sharpening that disagreement beyond the incumbent independently.
                delta = a.basea - a.costa
                other = a.baseb - a.costb
            else:
                delta = a.costa * (-1 if k in ("hype", "depthWR", "posWR") else 1)
                other = 0
            a["new"] = np.maximum(0, a.basea + step * delta)
            diff = a.basea - a.baseb
            post = a.new - np.maximum(0, a.baseb + step * other)
            flip = (np.sign(post) - np.sign(diff)) / 2
            a["flips"] = flip.ne(0).astype(int)
            a["gain"] = flip * (a.casha - a.cashb)
            a["paid"] = flip * (a.paida - a.paidb)
            a["pairs"] = 1
            a = (
                a.groupby(["year", "a"], as_index=False)
                .agg(
                    old=("basea", "mean"),
                    truth=("casha", "mean"),
                    earned=("paida", "mean"),
                    new=("new", "mean"),
                    gain=("gain", "mean"),
                    paid=("paid", "mean"),
                    flips=("flips", "sum"),
                    pairs=("pairs", "sum"),
                )
                .rename(columns={"year": "t", "a": "player_id"})
            )
            a["name"] = a.player_id.map(ids.display_name)
            rr.append(review(a, k, lg, step))
            if step == 0.1:
                ex.append(a.assign(id=k, lg=lg))
    if tight:
        return rr, ex
    # Extra Week 14 hypotheses have no original August book. Match the NFL peer set.
    v = panel("later", lg)
    v = v[v.kind.ne("pick") & v.t.ge(2020 if lg == "sf" else 2019)].copy()
    v["old"] = T.book.arr(v, "base") @ T.W * 37
    v["truth"] = (v.paidcash + v.balance) * 37
    v["earned"] = v.paidcash * 37
    v["name"] = v.player_id.map(ids.display_name)
    sch = pd.read_parquet(
        T.RAW / "sched.parquet",
        filters=[("game_type", "=", "REG"), ("week", "=", 14)],
        columns=["season", "gameday"],
    )
    for y, b in v.groupby("t"):
        end = pd.Timestamp(sch.loc[sch.season == y, "gameday"].max())
        for key, delta in [("market", 0), ("before", 28)]:
            r = market[(market.date <= end - pd.Timedelta(days=delta)) & market.ok]
            z = r[r.date == r.date.max()].drop_duplicates("id").set_index("id")
            px = b.player_id.map(z.price)
            v.loc[b.index, key] = px * b.old[px.notna()].sum() / px.sum()
    v = v.dropna(subset=["market"])
    gap = v.market - v.old
    for k, (mask, signal) in dict(
        crowd=(v.market.gt(0), gap),
        investment=(
            v.pos.eq("RB") & v.exp.between(0, 1),
            v.market * np.log(100 / v.pick.clip(1, 300)).clip(-1, 1),
        ),
        momentum=(v.before.notna(), (v.before - v.market).clip(-v.market, v.market)),
        injbuy=(v.absence & gap.lt(0), -gap),
        hype2=(v.exp.eq(1) & gap.lt(0), -gap),
    ).items():
        for step in [0.05, 0.1, 0.2]:
            v["new"] = (v.old + step * signal.where(mask, 0)).clip(lower=0)
            a = paired(v[mask], v)
            rr.append(review(a, k, lg, step))
            if step == 0.1:
                ex.append(a.assign(id=k, lg=lg))
    return rr, ex


if __name__ == "__main__":
    tight = "--tight" in sys.argv
    r = []
    e = []
    for lg in T.LG:
        x, y = run(lg, tight)
        r += x
        e += y
    save(r, e, D, "tight" if tight else "markets")
