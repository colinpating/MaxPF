"""Dated comparisons, matching first and valuing outcomes only after matching."""

import os
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
from annual import DATES, TABLES
from calibration import KEY, ci, effect, summarize, weights


def norm(name):
    clean = (
        unicodedata.normalize("NFKD", name.lower()).encode("ascii", "ignore").decode()
    )
    clean = re.sub(r"[.']", "", clean.strip())
    clean = re.sub(r" (jr|sr|ii|iii|iv|v)$", "", clean)
    key = re.sub("[^a-z]", "", clean)
    return {
        "hollywoodbrown": "marquisebrown",
        "gabedavis": "gabrieldavis",
        "kenwalker": "kennethwalker",
        "mitchelltrubisky": "mitchtrubisky",
        "gregorydulcich": "gregdulcich",
    }.get(key, key)


def unique(p, key):
    q = p.dropna(subset=[key, "player_id"])[[key, "player_id"]].drop_duplicates()
    return q[~q.duplicated(key, keep=False)].set_index(key).player_id


def inputs(path):
    names = pd.read_parquet(
        Path(os.environ["RAW"]) / "players.parquet", columns=["gsis_id", "display_name"]
    )
    ids = pd.read_csv(
        path / "dp/ids.csv",
        usecols=["gsis_id", "fantasypros_id", "name"],
        low_memory=False,
    ).rename(columns={"gsis_id": "player_id"})
    ids["id"] = pd.to_numeric(ids.fantasypros_id, errors="coerce")
    fpecr = pd.read_parquet(
        path / "dp/db_fpecr.parquet",
        columns=["scrape_date", "ecr_type", "player", "pos", "ecr", "id"],
    )
    fpecr = fpecr[
        fpecr.scrape_date.isin(DATES.values())
        & fpecr.pos.isin(["QB", "TE", "RB", "WR"])
        & fpecr.ecr_type.isin(["dsf", "do"])
    ].copy()
    fpecr["player_id"] = pd.to_numeric(fpecr.id, errors="coerce").map(unique(ids, "id"))
    aliases = pd.concat(
        [
            ids[["player_id", "name"]],
            names.rename(columns={"gsis_id": "player_id", "display_name": "name"}),
            fpecr[["player_id", "player"]].rename(columns={"player": "name"}),
        ]
    ).dropna()
    aliases["alias"] = aliases.name.map(norm)
    return fpecr, aliases


def match(path, lg, ecr, aliases):
    ktc = pd.read_csv(path / f"ktc/{lg}.csv", index_col="Date")
    a = pd.read_parquet(path / f"dated_{lg}_live.parquet").rename(columns={"f": "live"})
    b = pd.read_parquet(path / f"dated_{lg}_raw.parquet")
    pd.testing.assert_frame_equal(
        a.drop(columns=["live", "price5"]), b.drop(columns=["f", "price5"])
    )
    a.rename(columns={"price5": "live5"}, inplace=True)
    a["raw5"] = b.price5
    a["raw"] = b.f
    data = []
    for t, date in DATES.items():
        base = a[a.t == t]
        ix = base[base.h == 1].set_index("player_id").pos
        ids = unique(aliases[aliases.player_id.isin(ix.index)], "alias")
        dp = ecr[
            (ecr.scrape_date == date)
            & (ecr.ecr_type == ("dsf" if lg == "sf" else "do"))
        ].copy()
        dp["player_id"] = dp.player_id.fillna(dp.player.map(norm).map(ids))
        dp["dp"] = 10500 * np.exp(-0.0235 * dp.ecr)
        dp = dp[dp.player_id.isin(ix.index)]
        k = ktc.loc[date].dropna().rename("ktc").rename_axis("player").reset_index()
        k = k[~k.player.str.match(r"^\d{4} ")]
        k["player_id"] = k.player.map(norm).map(ids)
        k = k.dropna(subset=["player_id"])
        assert (
            not dp.player_id.duplicated().any() and not k.player_id.duplicated().any()
        )
        print(
            lg,
            t,
            len(ix),
            len(dp),
            len(k),
            len(set(dp.player_id) & set(k.player_id)),
            flush=True,
        )
        data.append(
            base.join(dp.set_index("player_id").dp, on="player_id").join(
                k.set_index("player_id").ktc, on="player_id"
            )
        )
    return pd.concat(data, ignore_index=True)


def window(a, h, cols):
    d = a[a.h <= h]
    z = summarize(d, ["v", *TABLES])
    return z.merge(d[d.h == 1][KEY + cols], on=KEY, validate="1:1")


def shares(g, k, x):
    # A tied group straddling a cutoff contributes its mean per slot.
    a = g.sort_values(k, ascending=False)
    vals = a.groupby(k)[x].transform("mean").to_numpy()
    return (
        np.add.reduceat(np.r_[vals, 0.0], [0, 12, 36, 72, min(150, len(vals))])
        / vals.sum()
    )


def lin(a, names, ret="v"):
    return np.linalg.lstsq(
        np.column_stack([np.ones(len(a)), a[names]]), a[ret], rcond=None
    )[0]


def beta(a, x):
    z = a[[x, "v"]] - a.groupby("t")[[x, "v"]].transform("mean")
    m = pd.DataFrame({"xy": z[x] * z.v, "xx": z[x] ** 2}).groupby(a.t).sum().to_numpy()
    draws = weights(len(m)) @ m
    lo, hi = ci(draws[:, 0] / draws[:, 1])
    return {"slope": m[:, 0].sum() / m[:, 1].sum(), "slo": lo, "shi": hi}


