"""Private replay. Only anonymous aggregates enter the reviewed export."""

import itertools
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
LIVE = HERE.parents[1] / "ktc/current"
RANK = [0, 12, 24, 48, 999]
ROLES = ["WR", "TE", "RB", "QB"]


def extract(lg):
    from confidence import dated
    from lifetime import CLOSE, OUT, discount, opening

    raw, dates, _, aug, _, _, budget = opening(lg)
    # Original market-settled archive. Verify the mapping before using earned legs.
    marks = pd.read_parquet(OUT / f"{lg}-values.parquet")
    # Same vintage and unit conversion as model_close.py. No in-season data.
    from trade_lifetime import W, quotes

    live = pd.Series(
        {pid: 37 * (v @ W) for pid, v in quotes().values[lg, 2025, 17].items()}
    )
    records = []
    for (y, m), z in raw.query("month in (4,8)").groupby(["year", "month"]):
        if m == 4 and not z.rnd.gt(0).any():
            continue
        z = z.copy()
        z["pr"] = z.groupby("pos").price.rank(method="first", ascending=False)
        z = z.set_index("id")
        val = marks.loc[y, m]
        assert z.index.is_unique and val.index.is_unique
        np.testing.assert_allclose(z.q * budget, val.cost.reindex(z.index))
        z["cost"] = z.q * budget
        z["paid"] = val.paid
        k = discount(dates[y, m], CLOSE)
        z["market"] = z.index.to_series().map(aug[2026].q).fillna(0) * budget * k
        z["model"] = z.index.to_series().map(live).fillna(0) * k
        z["half"] = (z.model + z.market) / 2
        z["price_model"] = np.nan
        z["clean"] = False
        if y <= 2022:
            quotes = dated(lg, y, m, dates[y, m], z.reset_index())
            z["price_model"] = [quotes[i][0] for i in z.index]
            z["clean"] = [not quotes[i][1] for i in z.index]
        z["slotkey"] = z.groupby("rnd").cumcount() + 1
        z["opening"] = str(dates[y, m].date())
        records.append(z.reset_index())
    return pd.concat(records, ignore_index=True)


def cache():
    path = Path(os.environ["WORK"]).resolve()
    assert not any(
        (d / ".git").is_file() or (d / ".git/HEAD").is_file()
        for d in [path, *path.parents]
    )
    for lg in ["sf", "1qb"]:
        z = extract(lg)
        z.to_pickle(path / f"priced-{lg}.pkl")
        print(lg, z.groupby(["year", "month"]).price_model.count(), flush=True)


def quoted(lg):
    def load(k):
        return json.loads((LIVE / "desk" / f"{k}-{lg}.json").read_text())

    v = next(
        x
        for x in json.loads((LIVE / "roster_titles.json").read_text())["leagues"]
        if x["key"] == lg
    )
    status = load("insights")
    assert status["market"] == load("flags")["market"]
    z = pd.DataFrame(v["players"])
    z["value"] = [
        round((sum(p["t"]) + p.get("extra", 0)) * 37, 2) if p.get("t") else np.nan
        for p in v["players"]
    ]
    priced = z.k.gt(0) & z.value.notna()
    z["usd"] = z.gap * z.value[priced].sum() / z.k[priced].sum()
    z["clean"] = ~z.index.astype(str).isin(status["checks"])
    z["pr"] = z.groupby("p").k.rank(ascending=False, method="first")
    z["exp"] = np.where(z.r.eq(1), 0, 1)
    z["ageband"] = pd.cut(
        z.age, [0, 25, 29, np.inf], right=False, labels=["<25", "25-28", "29+"]
    )
    z["tier"] = pd.cut(z.pr, RANK, labels=["1-12", "13-24", "25-48", "49+"])
    z["priceband"] = pd.cut(z.value, [0, 75, 150, 250, np.inf], right=False)
    z = z[z.usd.notna() | z.p.eq("PICK")].rename(columns={"p": "pos", "rd": "rnd"})
    print(lg, "current", len(z), "rookies", z.exp.eq(0).sum(), flush=True)
    return z


