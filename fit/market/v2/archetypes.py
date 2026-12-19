"""One surface for each outcome and format. See ARCHETYPES.md at 577476c."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ttest_1samp

from inference import SEED, B, holm, whole
from panels import ROLES

BASE = Path(__file__).resolve().parent
PEAK = {"QB": 29, "RB": 24, "WR": 26, "TE": 27}


def features(d, full):
    rank = d.rank0.to_numpy() / 180
    terms = [rank, rank**2, np.log(rank), d.month == 4, d.month == 11]
    if full:
        age = (d.age - d.pos.map(PEAK)).fillna(0)
        exp = d.exp.fillna(0)
        logpick = np.log(d.slot.fillna(260).clip(1, 260) / 260)
        terms.extend(
            [age, age**2, exp, np.log1p(exp), logpick, d.slot.isna() & d.rnd.eq(0)]
        )
        for p in ROLES:
            on = d.pos == p
            terms.extend([on, age * on, logpick * on, exp * on])
        for rnd in [1, 2]:
            terms.extend([d.rnd == rnd, (d.rnd == rnd) & (d.month == 11)])
    X = np.asarray(np.column_stack(terms), float)
    assert np.isfinite(X).all()
    return X


def wts(d):
    book = d.groupby(["year", "month"]).weight.transform("sum")
    months = d.groupby("year").month.transform("nunique")
    return (d.weight / book / months / d.year.nunique()).to_numpy()


def ridge(X, y, w, test):
    center = w @ X
    scale = np.sqrt(w @ (X - center) ** 2)
    scale[scale < 1e-9] = 1
    train = (X - center) / scale
    target = w @ y
    co = np.linalg.solve(
        train.T @ (train * w[:, None]) + 0.05 * np.eye(X.shape[1]),
        train.T @ (w * (y - target)),
    )
    return target + (test - center) / scale @ co


def predict(data, lg, claim):
    d = data.dropna(subset="net").copy()
    logs = []
    reference = {}
    for full in [False, True]:
        X = features(d, full)
        for forward in [False, True]:
            err = []
            count = 0
            for yr in sorted(d.year.unique()):
                tr = (d.year < yr - 1 if forward else d.year != yr).to_numpy()
                if d.loc[tr, "year"].nunique() < 2:
                    continue
                te = d.year.eq(yr).to_numpy()
                assert not (te & tr).any()
                y = d.net.to_numpy()
                pred = ridge(X[tr], y[tr], wts(d[tr]), X[te])
                e = wts(d[te]) @ (pred - y[te]) ** 2
                err.append(e)
                count += int(te.sum())
                if not forward:
                    d.loc[te, "fitted" if full else "base"] = pred
            # Paired block sensitivity of the prediction error, conditional on
            # the cross-fitted predictions. No extra significance tests.
            if not full:
                reference[forward] = np.asarray(err)
            idx = np.random.default_rng(SEED).integers(len(err), size=(B, len(err)))
            delta = np.sqrt(np.asarray(err)[idx].mean(axis=1)) - np.sqrt(
                reference[forward][idx].mean(axis=1)
            )
            lower, upper = np.quantile(delta, [0.025, 0.975])
            logs.append(
                {
                    "lg": lg,
                    "claim": claim,
                    "split": "prior" if forward else "loso",
                    "full": full,
                    "n": count,
                    "years": len(err),
                    "rmse": np.sqrt(np.mean(err)),
                    "delta_lo": lower if full else np.nan,
                    "delta_hi": upper if full else np.nan,
                    "improved": int((np.asarray(err) < reference[forward]).sum())
                    if full
                    else np.nan,
                }
            )
    assert d.fitted.notna().all()
    return data.join(d[["fitted", "base"]]), logs


def targets(raw, claim, friction=0.03):
    market = claim == "market"
    if market:
        gross = 100 * (raw.mark / raw.q - 1)
        fee = friction * 100
    else:
        gross = raw.pay - raw.cost
        fee = friction * raw.cost
    return raw.assign(
        net=gross - fee, gross=gross, fee=fee, other=raw.redraw - raw.cost
    )


def groups(d, lg):
    aug = d.month == 8
    return {
        "A": aug & (d.pos == "WR") & d.age.between(21, 23) & d["round"].le(2),
        "B": aug & (d.pos == "RB") & d.age.between(25, 26),
        "C": aug & (d.pos == "TE") & d.exp.isin([1, 2]),
        **(
            {"D": aug & (d.pos == "QB") & d.age.ge(30)}
            if lg == "sf"
            else {
                "E": aug
                & (d.pos == "WR")
                & d.age.le(24)
                & d["round"].ge(4)
                & d.rank0.between(85, 180)
            }
        ),
        "F": (d.month == 11) & (d.rnd == 1),
        "G": (d.month == 4) & (d.rnd == 1),
    }


def cluster(d):
    # Reuse identities on both sides. Zero observations cannot substitute for
    # an empty season. Discard that draw and report the discarded proportion.
    ids, players = pd.factorize(d.id)
    blocks = []
    for _, g in d.groupby("year"):
        a = g.buy.to_numpy()
        b = g.rnd.eq(0).to_numpy()
        blocks.append(
            (
                ids[g.index],
                g.weight.to_numpy() * a,
                g.weight.to_numpy() * b,
                g.net.to_numpy(),
                g.gross.to_numpy(),
            )
        )
    rng = np.random.default_rng(SEED)
    out = []
    for k in range(0, B, 250):
        draws = rng.multinomial(
            len(players), np.full(len(players), 1 / len(players)), size=min(250, B - k)
        )
        vals = []
        for idx, x, y, u, v in blocks:
            w = draws[:, idx].astype(float)
            with np.errstate(invalid="ignore"):
                vals.append((w @ (u * x)) / (w @ x) - (w @ (v * y)) / (w @ y))
        out.extend(np.mean(vals, axis=0))
    return *np.nanquantile(out, [0.025, 0.975]), np.mean(~np.isfinite(out))


def mean(g, col):
    z = g[g[col].notna()]
    if z.empty:
        return np.nan
    return np.average(z[col], weights=z.weight)


def close(a, b):
    values = []
    weights = []
    for x in a.itertuples():
        z = b[
            (b.price >= x.price / 1.025) & (b.price <= x.price * 1.025) & (b.id != x.id)
        ]
        if len(z):
            values.append(x.net - mean(z, "gross"))
            weights.append(x.weight)
    return np.average(values, weights=weights) if values else np.nan


def year_result(p, claim):
    a = p[p.buy]
    b = p[p.rnd == 0]
    u = a.dropna(subset="net")
    v = b.dropna(subset="net")
    z = {
        "year": int(p.year.iloc[0]),
        "n": len(u),
        "n0": len(a),
        "level": mean(u, "net"),
        "benchmark": mean(v, "gross"),
        "fit": mean(u, "fitted") - mean(v, "fitted") - mean(v, "fee"),
        "effect": mean(u, "net") - mean(v, "gross"),
        "matched": close(u, v),
        "fee": mean(u, "fee"),
        "redraw": mean(u, "other") - mean(u, "fee") - mean(v, "other")
        if claim == "winning"
        else np.nan,
        "miss_a": 1 - u.weight.sum() / a.weight.sum(),
        "miss_b": 1 - v.weight.sum() / b.weight.sum(),
    }
    # Coefficients on a missing exit may appear on both sides.
    if claim == "market":
        w = p.weight * p.buy / a.weight.sum() - p.weight * p.rnd.eq(0) / b.weight.sum()
        zero = w @ p.gross.fillna(-100) - mean(a, "fee")
        spans = w * p.mark.isna() * 100 * p.ceiling / p.q
        z.update(
            zero=zero,
            worst=zero + spans.clip(upper=0).sum(),
            best=zero + spans.clip(lower=0).sum(),
        )
    return z


def contrast(data, lg, h, mask, claim):
    months = data.loc[mask, "month"].unique()
    assert len(months) == 1
    p = data.assign(buy=mask)
    p = p[(p.buy | p.rnd.eq(0)) & (p.month == months[0])]
    records = [year_result(g, claim) for _, g in p.groupby("year")]
    z = pd.DataFrame(records)
    s = z.effect.dropna()
    d = p[p.year.isin(z.loc[s.index, "year"]) & p.net.notna()].reset_index(drop=True)
    plo, phi, miss = cluster(d)
    a, b = whole(s)
    omit = (s.sum() - s) / (len(s) - 1)
    info = {"lg": lg, "h": h, "claim": claim}
    row = dict(
        **info,
        n=int(z.n.sum()),
        raw=int(z.n0.sum()),
        years=len(s),
        ids=d[d.buy].id.nunique(),
        fit=z.fit.mean(),
        absolute=z.level.mean(),
        average=z.benchmark.mean(),
        effect=s.mean(),
        lo=a,
        hi=b,
        plo=plo,
        phi=phi,
        sparse=miss,
        omit_lo=omit.min(),
        omit_hi=omit.max(),
        positive=(s > 0).sum(),
        matched=z.matched.mean(),
        tight_hi=whole(z.matched.dropna())[1],
        p=ttest_1samp(s, 0).pvalue if len(s) >= 2 else 1.0,
        fee=z.fee.mean(),
        redraw=z.redraw.mean(),
        miss_a=z.miss_a.mean(),
        miss_b=z.miss_b.mean(),
    )
    if claim == "market":
        row.update({c: z[c].mean() for c in ["zero", "worst", "best"]})
    return row, z.assign(**info)


def classify(x):
    support = x.years >= 4 and x.ids >= 20 and x["sparse"] <= 0.01
    clean = x.h in ["A", "C"]
    mark = x.claim == "market"
    if mark:
        clean = (
            clean
            and max(x.miss_a, x.miss_b) <= 0.05
            and abs(x.miss_a - x.miss_b) <= 0.02
            and not (x.worst <= 0 < x.effect)
        )
    grade = "Provisional" if not (support and clean) else "Low"
    if (
        support
        and clean
        and x.effect > 0
        and x.fit > 0
        and x.absolute > 0
        and x.gain >= 0
        and x.holm <= 0.05
        and min(x.lo, x.plo, x.omit_lo) > 0
        and x.tight_hi >= 0
        and x.pay_hi >= 0
        and (mark or x.redraw > 0)
    ):
        grade = "Medium"
    lead = (
        grade != "Medium"
        and support
        and (min(x.lo, x.plo, x.fit) > 0 or max(x.hi, x.phi, x.fit) < 0)
        and (not mark or x.zero * x.effect > 0)
    )
    return grade, lead


def run(*, no_cost=False):
    from archetype_panel import panel

    output = BASE / "no_cost" if no_cost else BASE
    output.mkdir(exist_ok=True)
    friction = 0.0 if no_cost else 0.03
    coverage = []
    accuracy = []
    results = []
    years = []
    for lg in ["sf", "1qb"]:
        raw, c = panel(lg)
        coverage.extend(c)
        for claim in ["winning", "market"]:
            d, log = predict(targets(raw, claim, friction), lg, claim)
            accuracy.extend(log)
            for h, mask in groups(d, lg).items():
                r, y = contrast(d, lg, h, mask, claim)
                r["gain"] = log[0]["rmse"] - log[2]["rmse"]
                results.append(r)
                years.append(y)
    out = pd.DataFrame(results)
    assert len(out) == 24 and out.p.notna().all()
    out["holm"] = out.groupby("claim").p.transform(holm)
    out = out.join(
        out[out.claim == "winning"].set_index(["lg", "h"]).hi.rename("pay_hi"),
        on=["lg", "h"],
    )
    out["grade"], out["lead"] = zip(*out.apply(classify, axis=1))
    for key, df in [
        ("accuracy", pd.DataFrame(accuracy)),
        ("coverage", pd.DataFrame(coverage)),
        ("effects", out),
        ("years", pd.concat(years)),
    ]:
        if no_cost and key == "coverage":
            continue
        df.to_csv(output / f"archetype_{key}.csv", index=False, float_format="%.8g")


if __name__ == "__main__":
    run()
