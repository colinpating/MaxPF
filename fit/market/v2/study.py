"""Emit aggregate research tables only. Usage and data requirements in RESULTS.md."""

import os
from pathlib import Path

import numpy as np
import pandas as pd

from inference import grade, holm, seasonal, stats, whole
from panels import FIT, HERE, cohort

ANN = (1.08 ** -np.arange(5)).sum()
HS = ["H1", "H2", "H3"]


def outcomes(aug, lg):
    cash = (
        pd.read_csv(FIT / f"ktc/replay_payout_{lg}.csv")
        .set_index(["season", "pid"])
        .cash
    )
    rerun = (
        Path(os.environ["REDRAW"])
        / ("correct" if lg == "sf" else "clean")
        / f"{lg}_54000.csv"
    )
    raw = pd.read_csv(rerun).set_index(["season", "pid"])
    np.testing.assert_allclose(
        raw.cash,
        3700 * raw["first"] + 1250 * raw.second + 500 * raw.third + 40 * raw.high,
        atol=1e-7,
    )
    other = raw.cash
    assert cash.index.is_unique and other.index.is_unique
    acc = []
    for y, board in aug.items():
        if y >= 2026:
            continue
        d = board.iloc[:180][["q"]].copy()
        d["mark"] = aug[y + 1].q
        d["cap"] = aug[y + 1].q.max()
        for col, rate in [("pay", cash), ("draw", other)]:
            d[col] = rate.loc[y]
        g = pd.read_parquet(
            Path(os.environ["RAW"]) / f"stats_player_week_{y}.parquet",
            columns=["player_id", "season_type", "week"],
        )
        reg = g[(g.season_type == "REG") & (g.week <= (17 if y >= 2021 else 16))]
        for col in ["pay", "draw"]:
            d.loc[~d.index.isin(reg.player_id) & d[col].isna(), col] = 0.0
        d["year"] = y
        d["slope"] = np.nan
        if acc:
            prev = pd.concat(acc).dropna(subset="pay")
            assert prev.year.max() < y
            d["slope"] = np.polyfit(prev.q, prev.pay, 1)[0]
        acc.append(d)
    return pd.concat(acc).reset_index()


def combine(book, obs):
    # Only matched rows get outcome data.
    d = book.copy()
    for leg in ["a", "b"]:
        d = d.merge(
            obs.rename(
                columns={c: c + "_" + leg for c in obs if c not in ["year", "id"]}
            ),
            how="left",
            left_on=["year", leg],
            right_on=["year", "id"],
            validate="m:1",
        ).drop(columns="id")
        np.testing.assert_allclose(d["m" + leg], d["q_" + leg])
    return d


def price(d, kind):
    d = d.copy()
    if kind != "execution":
        d["root"] = 0
    assert not d.root.isna().any()
    d["entry"] = 100 * (d.ma - d.mb) / d.mb
    if kind == "winning":
        d["buy"] = d.pay_a
        d["give"] = d.pay_b
        d["cost"] = 0.03 * d.mb * (5450 + 40 * np.where(d.year < 2021, 13, 14)) * ANN
        d["gross"] = d.buy - d.give
        d["net"] = d.gross - d.cost
        d["one_fee"] = d.gross - d.cost / ANN
        d["redraw"] = d.draw_a - d.draw_b - d.cost
        d["adjusted"] = d.net - d.slope_a * (d.ma - d.mb)
    else:
        execution = kind == "execution"
        delta = 0 if execution else d.entry
        d["buy"] = 100 * (d.mark_a - (0 if execution else d.ma)) / d.mb
        d["give"] = 100 * (d.mark_b - (0 if execution else d.mb)) / d.mb
        d["cost"] = 3.0
        d["gross"] = d.buy - d.give
        d["net"] = d.gross - 3
        d["liquidate"] = d.net - 3 * d.mark_a / d.mb
        d["zero"] = 100 * (d.mark_a.fillna(0) - d.mark_b.fillna(0)) / d.mb - delta - 3
        d["adverse"] = (
            100 * (d.mark_a.fillna(0) - d.mark_b.fillna(d.cap_b)) / d.mb - delta - 3
        )
    return d