def segments(z):
    for p in ROLES:
        f = z.pos == p
        yield p, f
        for i, j in itertools.pairwise(RANK):
            yield p + str(i + 1), f & z.pr.between(i + 1, j)
        yield p + "R", f & z.exp.eq(0)
        yield p + "V", f & z.exp.gt(0)
        for i, j in [(0, 25), (25, 29), (29, 99)]:
            yield p + "age" + str(i), f & z.age.ge(i) & z.age.lt(j)
    yield "depth", z.pos.eq("WR") & z.pr.gt(12)
    for name, mask in [
        ("early", z.exp.eq(0)),
        ("est", z.exp.gt(0)),
        ("toRB", z.pr.gt(12)),
        ("midToRB", z.pr.between(13, 24)),
        ("lateToRB", z.pr.between(25, 48)),
    ]:
        yield name, z.pos.eq("WR") & z.pr.gt(12) & mask
    # Exploratory checks of conspicuous current cells. Dollar buckets use the
    # forecast available at the opening board, never the outcome.
    yield "olderCheapWR", z.pos.eq("WR") & z.age.ge(29) & z.price_model.lt(75)
    yield (
        "youngMiddleWR",
        z.pos.eq("WR")
        & z.age.lt(25)
        & z.price_model.between(75, 150, inclusive="left"),
    )
    yield "youngTE", z.pos.eq("TE") & z.age.lt(25)
    yield "primeRB", z.pos.eq("RB") & z.age.lt(29) & z.price_model.ge(250)
    yield "veteranVsOthers", z.pos.eq("WR") & z.pr.gt(12) & z.exp.gt(0)
    yield "rookieVsOthers", z.pos.eq("WR") & z.pr.gt(12) & z.exp.eq(0)
    yield "middle", z.pos.eq("WR") & z.pr.between(13, 48)
    yield "backs", z.pos.eq("RB") & z.age.between(23, 27)
    yield "older", z.pos.eq("QB") & z.age.ge(30)
    yield "swap", z.pos.eq("RB")
    yield "first", z.rnd.eq(1)
    yield "second", z.rnd.eq(2)


def snapshot(lg):
    z = quoted(lg)
    rows = []

    def summarize(keys, d):
        for cells, g in d.groupby(keys, observed=True):
            rows.append(
                dict(
                    lg=lg,
                    **dict(zip(keys, cells)),
                    n=len(g),
                    quoted=g.usd.count(),
                    mean=g.usd.mean(),
                    median=g.usd.median(),
                    clear=g.clean.sum(),
                    clearGap=g[g.clean].usd.mean(),
                )
            )

    players = z[z.pos != "PICK"]
    for grouping in [
        ["pos", "tier"],
        ["pos", "tier", "ageband"],
        ["pos", "priceband", "ageband"],
        ["pos", "priceband", "ageband", "exp"],
        ["pos", "exp"],
        ["pos", "tier", "ageband", "exp"],
    ]:
        summarize(grouping, players)
    summarize(["season", "rnd"], z[z.pos == "PICK"])
    return pd.DataFrame(rows)


