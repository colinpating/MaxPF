"""Illustrations only on the current Week 14 inputs. Never score current players."""

import json
import sys


from pricing import LG, RAW, B, D, K, W, np, om, pd
from tail import LIVE, factors
from career_model import AGES, Fitted, future_par

sys.path.insert(0, str(D.parents[1]))
from fit.young_qb.starter import forecast


def current(lg):
    v = pd.read_pickle(B / f"{lg}-pred.pkl")
    v = v[v.t == 2026].reset_index(drop=True)
    b = pd.read_csv(K / "current/prospect_recent.csv")
    X, s = om.panel(14, v, expanded=True, prospects=b)
    X = X[(X.g + X.prev >= 4) | ((X.t == 2026) & X.player_id.isin(b.player_id))]
    jobs = forecast(str(RAW), 2026, 14)
    P, f = om.project(X, lg, jobs=jobs, with_fifth=True)
    k = om.rate(s, lg)
    beta = om.discounts(X, lg, k)
    age = X[(X.t == 2026) & (X.h == 1)].set_index("player_id").age + 1
    state = (
        f.loc[v.player_id]
        .reset_index()
        .assign(
            pos=v.pos,
            age=v.player_id.map(age),
            beta=v.pos.map(beta),
            par=P.loc[v.player_id].iloc[:, -1].values,
        )
    )
    cfg = json.loads((K / "adjacent.json").read_text())[lg]
    e = v.player_id.map(cfg["excluded"]).fillna(cfg["excess"]).values
    price = k * P.loc[v.player_id].values
    price *= 1 + state.beta.to_numpy()[:, None] * np.maximum(0, 1 - price / 2)
    base = price @ W
    q = np.zeros((len(v), len(AGES)))
    for p, g in state.groupby("pos"):
        m = Fitted(cfg["positions"][p])
        raw = k * np.einsum(
            "ij,ajh->iah",
            m.initial(g, "direct"),
            future_par(m.transitions(*cfg["survival"])),
        )
        raw *= 1 + beta[p] * np.maximum(0, 1 - raw / 2)
        q[g.index] = raw @ (1.08 ** -np.arange(5, 10))
    unit = e / cfg["reference"]
    for name, delta in factors(base, q * unit[:, None], state.age.values, e):
        v[name] = v.old + 37 * (1 - v.weight) * (delta - base * v.factor)
    np.testing.assert_allclose(v[LIVE], v.old, atol=0.01)
    out = v[
        [
            "name",
            "pos",
            "old",
            "avg",
            "dev",
            "played",
            "weight",
            "par_start",
            "fit_joint",
            "w75c10",
            "w50c5",
            "w100c5",
            "w75c3",
            "w75c0",
        ]
    ].copy()
    out.to_csv(B / f"{lg}-now.csv", index=False)
    for c in ["w75c10", "w50c5", "w100c5", "w75c3", "w75c0"]:
        diff = out[c] - out.old
        print(lg, c, int((abs(diff) >= 0.50).sum()), diff.min(), diff.max(), flush=True)
        print(
            out.loc[abs(diff).nlargest(3).index, ["name", "old", c]]
            .round(2)
            .to_string(index=False)
        )


if __name__ == "__main__":
    for l in LG:
        current(l)
