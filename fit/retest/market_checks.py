"""Post-hoc counterexamples, including unchanged prices for anyone missing a board."""

from market import DP, T, Path, review, pd, np, paired, D
from nfl import load, features


def check(lg, feat):
    v = load(lg, feat)
    market = pd.read_parquet(DP / f"published-{lg}.parquet")
    market = market[
        (market.kind == "published")
        & market.use
        & ~market.pick
        & (market.price > 0)
        & market.ok
    ]
    sch = pd.read_parquet(
        T.RAW / "sched.parquet",
        filters=[("game_type", "=", "REG"), ("week", "=", 14)],
        columns=["season", "gameday"],
    )
    v = v[v.t.ge(2020 if lg == "sf" else 2019)].copy()
    for y, b in v.groupby("t"):
        end = pd.Timestamp(sch.loc[sch.season == y, "gameday"].max())
        for key, delta in [("market", 0), ("before", 28)]:
            r = market[market.date <= end - pd.Timedelta(days=delta)]
            z = r[r.date == r.date.max()].drop_duplicates("id").set_index("id")
            px = b.player_id.map(z.price)
            v.loc[b.index, key] = px * b.old[px.notna()].sum() / px.sum()
            v.loc[b.index, key + "age"] = (end - z.date.iloc[0]).days
    g = v.market - v.old
    tier = (
        v.loc[v.pos.eq("QB")].groupby("t").market.rank(method="first", ascending=False)
    )
    hot = (v["last"] - v["first"]).clip(-10, 10) / 10
    ok = v.market.notna() & v.kind.ne("pick")
    alternatives = [
        ("crowd", "allPeers", ok, g),
        ("crowd", "staleBoard", ok & v.before.notna(), v.before - v.old),
        ("posQB", "marketQB2", ok & tier.reindex(v.index).between(13, 24), v.market),
        (
            "investment",
            "earlyRole",
            ok & v.pos.eq("RB") & v.exp.le(1) & v.work.ge(8),
            v.market * np.log(100 / v.pick.clip(1, 300)).clip(-1, 1),
        ),
        (
            "momentum",
            "scoreReversal",
            ok & hot.notna() & v.nstat.ge(6),
            -v.market * hot,
        ),
        (
            "momentum",
            "priceAndScore",
            ok & hot.notna() & v.nstat.ge(6) & ((v.market - v.before) * hot > 0),
            -v.market * hot,
        ),
        (
            "injbuy",
            "documented",
            ok & v.absence & (g < 0) & v.lost.gt(0) & v.prev.ge(3),
            -g,
        ),
    ]
    for k, rule, m, delta in alternatives:
        v["new"] = (v.old + 0.1 * delta.where(m, 0)).clip(lower=0)
        r = review(paired(v[m], v), k, lg, rule)
        r["stalenessDays"] = v.loc[m, "marketage"].max()
        yield r


if __name__ == "__main__":
    c = features()
    pd.DataFrame([r for lg in T.LG for r in check(lg, c)]).to_csv(
        D / "market_checks.csv", index=False, float_format="%.6f"
    )