def matches(z, key, wide=False, basis="cost"):
    result = []
    for yr, g in z[z.month == (4 if key in ("first", "second") else 8)].groupby("year"):
        sel = dict(segments(g))[key]
        alt = (
            ~g.pos.eq("WR")
            if key.endswith("VsOthers")
            else g.pos.eq("RB")
            if key.endswith(("ToRB", "toRB"))
            else g.pos.eq("WR")
            if key == "swap"
            else ~sel & g.rnd.eq(0)
        )
        assert not (alt & sel).any()
        a = g[sel]
        b = g[alt]
        # Use the original board units at the inclusive 5% boundary. Scaling
        # 210 vs 200 into dollars first can round a matched pair apart.
        column = "price" if not wide and basis == "cost" else basis
        x = a[column].values[:, None]
        y = b[column].values
        i, j = np.where(
            abs(x - y) <= np.maximum(37, 0.25 * x)
            if wide
            else (y >= x / 1.05) & (y <= x * 1.05)
        )
        d = pd.concat(
            [
                a.iloc[i].reset_index(drop=True),
                b.iloc[j].reset_index(drop=True).add_suffix("2"),
            ],
            axis=1,
        )
        result.append(d)
    r = pd.concat(result, ignore_index=True)
    r["rawgap"] = r.cost - r.price_model
    r["modelBias"] = r.price_model - r.paid
    r["priceBias"] = r.cost - r.paid
    for k in ["paid", "half", "market"]:
        r[k + "edge"] = r.paid - r.paid2 - r.cost + r.cost2
        if k != "paid":
            r[k + "edge"] += r[k] - r[k + "2"]
    r["unit"] = (
        r.id
        if key not in ("first", "second")
        else r.year.astype(str) + "-" + r.slotkey.astype(str)
    )
    r["premium"] = r.cost - r.cost2
    r["gross"] = r.paid + r.half
    r["output"] = r.paid + r.half - r.paid2 - r.half2
    for short, col in [("desk", "price_model"), ("dp", "cost")]:
        r[short + "sq"] = (r[col] - r.paid) ** 2
        r[short + "life"] = (r[col] - r.paid - r.half) ** 2
    return r.dropna(subset=["paid", "paid2"])


def draws(x, units):
    rng = np.random.default_rng(191219)
    classes, ix = np.unique(units, return_inverse=True)
    return rng.multinomial(
        len(classes), np.ones(len(classes)) / len(classes), size=5000
    )[:, ix]


def avg(x, cols):
    return x.groupby(["year", "unit"])[cols].mean().groupby(level=0).mean().mean()


def score(r, target="delta"):
    r = r.dropna(subset=["price_model", "price_model2"]).copy()
    if r.empty:
        return {}
    move = (np.sign(r.price_model - r.price_model2) - np.sign(r.cost - r.cost2)) / 2
    r["delta"] = move * (r.paid + r.half - r.paid2 - r.half2)
    r["alt"] = move * (r.paid + r.market - r.paid2 - r.market2)
    if target == "alt":
        r["delta"] = r.alt
    f = r.delta[move.ne(0)]
    rr = r.groupby(["year", "unit"])[["delta", "alt"]].mean().reset_index()
    yr = rr.groupby("year").delta.mean().to_numpy()
    bs = draws(yr, np.arange(len(yr))) @ yr / len(yr)
    w = draws(rr, rr.unit)
    samples = []
    for ii in rr.groupby("year").indices.values():
        s = w[:, ii].sum(axis=1)
        samples.append((w[:, ii] @ rr.delta.values[ii]) / np.where(s, s, np.nan))
    p = np.mean(samples, axis=0)
    return {
        "calls": len(r),
        "flips": len(f),
        "win": (f.gt(0).sum() + 0.5 * f.eq(0).sum()) / len(f) if len(f) else np.nan,
        "perflip": f.mean(),
        "dollars": yr.mean(),
        "cross": avg(r, ["alt"]).alt,
        "lo": np.quantile(bs, 0.025) if len(yr) > 1 else np.nan,
        "hi": np.quantile(bs, 0.975) if len(yr) > 1 else np.nan,
        "plo": np.nanquantile(p, 0.025),
        "phi": np.nanquantile(p, 0.975),
        "mde": bs.std() * 2.8 if len(yr) > 1 else np.nan,
    }


