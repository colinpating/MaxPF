"""Continuity checks on the original two RB doses, and a terminal news-only recalibration."""

from football import T, X, pd, np, os, Path, run, write, arr
from markets import archive, brentq


def carry(b):
    # A forecast update should have zero projection on the earlier quote.
    # Preserve cost and Cov(revised,old) = Var(old), leaving the news variance free.
    x = b.old.to_numpy()
    y = b.close.to_numpy().clip(0)

    def scale(p):
        q = y**p
        return q * (x.sum() / q.sum())

    power = brentq(lambda p: (scale(p) - x) @ x, 0.1, 4)
    new = scale(power)
    np.testing.assert_allclose([new.sum(), new @ x], [x.sum(), x @ x])
    return new


def update(lg):
    v = pd.read_pickle(X / f"football-{lg}.pkl")
    for t, g in v.groupby("t"):
        path = archive.BOOK / f"{lg}-{t+1}-open.pkl"
        if path.exists():
            v.loc[g.index, "close"] = g.player_id.map(
                pd.read_pickle(path).set_index("player_id").inc
            )
    m = v.close.notna()
    v["new"] = v.old
    for _, g in v[m].groupby("t"):
        v.loc[g.index, "new"] = carry(g)
    yield run("news", lg, v, m, check=False)
    sm = pd.read_parquet(Path(os.environ["SM"]) / f"dated-{lg}.parquet")
    sm = sm[sm.t.between(2020, 2024) & sm.w.eq(np.where(sm.t.eq(2020), 15, 16))]
    w = v.merge(
        sm[["t", "player_id", "full"]],
        how="left",
        on=["player_id", "t"],
        validate="1:1",
    )
    ok = w.close.notna() & w.full.notna()
    w["old"] = w.full.fillna(w.old)
    w["new"] = w.old
    for _, g in w[ok].groupby("t"):
        w.loc[g.index, "new"] = carry(g)
    yield run("news54", lg, w, ok, check=False)


def rb_changes(v):
    # The last 4 games played still have opportunity, measured vs same-team RBs.
    snap = pd.Series(0.0, index=v.index)
    for t, g in v.groupby("t"):
        s = pd.read_parquet(
            T.RAW / f"stats_player_week_{t}.parquet",
            filters=[
                ("season_type", "=", "REG"),
                ("week", "<=", 14),
                ("position", "=", "RB"),
            ],
        )
        s["use"] = s.carries + s.targets
        s["room"] = s.groupby(["team", "week"]).use.transform("sum")
        last = (
            s.sort_values("week")
            .groupby("player_id")
            .tail(4)
            .groupby("player_id")[["use", "room"]]
            .sum()
        )
        snap.loc[g.index] = g.player_id.map(last.use / last.room.clip(lower=1)).fillna(
            0
        )
    rb = v.pos.eq("RB") & v.kind.ne("pick")
    med = T.mask(v, "return") & rb
    cap = rb & v.exp.le(2)
    lost = np.minimum(v.lost, (14 - v.g).clip(lower=0))
    credit = (
        (v.old + 37)
        / 32
        * (v.g / 8).clip(0, 1)
        * (v.prev / 13).clip(0, 1)
        * ((29 - v.age) / 5).clip(0, 1)
        * lost
        / (8 + lost + v.g)
    )
    # Full benefit at 50% of the room. Credit dies with the backfield role.
    v["roleRB"] = (credit * (2 * snap).clip(0, 1)).where(med, 0)
    # Fade through year three by elapsed time. Good late picks can earn their way out earlier.
    age = (v.exp + 14 / 18).clip(lower=0)
    fade = (3 - age).clip(0, 1)
    prior = (v.old + 37) * np.log(105 / v.pick.clip(1, 300)) / 128
    pace = (v.career / 32).clip(0, 1)
    v["fadeRB"] = (
        np.maximum(-v.old, prior)
        * fade
        * np.where(prior < 0, 1 - pace * (2 * snap).clip(0, 1), 1)
    ).where(cap, 0)
    return med, cap


def tests(lg):
    v = pd.read_pickle(X / f"football-{lg}.pkl")
    med, cap = rb_changes(v)
    for key, mask in [("roleRB", med), ("fadeRB", cap)]:
        yield run(key, lg, v.assign(new=v.old + v[key]), mask, check=False)
    keys = ["t", "player_id"]
    line = pd.read_pickle(X / f"line-{lg}.pkl")
    w = v.merge(line[keys + ["A03", "A60"]], validate="1:1", on=keys)
    annual = arr(w, "base") * 37
    tail = np.clip(annual[:, 4] / (annual[:, 0] + 40), 0, 1) * w.A42
    active = w.A03 + w.roleRB + w.fadeRB
    for label, x in [
        ("joint", active),
        ("pair", w.A03 + w.fadeRB),
        ("plusTail", active + tail),
        ("plusWeekly", active + w.A60),
    ]:
        yield run(
            label,
            lg,
            w.assign(new=(w.old + x).clip(lower=0)),
            w.kind.ne("pick"),
            check=False,
        )


if __name__ == "__main__":
    write([r for lg in T.LG for f in [update, tests] for r in f(lg)], "checks")
