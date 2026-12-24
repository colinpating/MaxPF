"""Fixed-book factorial replay. Inputs and their generating branches in RESULTS.md."""

from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import pandas as pd
from fit.rb_efficiency.scoring import price, DW, SEED

OUT = Path(__file__).resolve().parent
KEY = ["t", "player_id"]
ARMS = "ECDS"


def capital(v, share, week):
    prior = (v.old + 37) * np.log(105 / v.pick.clip(1, 300)) / 128
    fade = (3 - v.exp - week / 18).clip(0, 1)
    return (
        np.maximum(-v.old, prior)
        * fade
        * np.where(
            prior < 0, 1 - (v.career / 32).clip(0, 1) * (2 * share).clip(0, 1), 1
        )
    ).where(v.pos.eq("RB") & v.kind.ne("pick") & v.exp.le(2), 0)


def room(s):
    s = s[(s.position == "RB") & (s.season_type == "REG")].copy()
    s["use"] = s.carries + s.targets
    s["room"] = s.groupby(["team", "week"]).use.transform("sum")
    last = (
        s.sort_values("week")
        .groupby("player_id")
        .tail(4)
        .groupby("player_id")[["use", "room"]]
        .sum()
    )
    return last.use / last.room.clip(lower=1)


def inputs(lg, arm="selected"):
    from fit.ev.situation import TMP
    import os

    with TemporaryDirectory() as out:
        v = price(lg, pd.read_parquet(TMP / (arm + ".parquet")), Path(out))
    v["E"] = v["shift"]
    v["endE"] = 2 * (v.blend - v.earned - v.balance * 37)
    snap = pd.Series(0.0, index=v.index)
    for t, g in v.groupby("t"):
        s = pd.read_parquet(
            Path(os.environ["RAW"]) / f"stats_player_week_{t}.parquet",
            filters=[("week", "<=", 14)],
        )
        snap.loc[g.index] = g.player_id.map(room(s)).fillna(0)
    v["C"] = capital(v, snap, 14)
    d = pd.read_pickle(DW / f"ten/line-{lg}.pkl")
    v = v.merge(
        d[KEY + ["old", "A03"]].rename(columns={"old": "check", "A03": "D"}),
        on=KEY,
        how="left",
        validate="1:1",
    )
    assert (v.check.notna() == (v.t >= 2021)).all()
    np.testing.assert_allclose(v.check.dropna(), v.loc[v.t >= 2021, "old"])
    s = DW / "inseason/smooth4"
    smooth = pd.read_parquet(s / f"dated-{lg}.parquet").query("w==14")
    smooth["S"] = smooth.full - smooth.live
    v = v.merge(smooth[KEY + ["S"]], on=KEY, how="left", validate="1:1")
    assert v.loc[(v.t >= 2020) & v.kind.ne("pick") & v.S.isna(), "g"].eq(0).all()
    close = pd.read_pickle(DW / f"scoring/deltas-{lg}.pkl")
    end = (
        pd.read_parquet(s / f"move-{lg}-17.parquet")
        .query("t==2025")
        .set_index("player_id")
    )
    for tag, delta in [
        ("C", close.R14),
        ("D", close.R03),
        ("S", end.fullend - end.liveend),
    ]:
        v["end" + tag] = v.pid.map(delta).fillna(0) * 1.08 ** (v.t - 2025)
    v["base"] = v.earned + v.balance * 37
    v["S"] = v.S.fillna(0)
    return v


def book(v):
    a = []
    b = []
    w = []
    for t, g in v.groupby("t"):
        p = g.old.values
        i, j = np.where(
            (np.abs(p[:, None] - p) <= np.maximum(37, 0.25 * p[:, None]))
            & ~np.eye(len(p), dtype=bool)
        )
        a.extend(g.index[i])
        b.extend(g.index[j])
        w.extend(1 / np.bincount(i)[i] / len(np.unique(i)) / v.t.nunique())
    return np.array(a), np.array(b), np.array(w)