def analyse(lg):
    z = pd.read_pickle(Path(os.environ["WORK"]) / f"priced-{lg}.pkl")
    out = []
    for key, _ in segments(z):
        r = matches(z, key)
        hist = r[(r.year <= 2021)].dropna(subset=["price_model", "price_model2"])
        if hist.empty:
            continue
        clean = hist[hist.clean & hist.clean2]
        core = [
            "gross",
            "cost",
            "paid",
            "price_model",
            "priceBias",
            "modelBias",
            "rawgap",
            "paidedge",
            "halfedge",
            "marketedge",
        ]
        a = avg(hist, core)
        errors = np.sqrt(avg(hist, ["desksq", "dpsq", "desklife", "dplife"]))
        match = matches(z[z.year <= 2021], key, basis="price_model")
        matched = avg(match, ["premium", "output"])
        per = hist.groupby(["year", "unit"]).halfedge.mean().reset_index()
        annual = per.groupby("year").halfedge.mean().to_numpy()
        block = draws(annual, np.arange(len(annual))) @ annual / len(annual)
        w = draws(per, per.unit)
        cash = []
        for ii in per.groupby("year").indices.values():
            denom = w[:, ii].sum(axis=1)
            cash.append(
                (w[:, ii] @ per.halfedge.values[ii]) / np.where(denom, denom, np.nan)
            )
        pu = np.nanquantile(np.mean(cash, axis=0), [0.025, 0.975])
        bu = np.quantile(block, [0.025, 0.975]) if len(annual) > 1 else [np.nan, np.nan]
        row = dict(
            lg=lg,
            key=key,
            players=hist.unit.nunique(),
            n=hist.groupby(["year", "unit"]).ngroups,
            years=hist.year.nunique(),
            **a,
            **errors,
            **matched,
            equalN=match.groupby(["year", "unit"]).ngroups,
            edgeL=bu[0],
            edgeH=bu[1],
            epL=pu[0],
            epH=pu[1],
        )
        for subset, tag in [(clean, "clean"), (r, "all"), (r[r.year <= 2022], "four")]:
            row[tag + "N"] = subset.groupby(["year", "unit"]).ngroups
            for metric, val in avg(subset, core).items():
                row[tag + metric] = val
        # Derive the remaining-value share on the same entry purchases.
        row["earnedShare"] = a.paid / a.gross if a.gross else np.nan
        # Remove the three biggest individual favorable drivers from either side.
        test = hist.copy()
        for deletion in range(3):
            if len(test) < 3:
                break
            t = test.assign(w=1 / test.groupby(["year", "unit"]).unit.transform("size"))
            t.w /= t.groupby("year").unit.transform("nunique")
            impact = t.w * t.halfedge
            impacts = (
                impact.groupby(t.unit)
                .sum()
                .add(impact.groupby(t.id2).sum(), fill_value=0)
            )
            k = (impacts * np.sign(a.halfedge)).idxmax()
            test = test[(test.unit != k) & (test.id2 != k)]
            if deletion == 0:
                row["trimOne"] = avg(test, core).halfedge
        row["trim"] = avg(test, core).halfedge
        row["trimPaid"] = avg(test, core).paidedge
        # Actual, unadjusted win from choosing the model rather than the market.
        broader = matches(z[z.year <= 2021], key, True)
        row["marketBook"] = score(broader).get("dollars")
        book = matches(z[z.year <= 2021], key, True, "price_model")
        row.update(score(book))
        # Keep the two original sides distinct when reporting individual error.
        # Positive advantage means the model is closer in aggregate.
        row["meanAdvantage"] = abs(a.priceBias) - abs(a.modelBias)
        row.update(
            {
                "market_" + k: v
                for k, v in score(book, "alt").items()
                if k in ["lo", "hi", "plo", "phi"]
            }
        )
        out.append(row)
    return pd.DataFrame(out)


if __name__ == "__main__":
    import sys

    if "--extract" in sys.argv:
        cache()
    for fn, tag in [(snapshot, "current"), (analyse, "history")]:
        pd.concat([fn(lg) for lg in ["sf", "1qb"]]).to_csv(
            HERE / f"explicit_{tag}.csv", index=False, float_format="%.4f"
        )
