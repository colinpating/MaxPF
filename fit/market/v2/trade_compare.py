"""Season/history paired analysis. Only aggregates may be shared."""

import numpy as np
import pandas as pd
from trade_logic import FORMATS, OUT, T
from trade_results import clustered, mu
from inference import whole, seasonal


def side(x):
    return np.sign(x.round(7))


def voter(d, name, w):
    return d.net * (1 - w) + w * d[name]


def balance(g, val):
    # Two possible offers per real negotiation should never give it twice the weight.
    x = g.assign(net=val).groupby(["year", "root", "idx"]).net.mean()
    return x.groupby(level=[0, 1]).mean().groupby(level=0).mean().mean()


def tune(d):
    early = d[~d.alt & d.flag.eq("verified") & d.year.le(2022)]
    assert early.early.notna().all()
    best = -np.inf
    for w in [0, 0.1, 0.25, 0.5, 0.75, 1.0]:
        for name in ["line", "bare", "deep"] if w else ["line"]:
            earned = []
            for lg in FORMATS:
                g = early[early.lg.eq(lg)]
                earned.append(
                    balance(
                        g, 0.5 * (side(voter(g, name, w)) - side(g.price)) * g.early
                    )
                )
            print(name, w, len(early), np.round(earned, 2), round(np.mean(earned), 2))
            if np.mean(earned) > best + 1e-6:
                opt = (name, w)
                best = np.mean(earned)
    return opt


def bounds(g, val):
    # Cluster by linked league across seasons after averaging within trade.
    z = g.assign(net=val).groupby(["year", "root", "idx"]).net.mean().reset_index()
    s = seasonal(z)
    y = whole(s)
    h, omit = clustered(z) if z.root.nunique() > 1 else ((np.nan, np.nan), np.nan)
    return [s.mean(), *y, *h, omit]


def result(label, group, rule, basis, net=False):
    g = group[group[basis].notna()]
    if g.empty:
        return
    x = side(g[rule]) - side(g.price)
    v = x * g[basis] / 2
    year = bounds(g, v)
    ret = dict(
        sample=label,
        format=g.lg.iloc[0],
        n=len(g),
        events=g.idx.nunique(),
        histories=g.root.nunique(),
        years=g.year.nunique(),
        policy=rule,
        target=basis,
        changes=(x != 0).sum(),
        raw=v.mean(),
        baseline=balance(g, g[basis] * side(g.price)),
        **dict(zip(["gain", "ylo", "yhi", "hlo", "hhi", "omit"], year)),
    )
    return ret