def robust(ids, i, j, gain):
    # Exact most damaging deletions. Add the intersection back once.
    p = pd.factorize(ids)[0]
    x = p[i]
    y = p[j]
    keep = x != y
    net = np.bincount(x, gain, minlength=p.max() + 1) + np.bincount(
        y[keep], gain[keep], minlength=p.max() + 1
    )
    loss = net[:, None] + net
    np.add.at(loss, (x[keep], y[keep]), -gain[keep])
    np.add.at(loss, (y[keep], x[keep]), -gain[keep])
    np.fill_diagonal(loss, net)
    return gain.sum() - net.max(), gain.sum() - loss.max()


def player_se(ids, i, j, score):
    # A player is the same cluster across years and on either leg, including
    # picks settled through him. Linearized two-endpoint delete-one influence.
    codes = pd.factorize(ids)[0]
    x, y = codes[i], codes[j]
    net = np.bincount(x, score, minlength=len(ids)) + np.bincount(
        y, score * (x != y), minlength=len(ids)
    )
    return np.linalg.norm(net)


def test(v, ij, lg, a, b):
    i, j, w = ij

    def stack(tag):
        return np.maximum(0, v.old.values + sum(v[k].values for k in tag))

    x = stack(a)
    y = stack(b)
    z = v.base.values + 0.5 * sum(v["end" + k].values for k in a + b)

    def order(p):
        return np.sign(p[i] - p[j])

    def err(p):
        return np.sqrt(np.mean((p - z) ** 2))

    c = (order(y) - order(x)) / 2

    def net(p):
        return c * (p[i] - p[j])

    g = net(z)
    f = c != 0
    t = v.t.to_numpy()[i]
    ts = np.bincount(t - t.min(), w * g) * v.t.nunique()
    rng = np.random.default_rng(SEED)
    boot = rng.choice(ts, (10000, len(ts))).mean(1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    one, two = (
        robust(v.pid.fillna(v.player_id), i[f], j[f], (w * g)[f]) if f.any() else (0, 0)
    )
    # Expected loss compared to the better realized asset. Half credit for a tie.
    se = player_se(v.pid.fillna(v.player_id), i, j, w * (g - w @ g))
    gap = z[i] - z[j]
    loss = w @ ((np.abs(gap) - order(x) * gap) / 2)
    return dict(
        lg=lg,
        start=v.t.min(),
        before=a or "-",
        after=b,
        n=len(v),
        calls=len(i),
        flips=f.sum(),
        correct=(g[f] > 0).mean(),
        per_flip=g[f].mean(),
        rmse0=err(x),
        rmse1=err(y),
        bias0=(x - z).mean(),
        bias1=(y - z).mean(),
        old_loss=loss,
        new_loss=loss - w @ g,
        gain=w @ g,
        expectation=w @ g / 2,
        player_lo=w @ g - 1.96 * se,
        player_hi=w @ g + 1.96 * se,
        lo=lo,
        hi=hi,
        mde=2.8 * boot.std(),
        market=w @ net(v.market.values),
        earned=w @ net(v.earned.values),
        min1=one,
        min2=two,
    )


def main():
    rows = []
    for lg in ["sf", "1qb"]:
        d = inputs(lg)
        for year, arms in [(2021, ARMS), (2020, "ECS"), (2016, "EC")]:
            v = d[d.t >= year].reset_index(drop=True)
            ij = book(v)
            for n in range(1, len(arms) + 1):
                for combo in combinations(arms, n):
                    b = "".join(combo)
                    for a in dict.fromkeys([""] + [b.replace(k, "") for k in b]):
                        rows.append(test(v, ij, lg, a, b))
    pd.DataFrame(rows).to_csv(OUT / "factorial.csv", index=False, float_format="%.7f")


if __name__ == "__main__":
    main()
