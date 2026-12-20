"""Reconcile both historical studies and report the same-price purchase decisions."""

from pathlib import Path
from trial import B, HERE, W, RULE, LG
import os, sys, json
import pandas as pd
import numpy as np

V = HERE.parent / "market/v2"
sys.path.insert(0, str(V))
from archetype_panel import panel
from lifetime import discount, CLOSE
from trade_lifetime import quotes


def balanced(d):
    return d.groupby("year").mean(numeric_only=True).mean().round(3)


def run():
    marks = quotes()
    lock = list(json.loads(RULE.read_text())) + ["relief", "threshold"]
    summary = []
    for lg in LG:
        _, logs = panel(lg)
        dates = {r["year"]: r["opening"] for r in logs if r["month"] == 8}
        terminal = pd.Series(
            {pid: 37 * (v @ W) for pid, v in marks.values[lg, 2025, 17].items()}
        )
        for k in ("QB", "H2"):
            d = pd.read_parquet(Path(os.environ["L"]) / f"{lg}-{k}-1.05.parquet")
            merged = []
            for y, g in d.groupby("year"):
                g = g.copy()
                board = pd.read_pickle(B / f"{lg}-{y}-open.pkl").set_index("player_id")
                w = 16 if y <= 2021 else 17
                full = pd.read_parquet(
                    Path(os.environ["POSDIR"])
                    / ("100" if lg == "sf" else "50")
                    / f"base-{w}-{y-1}.parquet"
                ).set_index("player_id")
                mark = discount(dates[y], CLOSE)
                for side in ["a", "b"]:
                    g["gross" + side] = (
                        g["paid" + side] + g[side].map(terminal).fillna(0) * mark
                    )
                    inc = g[side].map(full[[f"v{i}" for i in range(5)]] @ W) * 37
                    g["old" + side] = inc
                    for label in ["inc", *lock]:
                        g[label + side] = g[side].map(board[label]).fillna(inc)
                merged.append(g)
            x = pd.concat(merged).dropna(subset=["grossa", "grossb"])
            result = pd.read_csv(V / "model_close/lifetime_results.csv")
            r = result[(result.h == k) & (result.lg == lg)].iloc[0]
            for col in ("grossa", "grossb", "paida", "paidb"):
                assert (
                    abs(
                        balanced(
                            x.groupby(["year", "a"], as_index=False).mean(
                                numeric_only=True
                            )
                        )[col]
                        - r[col]
                    )
                    < 0.01
                ), (
                    lg,
                    k,
                    col,
                    balanced(
                        x.groupby(["year", "a"], as_index=False).mean(numeric_only=True)
                    )[col],
                    r[col],
                )
            a = x.dropna(subset=["inca", "incb"]).copy()
            assert not a.duplicated(["year", "a", "b"]).any()
            print(lg, k, "paired", len(a), "/", len(x))
            for label in [
                "old",
                "inc",
                "targeted",
                "starter",
                "run",
                "cameo",
                "relief",
                "threshold",
                "return",
                "general",
            ]:
                act = a.grossa - a.grossb
                old = a.inca - a.incb
                new = a[label + "a"] - a[label + "b"]
                z = a[["year", "a"]].copy()
                z["bias"] = a[label + "a"] - a.paida
                z["life"] = a[label + "a"] - a.grossa
                z["market"] = a.costa - a.paida
                z["decision"] = (np.sign(new) - np.sign(old)) * act / 2
                z["changed"] = (np.sign(new) != np.sign(old)).astype(int)
                calls = z.changed.sum()
                z = z.groupby(["year", "a"], as_index=False).mean(numeric_only=True)
                m = z[z.year.le(2021)]
                summary.append(
                    dict(
                        lg=lg,
                        group=k,
                        rule=label,
                        matches=len(x),
                        quotes=len(a),
                        paired=len(z),
                        mature=len(m),
                        earned=balanced(m).bias,
                        market=balanced(m).market,
                        lifetime=balanced(z).life,
                        dollars=balanced(z).decision,
                        flips=calls,
                    )
                )
                if label == "inc" and (
                    (lg == "sf" and k == "QB") or (lg == "1qb" and k == "H2")
                ):
                    src = pd.read_csv(B / f"{k}.csv").query("year<=2021")
                    cross = m.merge(
                        src,
                        left_on=["year", "a"],
                        right_on=["year", "focus"],
                        validate="1:1",
                    )
                    assert len(cross) == len(m) == len(src)
                    np.testing.assert_allclose(cross.theirs, cross.market)
                    if k == "H2":
                        for hit in (
                            cross[~cross.flag.fillna("").str.contains("absence")],
                            cross[cross.change < 0],
                            cross[
                                ~cross.display_name.isin(
                                    ["Derrick Henry", "Davante Adams"]
                                )
                            ],
                            cross[cross.flag.fillna("").str.contains("absence")],
                        ):
                            print(
                                len(hit),
                                balanced(hit)[["ours", "bias", "theirs"]].values,
                            )
    rows = pd.DataFrame(summary)
    rows.to_csv(HERE / "opening.csv", index=False)
    print(
        rows.query("lg=='sf' & group=='QB' or lg=='1qb' & group=='H2'").to_string(
            index=False
        )
    )


if __name__ == "__main__":
    run()
