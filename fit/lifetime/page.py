"""Week 14 counterfactual only. Refit the KTC comparison on the identical veteran set."""

from pathlib import Path
import sys, json
import pandas as pd
import numpy as np
from chain import K, LG, W, om
from score import get, value
from compare_ktc import canon, pays, at


def run(folder):
    cur = K / "current"
    rosters = json.loads((cur / "roster_titles.json").read_text())["leagues"]
    B, whole = om.panel(14, pd.read_csv(cur / "dynasty_title.csv"))
    for lg in LG:
        k = om.rate(whole, lg)
        b = om.discounts(B, lg, k)
        raw = pd.read_csv(cur / ("dynasty_title" + ("" if lg == "sf" else "_1qb") + ".csv"))
        d = raw[raw.method == "one"][["player_id", "pos", "name", "age", "exp"]].copy()
        for f in ["live", "week2026"]:
            q = get(folder / (f + ".parquet"), lg)
            p = q.pivot(index="player_id", columns="h", values="par").loc[d.player_id].values
            prices = value(p, k, b, d.pos)
            if f == "live":
                np.testing.assert_allclose(
                    prices[:, :5], raw[raw.method == "one"][[f"t{y}" for y in range(2027, 2032)]], atol=1e-5
                )
                for n in [5, 10, 12, 15]:
                    d["v" + str(n)] = prices[:, :n] @ W[:n]
            else:
                d["backfill"] = d.v5 + prices[:, 5:10] @ W[5:10]
        d["add"] = d.v10 - d.v5
        d["extra"] = d.v15 - d.v10
        d["key"] = d.name.map(canon)
        g = pd.read_csv(cur / ("ktc_vs_dynasty_title_" + ("tep" if lg == "sf" else lg) + ".csv"))
        z = g[["player_id", "ktc", "title5"]].merge(d, on="player_id", validate="1:1")
        assert len(g) == len(z)
        np.testing.assert_allclose(z.v5, z.title5, atol=1e-5)
        print(lg, "market", len(z))
        for c in ["v5", "v10"]:
            curve = pays(z[c], z.ktc)
            gap = z.ktc - at(curve, z[c])
            z[c + "gap"] = gap
            print(
                c,
                "rho",
                z.ktc.corr(z[c], method="spearman"),
                "mae",
                gap.abs().mean(),
                "rmse",
                np.sqrt(np.mean(gap**2)),
            )

        print(z.groupby("pos")[["v5gap", "v10gap"]].mean().round(2))
        L = next(r for r in rosters if r["key"] == lg)
        a = pd.DataFrame([r for r in L["players"] if r["p"] in om.POS and r.get("g", 0) >= 4 and "t5" in r])
        a["key"] = a.n.map(canon)
        q = a.rename(columns={"p": "pos"})[["n", "key", "pos", "t5", "r"]].merge(
            d, on=["key", "pos"], how="left", validate="1:1"
        )
        print("unmatched", q[q.v5.isna()].n.tolist())
        assert len(q) == len(a) and np.allclose(q.v5, q.t5, atol=0.051)
        for label, x in [("all engine", q), ("veterans", q[q.r == 0])]:
            print(label, len(x))
            print(x.groupby("pos")[["v5", "v10", "add", "v12", "v15", "extra", "backfill"]].mean().round(4))
            print(x.nlargest(8, "add")[["n", "pos", "v5", "v10", "v12", "v15", "add"]].round(2))
            print("best each", x.loc[x.groupby("pos")["add"].idxmax(), ["n", "add"]])
        q.to_parquet(folder / f"page_{lg}.parquet")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
