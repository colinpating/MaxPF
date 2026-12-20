"""Aggregate-only tables for TRADES-LIFETIME. No standalone or pooled trade IDs."""

import numpy as np
import pandas as pd
from scipy.stats import ttest_1samp

from inference import holm, seasonal, whole
from trade_results import FORMATS, TYPES, T, clustered, mu

ENDS = ["market_end", "model_end", "half", "cash3"]
SIGNALS = ["disagree", "full_call"]


def calls(book, lg, typ):
    g = book[book.lg.eq(lg)]
    if typ == "full_call":
        d = g[g.full * g.market < 0].copy()
        d["sign"] = np.sign(d.full)
    else:
        d = g[g.types.map(lambda x: typ in x)].copy()
        d["sign"] = d.types.map(lambda x: 1 - 2 * x[typ])
    if typ == "disagree":
        assert np.all(d.sign == np.sign(d["first"]))
    return d.sort_values(["year", "root", "date", "id"]).reset_index(drop=True)


def report(d, end, intervals=True, settled=False):
    a = d[d[end].notna()].copy().reset_index(drop=True)
    if a.empty:
        return {"trades": 0, "p": 1.0}
    a["net"] = (a.sign * a[end]).round(8)
    a["hit"] = 50 + 50 * np.sign(a.net)
    seasons = seasonal(a)
    players = len({k for k in a.identities.explode() if k.startswith("00-")})
    row = {
        "trades": len(a),
        "years": len(seasons),
        "histories": a.root.nunique(),
        "players": players,
        "wins": (a.net > 0).sum(),
        "ties": (a.net == 0).sum(),
        "p": ttest_1samp(seasons, 0).pvalue
        if len(seasons) > 1 and seasons.std() > 0
        else 1.0,
    }
    for name in ["net", "hit"]:
        q = a.assign(net=a[name])
        v = seasonal(q)
        row[name] = v.mean()
        row[name + "_raw"] = q.net.mean()
        row[name + "_lo"], row[name + "_hi"] = whole(v)
        if intervals:
            for mode in (
                ["league", "asset", "resolved"] if settled else ["league", "asset"]
            ):
                sample = q if mode != "resolved" else q.assign(identities=q.settled)
                bounds, omitted = clustered(sample, player=mode != "league")
                row[name + "_" + mode + "_lo"], row[name + "_" + mode + "_hi"] = bounds
                row[mode + "_lost"] = omitted
    row["small"] = len(a) < 30 or row["histories"] < 10
    row["sparse"] = (
        len(seasons) < 4
        or players < 20
        or any(v > 0.01 for k, v in row.items() if k.endswith("_lost"))
    )
    return row


def family(book):
    records = []
    for end in ENDS:
        batch = []
        for lg in FORMATS:
            for typ in TYPES:
                d = calls(book, lg, typ)
                r = report(d, end, settled=typ == "disagree")
                batch.append(dict(end=end, lg=lg, group=typ, **r))
            print(end, lg, batch[-1]["trades"], batch[-1]["net"], flush=True)
        for row, p in zip(batch, holm([b["p"] for b in batch]), strict=True):
            row["holm"] = p
            row["grade"] = "Provisional"
        records += batch
    return pd.DataFrame(records)


def transitions(g, old, end):
    for i, a in enumerate(("market", "tie", "model")):
        for j, b in enumerate(("market", "tie", "model")):
            yield (
                f"{a}_{b}",
                int(
                    (
                        (np.sign(g.sign * g[old]) == i - 1)
                        & (np.sign(g.sign * g[end]) == j - 1)
                    ).sum()
                ),
            )


