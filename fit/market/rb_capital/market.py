"""Dated quote matches. Store only aggregate results in the public checkout."""

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

from panel import LAST, LG, SEED, B, bh, inputs, outcomes, payouts, production, save

KEY = ["date", "start", "id"]
COLS = ["age", "games", "par", "opp"]
PAIRS = ["price", "similar", "swap", "cheaper", "strict", "all_output"]


def quotes(market, lg):
    q = pd.read_parquet(Path(os.environ["QUOTES"]) / f"{market}-{lg}.parquet")
    q = q[
        q.use
        & ~q.pick
        & q.price.gt(0)
        & q.pos.eq("RB")
        & q.date.dt.strftime("%m%d").between("0115", "0831")
    ].copy()
    assert (
        (q.start == q.date.dt.year).all()
        and q.market.eq(market).all()
        and q.lg.eq(lg).all()
    )
    assert not q[q.ok].duplicated(KEY).any()
    return q[["date", "start", "kind", "id", "ok", "price"]]


def opportunities(a, q):
    a = a[(a.pos == "RB") & a.games.ge(8) & a.year.isin([1, 2, 3])]
    x = q[q.ok].merge(a, on=["start", "id"], validate="m:1")
    low = x[(~x.high) & x.strong & x.year.eq(1)]
    high = x[x.high]
    m = low.merge(high, on=["date", "start", "kind"], suffixes=["", "_h"])
    assert not m.id.eq(m.id_h).any()
    m["output"] = (m.par_h <= m.par + 1) & (m.total_h <= m.total + 16)
    gap = (m[[c + "_h" for c in COLS]].values - m[COLS].values) / np.array(
        [2.0, 3.0, 1.5, 3.0]
    )
    m["dist"] = (gap**2).sum(axis=1)
    m["caliper"] = (abs(gap) <= 1).all(axis=1)
    m["log"] = np.log(m.price / m.price_h)
    m["near"] = np.maximum(m.price, m.price_h) <= 1.05 * np.minimum(m.price, m.price_h)
    m["possible"] = (m.output & m.near).astype(float)
    return m


def choose(z, rule):
    if rule != "all_output":
        z = z[z.output]
    if rule in ("strict", "similar"):
        z = z[z.caliper]
    if rule not in ("price", "similar"):
        z = z[z.near]
    if rule == "cheaper":
        z = z[z.price_h <= z.price]
    z = z.copy()
    z["distance"] = z.dist if rule in ("price", "similar") else abs(z["log"])
    z["offer"] = z.groupby(KEY).possible.transform("max")
    return z[
        np.isclose(
            z.distance, z.groupby(KEY).distance.transform("min"), rtol=0, atol=1.0e-12
        )
    ].copy()


def weights(z):
    # Nearest ties / quotes / anchors / years
    w = 1 / z.groupby(KEY).id_h.transform("size")
    w /= z.groupby(["start", "id"]).date.transform("nunique")
    w /= z.groupby("start").id.transform("nunique")
    return w.values / z.start.nunique()


def cluster(score, ids):
    a = np.unique(ids, return_inverse=True)
    n = len(a[0])
    if n < 2:
        return np.full(score.shape[1], np.nan), n
    s = np.zeros((n, score.shape[1]))
    for c in a[1].reshape(ids.shape).T:
        np.add.at(s, c, score)
    return n / (n - 1) * (s * s).sum(axis=0), n


