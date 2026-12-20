"""Paired, season-balanced inference. No transaction records or identifiers in the exports."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from inference import SEED, B, groups, holm, limits, seasonal, whole
from scipy.stats import ttest_1samp
from trade_audit import earlier_lead, private_ledger
from trade_cache import T

HERE = Path(__file__).resolve().parent
FORMATS = ("sf", "1qb")
TYPES = {
    "consolidation": "Single best asset vs two or three",
    "picks": "Picks vs players",
    "younger": "Younger by at least three years",
    "qb": "QB received in superflex",
    "te": "TE received in a premium league",
    "rb": "RB vs WR",
    "contender": "Top third vs bottom third",
    "drop": "Bought after a 20% decline",
    "disagree": "First-season model pick vs market pick",
}
SIDES = ["real", "first", "market", "redraw", "matched", "allcash", "full"]


def complete(d, *cols):
    return d[[c + j for c in cols for j in "01"]].notna().all(axis=1)


def margin(d, name):
    return (d[name + "0"] - d[name + "1"]).round(8)


def mu(d, v):
    return float(seasonal(d.assign(net=v)).mean()) if len(d) else np.nan


def hit_intervals(d, success):
    if d.empty:
        return {}
    q = d.assign(net=100 * success).sort_values(["year", "root"])
    out = {"winSeason95": whole(seasonal(q))}
    if q.root.nunique() > 1:
        out["winLeague95"], out["winLeagueOmitted"] = clustered(q)
    return out


def rates(d, signal="first", actual="real", *, intervals=False):
    available = d[complete(d, signal, actual)].copy()
    side = np.sign(margin(available, signal))
    q = available[side.ne(0)]
    edge = side.loc[q.index] * margin(q, actual)
    success = 0.5 + 0.5 * np.sign(edge)
    return {
        **(hit_intervals(q, success) if intervals else {}),
        "projectedSpread": mu(q, margin(q, signal).abs()),
        "n": len(q),
        "noCall": len(available) - len(q),
        "wins": int((edge > 0).sum()),
        "tiedOutcomes": int(edge.eq(0).sum()),
        "winPct": 100 * mu(q, success),
        "rawPct": 100 * success.mean(),
        "margin": mu(q, edge),
        "season95": whole(seasonal(q.assign(net=edge))) if len(q) else None,
    }


def forecasts(d, *, intervals=False):
    return {
        "model": rates(d, intervals=intervals),
        "market": rates(d, "market", intervals=intervals),
        "fullPrice": rates(d, "full"),
        "modelOverObserved": rates(d, "matched", "allcash"),
        "marketOverObserved": rates(d, "market", "allcash"),
    }


def orient(g, typ):
    d = g.loc[g.types.map(lambda a: typ in a)].copy()
    reverse = d.types.map(lambda x: x[typ] == 1).astype(bool)
    for k in SIDES:
        cols = [k + "0", k + "1"]
        d.loc[reverse, cols] = d.loc[reverse, cols[::-1]].to_numpy()
    return d


def clustered(d, player=False, draws=B):
    # d sorted by season and root. A re-traded asset has a single bootstrap count.
    rng = np.random.default_rng(SEED)
    starts, first = groups(d)
    net = d.net.to_numpy()
    if player:
        codes, keys = pd.factorize(d.identities.explode(), sort=True)
        assert (codes >= 0).all()
        at = np.r_[0, d.identities.str.len().cumsum().values[:-1]]
    else:
        codes, keys = pd.factorize(d.root.iloc[starts], sort=True)
        values = np.add.reduceat(net, starts) / np.diff(np.r_[starts, len(d)])
    n = len(keys)
    samples = []
    for step in range(0, draws, 200):
        weight = rng.multinomial(n, np.full(n, 1 / n), size=min(draws - step, 200))[
            :, codes
        ]
        if player:
            mult = np.multiply.reduceat(weight.astype(float), at, axis=1)
            mass = np.add.reduceat(mult, starts, axis=1)
            values = np.add.reduceat(mult * net, starts, axis=1) / np.maximum(1, mass)
            weight = (mass > 0).astype(float)
        den = np.add.reduceat(weight, first, axis=1)
        sums = np.add.reduceat(weight * values, first, axis=1)
        samples.append((sums / np.where(den, den, np.nan)).mean(axis=1))
    v = np.concatenate(samples)
    return limits(v), 1 - np.isfinite(v).mean()


def describe(d, val="real"):
    d = d[complete(d, val)]
    if not len(d):
        return {"n": 0}
    z = margin(d, val)
    b = seasonal(d.assign(net=z))
    return {
        "n": len(d),
        "histories": d.root.nunique(),
        "seasons": len(b),
        "margin": b.mean(),
        "season95": whole(b),
        "winPct": 50 + 50 * mu(d, np.sign(z)),
        "ties": int(z.eq(0).sum()),
        "rawMargin": z.mean(),
        "rawWinPct": 50 + 50 * np.sign(z).mean(),
    }


def side_prices(d):
    def pair(k):
        q = d[complete(d, k)]
        return {"n": len(q), "sideA": mu(q, q[k + "0"]), "sideB": mu(q, q[k + "1"])}

    return {
        k: pair(k) for k in ["first", "market", "real", "matched", "allcash", "full"]
    }


def counts(q):
    return {str(k): int(n) for k, n in q.value_counts().sort_index().items()}


def infer(d):
    if not len(d):
        return {
            "p": 1,
            "n": 0,
            "grade": "Provisional",
            "limits": ["no eligible trades"],
        }
    d = d.sort_values(["year", "root", "date", "id"]).copy().reset_index(drop=True)
    d["net"] = margin(d, "real")
    v = seasonal(d)
    n = len(v)
    raw = ttest_1samp(v, 0).pvalue if n > 1 and v.std() > 0 else 1.0
    league, lmissing = clustered(d)
    player, pmissing = clustered(d, True)
    known = {p for p in d.identities.explode() if p.startswith("00-")}
    later = describe(d, "allcash")
    annual = {
        int(y): {"trades": len(x), "roots": x.root.nunique(), "margin": v[y]}
        for y, x in d.groupby("year")
    }
    return dict(
        **describe(d),
        players=len(known),
        p=raw,
        bySeason=annual,
        horizons=counts(d.n),
        league95=league,
        player95=player,
        leagueOmitted=lmissing,
        playerOmitted=pmissing,
        leaveOneOutMin=((v.sum() - v) / (n - 1)).min() if n > 1 else np.nan,
        redraw=mu(d, margin(d, "redraw")),
        allObserved=later,
        entered=describe(d[~d.pending]),
        eventuallyEntered=describe(d[~d.waiting], "allcash"),
        playerOnly=describe(
            d[d.kind.map(lambda pair: all("Pick" not in leg for leg in pair))]
        ),
        currentDP=describe(d[~d.alt & ~d.stale]),
        within5=describe(d[d.ratio <= 1.05]),
        within2_5=describe(d[d.ratio <= 1.025]),
        single5=describe(d[d.singles & d.ratio.le(1.05)]),
        single2_5=describe(d[d.singles & d.ratio.le(1.025)]),
        sides=side_prices(d),
        predictions=forecasts(d, intervals=True),
        **hit_intervals(d, 0.5 + 0.5 * np.sign(d.net)),
    )


def grade(r, k):
    if not r["n"]:
        return
    provisional = []
    fail = []
    if k in ("consolidation", "younger", "disagree"):
        provisional.append("prior search")
    if r["seasons"] < 4 or r["players"] < 20:
        provisional.append("short history or too few players")
    if r["leagueOmitted"] > 0.01:
        provisional.append("sparse league blocks")
    if r["playerOmitted"] > 0.01:
        provisional.append("sparse asset blocks")
    if r["margin"] <= 0:
        fail.append("direction")
    if not r["holm"] <= 0.05:
        fail.append("Holm")
    for key in ("league95", "season95", "player95"):
        if not r[key][0] > 0:
            fail.append(key)
    if not r["leaveOneOutMin"] > 0:
        fail.append("season stability")
    if not r["redraw"] > 0:
        fail.append("redraw")
    for check in ["allObserved", "within2_5", "single2_5"]:
        if r[check]["n"] and r[check]["season95"][1] < 0:
            fail.append(check)
    r["small"] = r["n"] < 30 or r["histories"] < 10
    r["grade"] = "Provisional" if provisional else ("Low" if fail else "Medium")
    r["limits"] = provisional + fail


def examples(d):
    out = []
    for _, r in d.iterrows():
        if (
            r.n > 5
            or r.pending
            or r.alt
            or r.stale
            or not r.types
            or not np.isfinite(r.matched0 + r.matched1 + r.allcash0 + r.allcash1)
        ):
            continue
        focus = next(
            (k for k in TYPES if k in r.types and k not in {a["type"] for a in out}),
            None,
        )
        if not focus:
            continue
        row = {"label": f"Example {len(out) + 1}", "type": focus, "seasons": int(r.n)}
        for label, j in [("teamA", r.types[focus]), ("teamB", 1 - r.types[focus])]:
            row[label] = dict(
                received=sorted(r.kind[j]),
                marketSharePct=round(
                    100 * r["market" + str(j)] / (r.market0 + r.market1)
                ),
                **{
                    k: round(r[k + str(j)])
                    for k in ("first", "real", "matched", "allcash")
                },
            )
        out.append(row)
        if len(out) == 4:
            break
    return out


def ledger(q):
    x = q[q.eligible == "two"].copy()
    mature = x[x.n > 0]
    realized = mature[complete(mature, "real")]
    both = x[complete(x, "first", "market")]
    primary = realized[complete(realized, "first", "market")].copy()
    assert not primary.startup.any()
    return x, mature, realized, both, primary


def contrast(d, signal):
    opposite = d[margin(d, signal) * margin(d, "market") < 0]
    r = rates(opposite, signal)
    return {
        "firstSeason": r,
        "observed": rates(opposite, signal, "allcash"),
        "rawCount": len(opposite),
    }


def overview(q):
    x, mature, realized, both, d = ledger(q)
    proxy = x[x.startup & complete(x, "proxyFirst", "proxyMarket", "real")]
    return {
        "all": len(q),
        "histories": q.root.nunique(),
        "eligibility": counts(q.eligible),
        "unsettled": len(x) - len(mature),
        "mature": len(mature),
        "realized": len(realized),
        "startup": len(x[x.startup]),
        "bothPrices": len(both),
        "modelPrice": int(complete(x, "first").sum()),
        "marketPrice": int(complete(x, "market").sum()),
        "realizedMissingPrice": len(realized) - len(d),
        "paired": len(d),
        "matchedLong": int(complete(d, "allcash", "matched").sum()),
        "observedLong": int(complete(d, "allcash").sum()),
        "pairedHistories": d.root.nunique(),
        "horizons": counts(d.n),
        "openingAges": {"stale": int(d.stale.sum()), "fallback": int(d.alt.sum())},
        "standings": int(d.ranks.sum()),
        "pending": int(d.pending.sum()),
        "stillWaiting": int(d.waiting.sum()),
        "predictions": forecasts(d, intervals=True),
        "fullPriceDisagreement": contrast(d, "full"),
        "commonCalls": forecasts(d[margin(d, "first") * margin(d, "market") != 0]),
        "allPicksEntered": forecasts(d[~d.pending]),
        "strictDP": forecasts(d[~d.alt & ~d.stale]),
        "playerSingles": forecasts(d[d.singles]),
        "executedClose": forecasts(d[d.singles & d.ratio.le(1.05)]),
        "supplementalStartup": {
            "n": len(proxy),
            "model": rates(proxy, "proxyFirst"),
            "market": rates(proxy, "proxyMarket"),
        },
    }


def summarize(lg, raw, rights):
    q = raw[raw.lg.eq(lg)].copy()
    a = rights[rights.lg.eq(lg)]
    _, _, allreal, _, d = ledger(q)
    metrics = {}
    for k, label in TYPES.items():
        sample = orient(d, k)
        stats = infer(sample)
        stats.update(label=label, allMeasurable=describe(orient(allreal, k)))
        metrics[k] = stats
        print(lg, k, stats["n"], flush=True)
    leagues = q.drop_duplicates("league")

    def support(col):
        return counts(leagues[col])

    cohorts = {}
    for fil, g in [("all", a), ("due", a[a.year <= 2025]), ("owner", a[a.own])]:
        cohorts[fil] = {
            "legs": len(g),
            "selected": int(g.selected.sum()),
            "slot": int(g.slot.notna().sum()),
            "linked": int(g.linked.sum()),
            "openingSlot": int(g.known.notna().sum()),
        }
    return {
        "format": lg,
        "asOf": "2026-12-19",
        "title": "Trades that happened",
        "basis": "Dollars are marginal replay payouts under Colin’s rules. Positive favors the named side. No trading costs. Market quotes use DP points with scaled KTC fallback. Ties count half.",
        "horizon": "First full NFL season. Observed totals through 2025 discount each additional season at 8%. Unused future picks pay zero before entry.",
        "precision": "Season-balanced with equal league histories within season. Ranges resample seasons, histories or assets separately. Sparse ranges condition on draws retaining all seasons.",
        "availability": overview(q),
        "ownerLeague": "Super Dynasty" if lg == "sf" else "Die Nasty",
        "owner": overview(q[q.own]),
        "rights": cohorts,
        "augustSignal": earlier_lead(lg, q),
        "leagueSeasonCounts": {
            k: support(k)
            for k in ("teams", "bench", "roster", "ir", "taxi", "tep", "ppr")
        },
        "types": metrics,
        "examples": examples(d),
    }


def clean(v):
    if isinstance(v, dict):
        return {str(k): clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)):
        return [clean(x) for x in v]
    if isinstance(v, (float, np.floating)):
        return round(float(v), 7) if np.isfinite(v) else None
    if isinstance(v, np.generic):
        return v.item()
    return v


def run():
    raw = pd.read_pickle(T / "ledger.pkl")
    rights = pd.read_pickle(T / "rights.pkl")
    private_ledger(raw)
    assert len(raw) == 2967 and raw.id.is_unique and raw.own.sum() == 96
    results = {lg: summarize(lg, raw, rights) for lg in FORMATS}
    slots = [(k, v) for item in results.values() for k, v in item["types"].items()]
    assert len(slots) == 18
    for (k, r), p in zip(slots, holm([v["p"] for k, v in slots]), strict=True):
        r["holm"] = p
        grade(r, k)
    for lg, item in results.items():
        text = (
            json.dumps(clean(item), ensure_ascii=False, allow_nan=False, indent=2)
            + "\n"
        )
        assert not any(
            str(x) in text for c in ("root", "id", "league") for x in raw[c].unique()
        )
        (HERE / "first_season" / f"trades-{lg}.json").write_text(text)


if __name__ == "__main__":
    run()
