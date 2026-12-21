"""Paired settlements on fixed offers. Only anonymous aggregates leave scratch."""

import re, os, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import binomtest
from check import O, load, lookup, timing

D = Path(__file__).resolve().parents[1]
P = Path(os.environ["PROS"]) / "explore/retest"
sys.path.insert(0, str(D / "ten"))
from report import arms
from functools import lru_cache


def recipes():
    for root in [D, P]:
        s = (root / "RESULTS.md").read_text()
        details = {
            i: (k, v.rstrip("."))
            for i, k, v in re.findall(
                r"### (A\d+) · ([^\n]+).*?\*\*([^*]+)\*\*", s, re.S
            )
        }
        for i, k, f in re.findall(r"### (A\d+).*?\n\[(\w+)\]\((\w+)\.csv", s, re.S):
            yield i, *details[i], root / f"{f}.csv", k
    for i, (f, k, n) in arms.items():
        yield "R" + i[1:], n, (
            "Reject"
            if i == "A60"
            else "Keep testing" if i in ["A08", "A42", "A83"] else "Shadow"
        ), D / "ten" / f"{f}.csv", k


def baseline(path, k, lg):
    d = pd.read_csv(path)
    d = d[d.id.eq(k) & d.lg.eq(lg)]
    if len(d) > 1:
        if path.stem == "rates":
            d = d[d.rule.eq("shared")]
        else:
            d = d[d.rule.eq(1 if k == "offseason" else 0.1)]
    assert len(d) == 1, (path, k, len(d))
    return d.iloc[0]


@lru_cache(None)
def boot(n, short, choice):
    if choice:
        return np.eye(n)[np.random.default_rng(191219).choice(n, (10000, n))].sum(
            axis=1
        )
    seed, B = (210126, 5000) if short else (191219, 10000)
    return np.random.default_rng(seed).multinomial(n, np.ones(n) / n, B)


def margin(lo, hi):
    return (
        "clears"
        if lo > -1
        else "harm" if hi < -1 else "open" if np.isfinite(hi) else "thin"
    )


def settle(z, c, table, delta):
    inc = z.call * (z.truth - z.y)
    paid = z.call * (z.earned - z.e)
    market = paid + z.call * z.df * (
        z.player_id.map(table.market).fillna(0) - z.peer.map(table.market).fillna(0)
    )
    diff = delta[c] if c in delta else pd.Series(dtype=float)
    mix = inc + 0.5 * z.call * z.df * (
        z.player_id.map(diff).fillna(0) - z.peer.map(diff).fillna(0)
    )
    carry = inc + 0.5 * z.call * (
        (z.truth - z.earned) * (z.new - z.old) / (z.old + 37)
        - (z.y - z.e) * (z.b1 - z.b0) / (z.b0 + 37)
    )
    return dict(
        live=inc, market=market, half=mix, earned=paid, mature=paid, carry=carry
    )