def brief(d):
    z = {"pairs": len(d)}
    if not len(d):
        return z
    z.update(miss_a=d.buy.isna().mean(), miss_b=d.give.isna().mean())
    k = d.dropna(subset="net")
    for col in (
        "gross",
        "entry",
        "buy",
        "give",
        "cost",
        "redraw",
        "adjusted",
        "one_fee",
        "zero",
        "adverse",
        "liquidate",
    ):
        if col in d:
            z[col] = seasonal(d if col in ("zero", "adverse") else k, col).mean()
    return z


def bins(pairs, kind):
    a = pairs.assign(decile=pairs.da)
    b = pairs.assign(decile=pairs.db)
    for key in ["m", "q_", "pay_", "draw_", "mark_", "slope_", "cap_"]:
        b[key + "a"], b[key + "b"] = pairs[key + "b"], pairs[key + "a"]
    t = price(pd.concat([a, b]), kind)
    return [
        {
            "bin": int(num),
            "n": g.net.count(),
            "effect": seasonal(g, "net").mean(),
            "years": g.dropna(subset=["net"]).year.nunique(),
        }
        for num, g in t.groupby("decile")
    ]


def sensitivity(d):
    s = seasonal(d, "net").dropna()
    lo, hi = whole(s)
    return {"n": d.net.count(), "years": len(s), "mean": s.mean(), "lo": lo, "hi": hi}


def run():
    results = []
    years = []
    bins_all = []
    checks = []
    boards = []
    trades = []
    for lg, aug, books, log, c in cohort():
        obs = outcomes(aug, lg)
        boards.append(log.assign(lg=lg))
        trades.append(c)
        d = combine(books, obs)
        for h in HS:
            group = d[d.h == h]
            pairs = group[group.book == "main"]
            for claim in ["winning", "market", "execution"]:
                print(lg, h, claim, flush=True)
                exe = claim == "execution"
                key = {"lg": lg, "h": h, "claim": claim}
                main = price(group[group.book == "execution"] if exe else pairs, claim)
                tight = price(
                    group[group.book == ("strict" if exe else "tight")], claim
                )
                record = dict(**key, **stats(main, exe), **brief(main))
                record.update({"tight_" + k: v for k, v in sensitivity(tight).items()})
                results.append(record)
                for y in aug:
                    if y == 2026:
                        continue
                    f = main[main.year == y]
                    years.append(
                        dict(
                            **key,
                            year=y,
                            eligible=int(pairs[pairs.year == y].eligible.max()),
                            pairs=len(f),
                            n=f.net.count(),
                            estimate=seasonal(f, "net").mean(),
                            fee=seasonal(f, "cost").mean(),
                        )
                    )
                if exe:
                    wide = price(group[group.book == "wide"], claim)
                    for label, x in [("wide", wide), ("matched", main)]:
                        checks.append(
                            dict(
                                **key,
                                check=label,
                                **sensitivity(x),
                                roots=x.root.nunique(),
                                repeat=x.repeat.count(),
                                exit_mean=seasonal(x, "repeat").mean(),
                            )
                        )
                elif h == "H1":
                    bins_all.extend(dict(**key, **row) for row in bins(pairs, claim))
                    annual = price(d[(d.h == "annual") & (d.book == "main")], claim)
                    # Historical explanatory slice only. No additional p value.
                    top = pairs[
                        pairs.spread
                        >= pairs.groupby("year").spread.transform(
                            lambda v: v.quantile(0.9)
                        )
                    ]
                    for label, x in [("first", annual), ("largest", price(top, claim))]:
                        checks.append(dict(**key, check=label, **sensitivity(x)))
    out = pd.DataFrame(results)
    assert len(out) == 18
    out["holm"] = out.groupby("claim").p.transform(holm)
    pay = out[out.claim == "winning"].set_index(["lg", "h"]).hi
    out = out.join(pay.rename("pay_hi"), on=["lg", "h"])
    out["grade"] = out.apply(grade, axis=1)
    frames = {
        "results": out,
        "blocks": pd.DataFrame(years),
        "deciles": pd.DataFrame(bins_all),
        "checks": pd.DataFrame(checks),
        "boards": pd.concat(boards),
        "sleeper": pd.concat(trades),
    }
    for name, frame in frames.items():
        assert {"a", "b", "id", "root", "name", "player_id"}.isdisjoint(frame)
        frame.to_csv(HERE / f"{name}.csv", index=False, float_format="%.7g")


if __name__ == "__main__":
    run()