def details(book):
    checks, annual, flips = [], [], []
    for lg in FORMATS:
        for typ in SIGNALS:
            d = calls(book, lg, typ)
            q = d[d.market_end.notna()].copy()

            def add(k, s, end, ci=False, lg=lg, typ=typ):
                row = report(s, end, intervals=ci)
                checks.append(dict(lg=lg, group=typ, sample=k, end=end, **row))
                return checks[-1]

            r = add("original", d, "real")
            if typ == "disagree":
                n, h, m = {"sf": (472, 69.872, 76.464), "1qb": (141, 37.65, -10.713)}[
                    lg
                ]
                assert (
                    r["trades"] == n
                    and abs(r["hit"] - h) < 0.01
                    and abs(r["net"] - m) < 0.01
                )
            add("complete cash", d, "cash")
            add("complete cash 3+ on marked pairs", q, "cash3")
            add("later cash", q.assign(later=q.cash - q.early), "later")
            for end in ("real", "early", "cash", "dp", "mv", "redrawn", "low", "high"):
                add("matched", q, end)
            for end in ENDS:
                if typ == "full_call":
                    add("complete", d, end, True)
                a = d[d[end].notna()].copy()
                for k, s in {
                    "entered": a[a.future == 0],
                    "remove missing model": a[a.missing_model == 0],
                    "remove missing DP": a[a.missing_dp == 0],
                    "remove either": a[(a.missing_model + a.missing_dp) == 0],
                    "all within5": a[a.ratio.le(1.05)],
                    "all within2.5": a[a.ratio.le(1.025)],
                    "players only": a[
                        a.kind.map(lambda x: all("Pick" not in side for side in x))
                    ],
                    "single5": a[a.singles & a.ratio.le(1.05)],
                    "single2.5": a[a.singles & a.ratio.le(1.025)],
                    "both forecasts": a[a.full * a["first"] > 0],
                    "opposite forecasts": a[a.full * a["first"] < 0],
                    "2023 onward": a[a.year >= 2023],
                }.items():
                    add(k, s, end)
                a["delta"] = a[end] - a.real
                add("change from old " + end, a, "delta")
                a["net"] = a.sign * a[end]
                a["hit"] = 50 + 50 * np.sign(a.net)
                total = seasonal(a)
                omitted = [
                    seasonal(a[a.root != history]) for history in a.root.unique()
                ]
                valid = [v.mean() for v in omitted if len(v) == len(total)]
                incl = [v.mean() for v in omitted if len(v) > 0]
                r = add("influence", a, end)
                r.update(
                    league_min=min(incl),
                    league_max=max(incl),
                    lost_block=len(omitted) - len(valid),
                    year_min=min(total.drop(y).mean() for y in total.index),
                    year_max=max(total.drop(y).mean() for y in total.index),
                )
                if end == "market_end":
                    # An early year can rest on a single deal or league. Rebalance after deletion.
                    removed = [seasonal(a.drop(index=i)).mean() for i in a.index]
                    r.update(deal_min=min(removed), deal_max=max(removed))
                    lost = a[(a.sign * a.real > 0) & (a.net < 0)]
                    r.update(
                        lost_before_mark=(lost.sign * lost.cash < 0).sum(),
                        full_already_opposite=(lost.sign * lost.full < 0).sum(),
                        full_missing=lost.full.isna().sum(),
                        lost_under_both=(lost.sign * lost.model_end < 0).sum(),
                    )
                # Missing rights never assigned points. Extreme win bounds keep original weights.
                z = d if end != "cash3" else d[d.n >= 3]
                wins = 50 + 50 * np.sign(z.sign * z[end])
                miss = mu(z, wins.isna())
                known = mu(z, (z.sign * z[end]).fillna(0.0))
                r.update(
                    unknown_weight=miss,
                    break_even=-known / miss if miss else np.nan,
                    bound_min=mu(z, wins.fillna(0)),
                    bound_max=mu(z, wins.fillna(100)),
                )
                for y, b in a.groupby("year"):
                    annual.append(
                        {
                            "lg": lg,
                            "group": typ,
                            "end": end,
                            "year": y,
                            "trades": len(b),
                            "histories": b.root.nunique(),
                            "hit": mu(b, b.hit),
                            "margin": mu(b, b.net),
                            "original": mu(b, b.sign * b.real),
                            "first": mu(b, b.sign * b.early),
                            "cash": mu(b, b.sign * b.cash),
                        }
                    )
                for start, finish in [("real", end), ("real", "cash"), ("cash", end)]:
                    flips.append(
                        dict(
                            lg=lg,
                            group=typ,
                            end=end,
                            start=start,
                            finish=finish,
                            **dict(transitions(a, start, finish)),
                        )
                    )
    return pd.DataFrame(checks), pd.DataFrame(annual), pd.DataFrame(flips)


def run():
    book = pd.read_pickle(T / "settled-private.pkl")
    directory = T / "lifetime-summary"
    directory.mkdir(exist_ok=True)
    for label, frame in zip(["checks", "annual", "flips"], details(book), strict=True):
        frame.to_csv(directory / f"{label}.csv", index=False, float_format="%.6f")
    family(book).to_csv(directory / "family.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    run()