def aggregate(z, years, c, vals):
    # Give duplicate directions their original votes. Count them separately.
    h = pd.util.hash_pandas_object(z.player_id, index=False).values
    j = pd.util.hash_pandas_object(z.peer, index=False).values
    distinct = pd.DataFrame(
        dict(t=z.t, lo=np.minimum(h, j), hi=np.maximum(h, j))
    ).drop_duplicates()
    idx = np.searchsorted(years, z.t)
    n = len(years)
    assert np.array_equal(np.array(years)[idx], z.t)

    def sums(x):
        return np.bincount(idx, weights=x, minlength=n)

    n_people, largest, deletion = exclusions(z)
    ct = sums(np.ones(len(z)))
    weights = sums(z.w)
    draws = boot(n, int(c[1:]) in [3, 58, 59, 60, 61], c in ["A01", "A04"])
    denominator = draws @ ct
    ok = denominator > 0
    wd = draws @ weights
    assert (wd[ok] > 0).all()
    cash = (abs(z.earned) + abs(z.e)).sum()
    gross = cash + (abs(z.truth - z.earned) + abs(z.y - z.e)).sum()
    share = cash / gross if gross > 0 else np.nan
    common = dict(
        people=n_people,
        max_exposure=largest,
        years=",".join(map(str, years)),
        flips=len(z),
        unique=len(distinct),
        blocks=sum(ct > 0),
        rate=weights.mean(),
        empty=1 - ok.mean(),
        half_calls=(abs(z.call) < 1).sum(),
        cash_fraction=share,
    )
    for k, gain in vals.items():
        g = gain.to_numpy()
        assert np.isfinite(g).all()
        a = sums(g)
        b = sums(g * z.w)
        r = dict(common, mark=k, book=b.mean())
        if len(g):
            r.update(deletion(g))
            w = (g > 1.0e-8) + 0.5 * (np.abs(g) <= 1.0e-8)
            nn = (abs(a) > 1.0e-8).sum()
            r.update(
                mean=g.mean(),
                win=w.mean(),
                ties=(abs(g) <= 1.0e-8).sum(),
                weighted=b.sum() / weights.sum(),
                positive=(a > 1.0e-8).sum(),
                nonzero=nn,
                p=binomtest((a > 1.0e-8).sum(), nn).pvalue if nn else np.nan,
            )
            assert np.isclose(r["rate"] * r["weighted"], r["book"])
            if common["blocks"] >= 2:
                sim = (draws @ a)[ok] / denominator[ok]
                r["lo"], r["hi"] = np.percentile(sim, [2.5, 97.5])
                r["mde"] = 2.8 * sim.std(ddof=1)
                r["winlo"], r["winhi"] = np.percentile(
                    (draws @ sums(w))[ok] / denominator[ok], [2.5, 97.5]
                )
                r["wlo"], r["whi"] = np.percentile(
                    (draws @ b)[ok] / wd[ok], [2.5, 97.5]
                )
                r["blo"], r["bhi"] = np.percentile(draws @ b / n, [2.5, 97.5])
        r["screen"] = margin(r.get("blo", np.nan), r.get("bhi", np.nan))
        yield r


def strata(z, vals, years, c, lg, ref):
    # Match even the unchanged peers before sampling complete rookie profiles.
    file = Path(os.environ["OUT"])
    pool = pd.read_pickle(file / f"{lg}-dated-rook.pkl")
    vets = pd.read_pickle(file / f"{lg}-dated-vet.pkl")
    if c == "A01":
        vets = vets[vets.pos == "QB"]
        vets = vets[
            vets.groupby("start")
            .live.rank(method="first", ascending=False)
            .between(13, 24)
        ]
    pool = pool[pool.start.isin(years)]
    if c == "A04":
        pool = pool[pool.pos == "RB"]
    elif c == "A01":
        pool = pool[pool.pos == "WR"]
    elif int(ref.n) == 441:
        pool = pool[pool.pos.ne("TE")]
    elif int(ref.n) != 541:
        pool = pool[pool.pos.eq({144: "RB", 217: "WR", 100: "TE", 80: "QB"}[ref.n])]
    assert len(pool) == ref.n, (c, len(pool), ref.n)
    frames = []
    for t, r in pool.groupby("start"):
        other = vets[vets.start.eq(t)]
        p = r.live.values[:, None]
        n = (
            (abs(p - other.live.to_numpy()) <= np.maximum(37, p * 0.25))
            & (r.player_id.to_numpy()[:, None] != other.player_id.to_numpy())
        ).sum(1)
        frames.append(r[n > 0])
    cohort = pd.concat(frames).reset_index(drop=True)
    assert len(cohort) == ref.matched
    outcome = pd.DataFrame(vals).assign(n=1)
    outcome.index = pd.MultiIndex.from_frame(z[["t", "player_id"]])
    sums = (
        outcome.groupby(level=[0, 1])
        .sum()
        .reindex(pd.MultiIndex.from_frame(cohort[["start", "player_id"]]), fill_value=0)
    )
    assert sums.n.sum() == len(z)
    tier = np.select(
        [cohort.draft_round.eq(1), cohort.draft_round.le(3)], [1, 2], default=3
    )
    rng = np.random.default_rng(191219)
    sims = np.zeros((10000, len(vals) + 1))
    early = np.zeros_like(sims)
    for (t, _), ix in cohort.groupby(["start", tier]).indices.items():
        s = (
            rng.multinomial(len(ix), np.ones(len(ix)) / len(ix), len(sims))
            @ sums.to_numpy()[ix]
        )
        sims += s
        if t <= 2022:
            early += s
    out = {}
    for k, draws in [(k, sims) for k in vals] + [("mature", early)]:
        num = draws[:, list(vals).index("earned" if k == "mature" else k)]
        den = draws[:, -1]
        ok = den > 0
        if ok.any():
            out[k] = np.percentile(num[ok] / den[ok], [2.5, 97.5])
    return out


