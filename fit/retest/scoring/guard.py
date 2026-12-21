"""Do the two price compression rules still fail the forecast guard at a different mark?"""

import os
from pathlib import Path
from rescore import D, O, np, pd, lookup, boot


def guard(lg):
    d = pd.read_pickle(O / f"deltas-{lg}.pkl")
    v = pd.read_pickle(Path(os.environ["BOOK"]) / f"{lg}-later.pkl")
    v = v[v.kind.ne("pick") & v.t.ge(2016)].copy()
    v["old"] = (
        v[["base" + str(k) for k in range(5)]].to_numpy() @ (1.08 ** -np.arange(5)) * 37
    )
    lookup_table = lookup(lg)[0]
    paid = 37 * v.paidcash
    truth = paid + 37 * v.balance
    df = 1.08 ** (v.t - 2025)
    market = paid + df * v.player_id.map(lookup_table.market).fillna(0)
    p = v.old
    deviation = p.groupby([v.pos, v.t]).transform("mean") - p
    for c, key, signals in [
        ("A33", "mean", [deviation, deviation * (1 - v.g / (4 + v.g))]),
        ("A36", "flat", [np.sqrt(p) * 12 - p, (p + 10) * np.log(200 / (p + 10))]),
    ]:
        r = pd.read_csv(D / "nfl.csv").query("lg==@lg and id==@key").iloc[0]
        step, col = divmod(int(r.rule), 2)
        amt = signals[col] * (1 / 32) * 2**step
        new = p + amt.clip(-np.minimum(p, 0.4 * (p + 37)), 0.4 * (p + 37))
        mix = truth + 0.5 * df * v.player_id.map(d[c]).fillna(0)
        for k, y in dict(
            live=truth,
            market=market,
            half=mix,
            mature=paid.where(v.t <= 2021),
            earned=paid,
        ).items():
            loss = (
                pd.DataFrame({"old": (p - y) ** 2, "new": (new - y) ** 2})
                .groupby(v.t)
                .mean()
                .dropna()
            )
            rmse = np.sqrt(loss.mean())
            if k == "live":
                np.testing.assert_allclose(rmse, [r.rmse0, r.rmse1], atol=1e-5)
            delta = np.diff(
                np.sqrt(boot(len(loss), False, False) @ loss.values / len(loss)), axis=1
            )
            lo, hi = np.percentile(delta, [2.5, 97.5])
            yield dict(code=c, lg=lg, mark=k, old=rmse.old, new=rmse.new, lo=lo, hi=hi)


if __name__ == "__main__":
    pd.DataFrame([r for lg in ["sf", "1qb"] for r in guard(lg)]).to_csv(
        D / "scoring" / "guard.csv", index=False, float_format="%.4f"
    )
