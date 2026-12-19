"""Private two-sided output and an exact check of the earlier one-for-one DP signal."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
from panels import ROLES, markets
from trade_cache import T


def earlier_lead(lg, q):
    """Re-apply the old signal, dates, position scoring and 5% limit. No new grade."""
    folder = Path(os.environ["D"]) / "run"
    ids = pd.read_csv(folder / "ids.csv", low_memory=False)
    aug, _, _, _ = markets(folder, ids, lg)
    model = pd.concat(pd.read_parquet(folder / f"model-{p}.parquet") for p in ROLES)
    counts = []
    for y, d in aug.items():
        if y > 2025:
            continue
        a = d.head(180)
        m = model[model.t.eq(y - 1) & model.lg.eq(lg)].set_index("player_id")
        h = a[a.entry < y].join(m[["total"]], how="inner", validate="1:1")
        score = h.price.rank(ascending=False) - h.total.rank(ascending=False)
        for r in q[
            q.singles
            & q.eligible.eq("two")
            & q.date.dt.year.eq(y)
            & q.date.dt.month.between(9, 11)
        ].itertuples():
            if r.alt or r.stale or not r.ratio <= 1.05:
                continue
            p, qb = r.identities
            if p not in score or qb not in score or score[p] == score[qb]:
                continue
            if "TE" in [h.loc[p, "pos"], h.loc[qb, "pos"]] and not np.isclose(
                r.tep + r.ppr, 1 if lg == "sf" else 0.5
            ):
                continue
            counts.append((r.real0 - r.real1) * np.sign(score[p] - score[qb]))
    mature = [v for v in counts if np.isfinite(v)]
    return {
        "exchanges": len(counts),
        "mature": len(mature),
        "won": sum(v > 0 for v in mature),
        "tied": sum(v == 0 for v in mature),
    }


def private_ledger(raw):
    """Keep all dates and unrounded dollar totals outside Git. No manager keys or names."""
    cols = [
        "lg",
        "own",
        "date",
        "year",
        "n",
        "teams",
        "bench",
        "roster",
        "ir",
        "taxi",
        "ppr",
        "tep",
        "eligible",
        "startup",
        "pending",
        "waiting",
        "stale",
        "alt",
    ]
    out = raw[cols].copy()
    out["group"] = np.where(
        raw.own, np.where(raw.lg == "sf", "Super Dynasty", "Die Nasty"), "Other"
    )
    out["base"] = raw.when.map(lambda x: x[1])
    out["week"] = raw.when.map(lambda x: x[2])
    out["end"] = np.where(out.n > 0, 2025, np.nan)
    for i, side in enumerate(("A", "B")):
        out[f"assets_{side}"] = raw.details.map(
            lambda pair, i=i: " + ".join(pair[i]) if len(pair) > i else ""
        )
        out[f"types_{side}"] = raw.types.map(
            lambda tag, i=i: (
                ",".join(k for k, v in tag.items() if v == i)
                if isinstance(tag, dict)
                else ""
            )
        )
    for k, label in [
        ("first", "projected_first_usd"),
        ("real", "realized_first_usd"),
        ("full", "projected_five_usd"),
        ("market", "market_points"),
        ("matched", "projected_observed_window_usd"),
        ("allcash", "realized_observed_window_usd"),
        ("proxyFirst", "startup_proxy_usd"),
        ("proxyMarket", "startup_proxy_points"),
    ]:
        for i, side in enumerate(("A", "B")):
            out[f"{label}_{side}"] = raw[k + str(i)]
        out[f"{label}_net_A"] = raw[k + "0"] - raw[k + "1"]
    out.loc[out.own].sort_values("date").to_csv(
        T / "owner.csv", index=False, float_format="%.3f"
    )
    out.sort_values("date").to_csv(
        T / "comparisons.csv", index=False, float_format="%.3f"
    )