def exclusions(z):
    both, ids = pd.factorize(pd.concat([z.player_id, z.peer]))
    i, j = both.reshape(2, len(z))
    assert (i >= 0).all() and (j >= 0).all()
    distinct = i != j
    ix = np.r_[i, j[distinct]]
    counts = np.bincount(ix, minlength=len(ids))
    left = len(z) - counts

    def sensitivity(x):
        total = np.bincount(ix, weights=np.r_[x, x[distinct]], minlength=len(ids))
        keep = left > 0
        if keep.any():
            u = (x.sum() - total[keep]) / left[keep]
            return dict(drop_low=u.min(), drop_high=u.max())
        return {}

    return len(ids), counts.max(initial=0), sensitivity


def analyze(c, label, prior, path, key, lg, ctx, delta):
    ref = baseline(path, key, lg)
    z = load(c, lg, ctx)
    assert len(z) == ref.flips
    full = sorted(map(int, z.origin.iloc[0].split(","))) if len(z) else []
    if not full:
        assert timing(c) == "aug"
        full = list(range(2026 - int(ref.years), 2026))
    assert len(full) == ref.years
    vals = settle(z, c, ctx[0], delta)
    assert np.isclose((vals["live"] * z.w).sum() / len(full), ref.gain, atol=1e-5)
    assert np.isclose((vals["earned"] * z.w).sum() / len(full), ref.paid, atol=1e-5)
    bands = strata(z, vals, full, c, lg, ref) if timing(c) == "entry" else {}
    m = z.start <= 2022
    mature = [y for y in full if y + int(timing(c) == "nfl") <= 2022]
    subset = {"mature": vals.pop("mature")[m]}
    results = list(aggregate(z, full, c, vals))
    if mature:
        results.extend(aggregate(z[m], mature, c, subset))
    else:
        results.append(dict(mark="mature", blocks=0, flips=0, screen="thin"))
    for r in results:
        if r["mark"] in bands:
            r["plo"], r["phi"] = bands[r["mark"]]
        if r["mark"] == "live" and "blo" in r:
            assert np.allclose([ref.lo, ref.hi], [r["blo"], r["bhi"]], atol=1.0e-5), (
                c,
                lg,
                ref.lo,
                r["blo"],
            )
        yield dict(
            code=c,
            idea=label,
            lg=lg,
            prior=prior,
            pairs=int(ref.pairs) if r["mark"] != "mature" else None,
            policy="reprice" if c in delta else "lapse",
            **r,
        )


def main():
    rows = []
    for lg in ["sf", "1qb"]:
        ctx = lookup(lg)
        delta = pd.read_pickle(O / f"deltas-{lg}.pkl")
        for args in sorted(recipes(), key=lambda a: timing(a[0]) != "entry"):
            print(args[0], lg, flush=True)
            rows.extend(analyze(*args, lg, ctx, delta))
    x = pd.DataFrame(rows).sort_values(["code", "lg", "mark"])
    assert len(x) == 96 * 12 and not x.duplicated(["code", "lg", "mark"]).any()
    x.to_csv(O / "all.csv", float_format="%.8f", index=False)


if __name__ == "__main__":
    main()
