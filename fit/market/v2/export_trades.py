"""Desk view of TRADES-LIFETIME. Publish only aggregates and role-only examples."""

import json
import confidence_cards

import numpy as np
import pandas as pd

from trade_lifetime_stats import calls
from trade_results import FORMATS, HERE, T, TYPES, mu

DIRECTORY = HERE / "trades_lifetime"
ALLOWED = {"QB", "RB", "WR", "TE", "Pick"}


def published(lg, key, end):
    if key == "full_call":
        frame = pd.read_csv(DIRECTORY / "checks.csv")
        frame = frame[frame["sample"].eq("complete")]
    else:
        frame = pd.read_csv(DIRECTORY / "family.csv")
    return frame.loc[frame.lg.eq(lg) & frame.group.eq(key) & frame.end.eq(end)].squeeze(
        axis=0
    )


def sides(d, values):
    a = mu(d, values[0].where(d.sign == 1, values[1]))
    b = mu(d, values[1].where(d.sign == 1, values[0]))
    return {"sideA": round(a, 5), "sideB": round(b, 5)}


def example(d, typ, seen):
    # Use the earliest complete, non-owner, direct comparison. No dates, names,
    # ranks, IDs, pick slots, transactions or raw row metadata in the output.
    for r in d.itertuples():
        if (
            r.id in seen
            or r.own
            or r.pending
            or r.alt
            or r.stale
            or not np.isfinite(r.full)
        ):
            continue
        item = {"type": typ, "seasons": int(r.n)}
        for name, j in (("teamA", int(r.sign < 0)), ("teamB", int(r.sign > 0))):
            assert set(r.kind[j]) <= ALLOWED
            cash = getattr(r, f"cash{j}")
            item[name] = {
                "received": sorted(r.kind[j]),
                "opening": round(getattr(r, f"full{j}"), 2),
                "real": round(cash, 2),
                "left": round(getattr(r, f"mv{j}"), 2),
                "marketLeft": round(getattr(r, f"dp{j}"), 2),
            }
        seen.add(r.id)
        return item
    raise ValueError(typ)


def build(book, lg):
    audit = confidence_cards.read(lg, "trade")
    rows, examples, seen = {}, [], set()
    for key in ["full_call", *TYPES]:
        group = calls(book, lg, key)
        d = group.dropna(subset=["model_end"])
        r = published(lg, key, "model_end")
        market = published(lg, key, "market_end")
        assert len(d) == r.trades == market.trades
        if not len(d):
            assert (lg, key) == ("1qb", "qb")
            continue
        assert (d.year + d.n == 2026).all() and (d.n > 0).all()
        assert (d.sign.abs() == 1).all()
        amounts = {
            "real": sides(d, [d.cash0, d.cash1]),
            "left": sides(d, [d.mv0, d.mv1]),
            "marketLeft": sides(d, [d.dp0, d.dp1]),
        }
        net = mu(d, d.sign * d.model_end)
        alt = mu(d, d.sign * d.market_end)
        assert abs(r.net - net) < 1e-6 and abs(market.net - alt) < 1e-6
        row = {
            "grade": audit[key]["grade"],
            "audit": audit[key],
            "n": len(d),
            "excluded": len(group) - len(d),
            "histories": int(r.histories),
            "years": int(r.years),
            "small": bool(r.small),
            "sparse": bool(r["sparse"]),
            "margin": float(r.net),
            "cash": round(mu(d, d.sign * d.cash), 6),
            "market": float(market.net),
            "winPct": float(r.hit),
            "rawWinPct": float(r.hit_raw),
            "rawMargin": float(r.net_raw),
            "sides": amounts,
            "season95": [float(r.net_lo), float(r.net_hi)],
            "league95": [float(r.net_league_lo), float(r.net_league_hi)],
            "player95": [float(r.net_asset_lo), float(r.net_asset_hi)],
        }
        rows[key] = row
        if key in ("full_call", "consolidation", "picks", "contender"):
            examples.append(example(d, key, seen))
    return {
        "format": lg,
        "asOf": "2026-12-20",
        "through": 2025,
        "close": "2026-08-28",
        "discount": 0.08,
        "basis": "model_end",
        "types": rows,
        "examples": examples,
    }


if __name__ == "__main__":
    raw = pd.read_pickle(T / "settled-private.pkl")
    for league in FORMATS:
        text = json.dumps(build(raw, league), allow_nan=False, indent=1)
        (HERE / f"trades-{league}.json").write_text(text + "\n")