def compare(d, choice):
    d = d.assign(
        tuned=voter(d, *choice),
        quarter=voter(d, "line", 0.25),
        half=d.price - d.cut * 0.5,
        reverse=side(d.desk) * side(d.price) < 0,
        off=side(d.price) * side(d.market) < 0,
        opposed=(side(d.desk0) * side(d.price) < 0)
        & (side(d.desk1) * side(d.price) > 0),
    )
    out, descr = [], []
    more = pd.read_pickle(OUT / "spread.pkl")
    more = more.assign(
        tuned=voter(more, *choice),
        quarter=voter(more, "line", 0.25),
        opposed=(side(more.desk0) * side(more.price) < 0)
        & (side(more.desk1) * side(more.price) > 0),
    )
    print("spread", len(more), more.model.isna().sum())
    for lg in FORMATS:
        allreal = d[~d.alt & d.lg.eq(lg)]
        b = allreal[allreal.flag.eq("verified")]
        alt = d[d.alt & d.lg.eq(lg) & d.model.notna()]
        spread = more[more.alt & more.lg.eq(lg) & more.model.notna()]
        for topic, x in [
            ("verified", b),
            ("all", allreal),
            ("late", b[b.year >= 2024]),
            ("mature", b[b.year <= 2023]),
            ("consolidation", b[b.consol]),
            ("lateCon", b[b.consol & (b.year >= 2024)]),
            ("player12", b[b.pure]),
            ("more", b[b.fewer != 0]),
            ("close", b[b.close]),
            ("opposed", b[b.opposed]),
            ("reverse", b[b.reverse]),
            ("market_disagreement", b[b.off]),
            ("alternatives", alt),
            ("laterAlts", alt[alt.year >= 2024]),
            ("spread", spread),
            ("spreadLate", spread[spread.year >= 2024]),
        ]:
            for policy in (
                ["desk"]
                if topic in ("opposed", "reverse")
                else ["net", "quarter", "tuned", "desk"]
            ):
                for target in ("model", "dp", "cash"):
                    out.append(result(topic, x, policy, target))
                    if (
                        topic in ("late", "verified", "alternatives", "consolidation")
                        and policy != "desk"
                    ):
                        out.append(result(topic, x, policy, target + "_net"))
            if topic in ("late", "verified", "consolidation"):
                for policy in [
                    "old",
                    "tight",
                    "loose",
                    "half",
                    "no_bg",
                    "line",
                    "bare",
                    "deep",
                ]:
                    for target in ["model", "dp", "cash"]:
                        out.append(result(topic, x, policy, target))
            p = side(x.price)
            m = x[p * side(x.desk) < 0]
            s = side(m.price)
            rec = dict(
                lg=lg,
                topic=topic,
                n=len(x),
                ties=sum(side(x.desk) == 0),
                nrev=len(m),
                strict=x.opposed.sum(),
                bothUp=sum((side(x.desk0) > 0) & (side(x.desk1) > 0)),
                bothDown=sum((side(x.desk0) < 0) & (side(x.desk1) < 0)),
                cuts=sum(x.ncut > 0),
                positive=sum(x.cut.abs() > 0.01),
                cost=x.cut.abs().mean(),
                priceSide=sum(s * side(m.cash) > 0),
                lineSide=sum(s * side(m.cash) < 0),
                priceCash=balance(m, (1 + s * side(m.cash)) / 2),
                modelWins=balance(m, (1 + s * side(m.model)) / 2),
                marketWins=balance(m, (1 + s * side(m.dp)) / 2),
            )
            if (x.fewer != 0).all():
                rec.update(
                    {
                        k: balance(x, x.fewer * x[k])
                        for k in ["price", "cash", "dp", "model"]
                    }
                )
                rec["piecesPreferred"] = balance(x, (1 - x.fewer * p) / 2)
                rec["favorOne"] = balance(x, (x.fewer - p) * x.model / 2)
                rec["favorOneDP"] = balance(x, (x.fewer - p) * x.dp / 2)
                rec["favorOneC"] = balance(x, (x.fewer - p) * x.cash / 2)
            descr.append(rec)
        print(lg, "late year effects")
        z = b[b.year >= 2024].copy()
        for label, q in [("tuned", z), ("quarter", z), ("desk", z)]:
            for field in ["model", "dp", "cash"]:
                val = q[field] * (side(q[label]) - side(q.price)) / 2
                print(
                    label,
                    field,
                    seasonal(q.assign(net=val)).round(2).to_list(),
                    np.round(
                        [
                            min(
                                a := [
                                    balance(q[q.root != i], val)
                                    for i in q.root.unique()
                                ]
                            ),
                            max(a),
                        ],
                        2,
                    ),
                )
    pd.DataFrame(out).round(5).to_csv(OUT / "out.csv", index=False)
    pd.DataFrame(descr).round(5).to_csv(OUT / "desc.csv", index=False)


def reproduce():
    q = pd.read_pickle(T / "settled-private.pkl")
    for lg, ref in zip(
        FORMATS, [[31.814, -32.736, -15.589], [30.401, -11.507, -17.535]]
    ):
        g = q[
            q.full.notna() & q.model_end.notna() & (q.full * q.market < 0) & q.lg.eq(lg)
        ]
        assert len(g) == (492 if lg == "sf" else 182)
        gains = [
            mu(g, side(g.full) * g[k]) for k in ["model_end", "market_end", "cash"]
        ]
        assert np.allclose(gains, ref, atol=0.001)
        print(lg, len(g), gains)


if __name__ == "__main__":
    reproduce()
    d = pd.read_pickle(OUT / "logic.pkl")
    choice = tune(d)
    print("frozen", choice, flush=True)
    compare(d, choice)