def summarize(z, h, rng, annual=False):
    n = z.id.nunique()
    peers = z.id_h.nunique()
    years = z.start.nunique()
    info = {
        "anchors": n,
        "peers": peers,
        "years": years,
        "anchor_years": len(z[["start", "id"]].drop_duplicates()),
        "anchor_dates": len(z[KEY].drop_duplicates()),
        "dates": z.date.nunique(),
        "distinct_pairs": len(z[["id", "id_h"]].drop_duplicates()),
        "p": 1.0,
        "support": False,
    }
    if z.empty:
        return info
    w = weights(z)
    assert np.isclose(w.sum(), 1.0)
    y = z[f"cash{h}_h"] - z[f"cash{h}"]
    v = np.column_stack((y, 50 * (1 + np.sign(y)), z["log"]))
    assert np.isfinite(v).all()
    avg = w @ v
    info.update(
        usd=avg[0],
        hit=avg[1],
        ratio=np.exp(avg[2]),
        late_price=w @ z.price,
        high_price=w @ z.price_h,
        late_cash=w @ z[f"cash{h}"],
        high_cash=w @ z[f"cash{h}_h"],
        redraw=w @ (z[f"redraw{h}_h"] - z[f"redraw{h}"]),
        late_costs_as_much=100 * (w @ (z.price >= z.price_h)),
        offer_pct=100 * (w @ z.offer),
        near_pct=100 * (w @ z.near),
        y1=100 * (w @ (z.year_h == 1)),
        y2=100 * (w @ (z.year_h == 2)),
        y3=100 * (w @ (z.year_h == 3)),
        udfa=100 * (w @ z.undrafted),
        r1=100 * (w @ (z.tier_h == "R1")),
        delta_par=w @ (z.par_h - z.par),
        delta_games=w @ (z.games_h - z.games),
        delta_age=w @ (z.age_h - z.age),
        delta_opp=w @ (z.opp_h - z.opp),
    )
    if annual or years < 2:
        return info
    score = w[:, None] * (v - avg)
    var, g = cluster(score, z[["start"]].values)
    people, count = cluster(score, z[["id", "id_h"]].values.astype(str))
    se = np.sqrt(var + people)
    df = min(g, count) - 1
    hw = t.ppf(0.975, df) * se
    ok = (
        years >= 2
        and min(n, peers) >= 10
        and info["anchor_years"] >= 20
        and np.isfinite(se[0])
        and se[0] > 0
    )
    info["support"] = bool(ok)
    if ok:
        info["p"] = 2 * t.sf(abs(avg[0]) / se[0], df)
    yrs = np.array(
        [
            (w[z.start == yr] @ v[z.start == yr]) * years
            for yr in sorted(z.start.unique())
        ]
    )
    np.testing.assert_allclose(yrs.mean(axis=0), avg, atol=1e-9)
    d = yrs[rng.integers(years, size=(B, years))].mean(axis=1)
    jack = (yrs.sum(axis=0) - yrs) / (years - 1)
    info.update(omit_min=jack[:, 0].min(), omit_max=jack[:, 0].max())
    for j, k in enumerate(("usd", "hit", "ratio")):
        x = np.array(
            [avg[j] - hw[j], avg[j] + hw[j], *np.percentile(d[:, j], [2.5, 97.5])]
        )
        if k == "ratio":
            x = np.exp(x)
        info[k + "_lo"], info[k + "_hi"], info[k + "_year_lo"], info[k + "_year_hi"] = x
    return info


def date_ranges(mode):
    if mode == "discover":
        return [("discover", 1, 2019, 2021), ("discover", 2, 2019, 2021)]
    return [
        ("confirm", 1, 2022, 2025),
        ("confirm", 2, 2023, 2024),
        ("bridge", 2, 2022, 2022),
        ("descriptive", 4, 2019, 2022),
    ]


def run(mode):
    assert mode in ("discover", "confirm")
    rng = np.random.default_rng(SEED)
    data, _ = production()
    summary, dates, coverage = [], [], []
    for lg in LG:
        a = inputs(lg, data)
        a = outcomes(a, payouts(lg))
        for market in ["DP", "KTC"]:
            q = quotes(market, lg)
            if mode == "discover":
                q = q[q.start <= 2021]
            m = opportunities(a, q)
            for yr, g in q.groupby("start"):
                if mode == "confirm" and yr < 2022:
                    continue
                r = a[
                    a.pos.eq("RB") & a.start.eq(yr) & a.year.eq(1) & a.strong & ~a.high
                ]
                counts = g[g.ok].groupby("id").size().reindex(r.id, fill_value=0)
                coverage.append(
                    {
                        "market": market,
                        "lg": lg,
                        "start": yr,
                        "dates": g.date.nunique(),
                        "quotes": len(g),
                        "ok": g.ok.sum(),
                        "captures": g[g.kind == "capture"].date.nunique(),
                        "strong_late": len(r),
                        "priced": (counts > 0).sum(),
                        "anchor_dates": counts.sum(),
                    }
                )
            for pool, opps in [("rookies", m[m.year_h == 1]), ("expanded", m)]:
                for rule in PAIRS:
                    z = choose(opps, rule)
                    samples = {"base": z}
                    if rule in ("swap", "price"):
                        samples["predraft"] = z[z.date.dt.strftime("%m%d") <= "0415"]
                        if market == "KTC":
                            samples["capture"] = z[z.kind == "capture"]
                        else:
                            samples["published"] = z[z.kind == "published"]
                            if lg == "sf":
                                samples["native"] = z[z.date >= "2020-10-16"]
                    for source, table in samples.items():
                        for split, h, lo, hi in date_ranges(mode):
                            assert hi + h - 1 <= LAST
                            w = table[table.start.between(lo, hi)]
                            header = {
                                "market": market,
                                "lg": lg,
                                "pool": pool,
                                "rule": rule,
                                "source": source,
                                "split": split,
                                "h": h,
                            }
                            summary.append({**header, **summarize(w, h, rng)})
                            if source == "base" and rule in (
                                "swap",
                                "price",
                                "similar",
                            ):
                                for yr in range(lo, hi + 1):
                                    dates.append(
                                        {
                                            **header,
                                            "start": yr,
                                            **summarize(w[w.start == yr], h, rng, True),
                                        }
                                    )
            print(mode, market, lg, flush=True)
    d = pd.DataFrame(summary)
    primary = (d.rule == "swap") & (d.source == "base")
    if mode == "discover":
        assert primary.sum() == 16
        d.loc[primary, "q"] = bh(d.loc[primary, "p"])
    for name, x in [("market", d), ("annual", dates), ("archives", coverage)]:
        save(x, name + "-" + mode)


if __name__ == "__main__":
    run(sys.argv[1])