def describe(a, cols):
    cols = [*cols, "live5", "raw5"]
    d = window(a, 5, cols)
    for t, g in d.groupby("t"):
        assert len(g) > 72
        for k in [*TABLES, *cols]:
            row = {
                "t": t,
                "n": len(g),
                "key": k,
                "rho": g[k].corr(g.v, method="spearman"),
            }
            for name, x in [("price", k), ("return", "v")]:
                row.update({name + str(j): v for j, v in enumerate(shares(g, k, x))})
            yield row


def forecasts(a, cols, mode):
    # No same-season labels at December. Require an older complete window
    # of the very same length for every training origin.
    for t in DATES:
        h = 1 if mode == "next" else 2025 - t
        if min(DATES) + h >= t:
            continue
        tr = window(a[a.t + h < t], h, cols)
        te = window(a[a.t == t], h, cols)
        assert tr.t.max() + h < t
        keys = [*TABLES, *cols]
        rate = tr.v.sum() / tr[keys].sum()
        tr[keys] *= rate
        te[keys] *= rate
        for k in TABLES:
            intercept, slope = lin(tr, [k])
            te[k + "_ols"] = intercept + slope * te[k]
            for c in cols:
                zero, ours, market = lin(tr, [k, c])
                te[k + "_" + c] = zero + ours * te[k] + market * te[c]
        yield te


def score(frame, cols):
    for k in [*TABLES, *cols]:
        yield dict(key=k, **beta(frame, k), **effect(frame, "live", k))
    for k in TABLES:
        for c in cols:
            d = frame[[k, c, "v"]] - frame.groupby("t")[[k, c, "v"]].transform("mean")
            _, ours, mkt = lin(d, [k, c])
            old = k + "_ols"
            new = k + "_" + c
            # Spread on the same names in the top and bottom quartiles
            # of the native forecast. No realized outcomes used to rank.
            ix = frame.groupby("t")[k].rank(pct=True)

            def spread(x, ix=ix):
                return frame.loc[ix > 0.75, x].mean() - frame.loc[ix <= 0.25, x].mean()

            yield dict(
                key=new,
                ours=ours,
                market=mkt,
                spread=spread(old),
                combined=spread(new),
                **effect(frame, old, new),
            )


def rerank(g, order, distribution, total):
    # The forecast budget and player set stay fixed. Break ties by assigning
    # their average slot value, independent of the eventual outcomes.
    ranked = g[order].sort_values(ascending=False)
    vals = np.sort(g[distribution].values)[::-1]
    values = pd.Series(vals * total / vals.sum(), index=ranked.index)
    return values.groupby(ranked).transform("mean").reindex(g.index)


def player_interval(frame, old, new):
    # Same paired comparison conditional on the realized price maps,
    # keeping each player's entire run together instead of each date.
    losses = (frame[[old, new]].sub(frame.v, axis=0) ** 2).assign(n=1)
    by_id = losses.groupby(frame.player_id).sum().values
    n = len(by_id)
    draws = (
        np.random.default_rng(744).multinomial(n, np.full(n, 1 / n), size=10000) @ by_id
    )
    return ci(np.sqrt(draws[:, 1] / draws[:, 2]) - np.sqrt(draws[:, 0] / draws[:, 2]))


def swaps(a, cols):
    d = window(a, 5, cols)
    for k in TABLES:
        for c in cols:
            rows = []
            for _, g in d.groupby("t"):
                total = g[k].sum()
                rows.append(
                    g.assign(
                        shape=rerank(g, k, c, total),
                        rankonly=rerank(g, c, k, total),
                        both=rerank(g, c, c, total),
                    )
                )
            x = pd.concat(rows)
            for new in ["shape", "rankonly", "both"]:
                for part, z in [
                    ("all", x),
                    ("full", x[x.t == 2020]),
                    ("recent", x[x.t > 2020]),
                ]:
                    result = dict(
                        key=k,
                        market=c,
                        swap=new,
                        part=part,
                        **beta(z, new),
                        **effect(z, k, new),
                    )
                    if part == "all" and c == "ktc" and new == "shape":
                        result["playerlo"], result["playerhi"] = player_interval(
                            z, k, new
                        )
                        loss = z[[k, new]].sub(z.v, axis=0) ** 2
                        years = loss.groupby(z.t).mean()
                        result["worse"] = (years[new] > years[k]).sum()
                    if part == "full":
                        for key in ["lo", "hi", "slo", "shi"]:
                            result[key] = np.nan
                    yield result


def run(path):
    ecr, aliases = inputs(path)
    rows = []
    tests = []
    shape = []
    for lg in ["sf", "1qb"]:
        a = match(path, lg, ecr, aliases)
        for sample, cols in [
            ("common", ["dp", "ktc"]),
            ("broader", ["dp"]),
            ("positive", ["dp", "ktc"]),
            ("young", ["dp", "ktc"]),
        ]:
            d = a.dropna(subset=cols)
            if sample == "positive":
                d = d[d.ktc > 0]
            if sample == "young":
                d = d[d.exp <= 1]
            meta = {"lg": lg, "sample": sample}
            shape.extend({**meta, **row} for row in swaps(d, cols))
            if sample != "young":
                rows.extend({**meta, **row} for row in describe(d, cols))
            for mode in ("next", "prefix"):
                f = pd.concat(forecasts(d, cols, mode), ignore_index=True)
                tests.extend({**meta, "mode": mode, **row} for row in score(f, cols))
    pd.DataFrame(rows).to_csv(path / "ranks.csv", index=False)
    pd.DataFrame(shape).to_csv(path / "shape.csv", index=False)
    pd.DataFrame(tests).to_csv(path / "market.csv", index=False)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
