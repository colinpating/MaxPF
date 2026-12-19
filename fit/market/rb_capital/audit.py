"""Explanatory checks only. This file cannot qualify an insight."""

import numpy as np
import pandas as pd

from market import KEY, choose, opportunities, quotes, weights
from outcome import build, solve, within
from panel import (
    HOME,
    LAST,
    LG,
    SEED,
    B,
    inputs,
    om,
    outcomes,
    payouts,
    production,
    save,
)


def verify_production(lines):
    weekly = om.weekly()
    a = om.seasons(weekly[weekly.season.le(LAST) & weekly.position.ne("QB")])
    assert a.index.tolist() == lines.index.tolist()
    np.testing.assert_equal(a.g.values, lines.games.values)
    for lg in LG:
        np.testing.assert_allclose(a[om.RULE[lg][0]], lines[lg], atol=1e-5)


def direct(d, yr, out):
    cols = ["high", "games", "age", "opp", "touch", "total", "par", "pospar"]
    if yr == 2:
        cols += ["y1_par", "y1_games", "y1_opp"]
    mat = np.column_stack(
        [d[cols].to_numpy(float), pd.get_dummies(d.entry).to_numpy(float)]
    )
    fit, _, rank, _ = np.linalg.lstsq(mat, d[out].values, rcond=None)
    return fit[0], mat.shape[1] - rank


def balance(lg, d):
    results = []
    for split in ("discover", "confirm"):
        refs = pd.read_csv(HOME / f"effects-{split}.csv")
        for r in refs[(refs.lg == lg) & (refs.spec == "main")].itertuples():
            u = d[
                d.pos.eq(r.pos)
                & d.year.eq(r.year)
                & d.entry.between(r.first, r.last)
                & d.games.ge(8)
                & d.season.le(LAST - r.h)
            ]
            u = u[u.groupby("entry").high.transform("nunique") == 2]
            assert len(u) == r.n and u.id.is_unique
            field = "cash" + str(r.h)
            beta, deficit = direct(u, r.year, field)
            assert not deficit
            np.testing.assert_allclose(beta, r.usd, rtol=1.0e-6, atol=1.0e-5)
            vals = []
            for i in u.id:
                sub = u[u.id != i]
                sub = sub[sub.groupby("entry").high.transform("nunique") == 2]
                theta, df = direct(sub, r.year, field)
                if not df:
                    vals.append(theta)
            results.append(
                {
                    "lg": lg,
                    "split": split,
                    "pos": r.pos,
                    "year": r.year,
                    "h": r.h,
                    "players": r.n,
                    "rank_deficit": deficit,
                    "direct": beta,
                    "drop_n": len(vals),
                    "drop_min": min(vals),
                    "drop_max": max(vals),
                }
            )
    return results


def mechanism(lg, d, lines):
    result = []
    for yr in (1, 2):
        for strong in (False, True):
            u = d[
                d.pos.eq("RB")
                & d.year.eq(yr)
                & d.entry.between(2016, 2022)
                & d.games.ge(8)
            ]
            if strong:
                u = u[u.strong]
            u = u[u.groupby("entry").high.transform("nunique") == 2]
            nxt = lines.reindex(pd.MultiIndex.from_arrays([u.id, u.start])).fillna(0)
            values = np.column_stack(
                [
                    nxt.games,
                    nxt.games * nxt.opp,
                    nxt.games * nxt.touch,
                    u.repeat,
                    u.cash1,
                    u.cash2 - u.cash1,
                ]
            )
            X, C, _ = build(u, yr)
            m = within(X, values, u.entry.values)
            k = len(m)
            theta = solve(m.sum(axis=0), C)[0]
            rng = np.random.default_rng(SEED)
            samples = rng.multinomial(k, np.ones(k) / k, size=B)
            sim = solve((samples @ m.reshape(k, -1)).reshape(B, *m.shape[1:]), C)[:, 0]
            lo, hi = np.nanpercentile(sim, [2.5, 97.5], axis=0)
            for j, label in enumerate(
                [
                    "games",
                    "carries+targets",
                    "touches",
                    "repeat_pp",
                    "first_usd",
                    "second_discounted_usd",
                ]
            ):
                result.append(
                    {
                        "lg": lg,
                        "year": yr,
                        "strong": strong,
                        "n": len(u),
                        "classes": k,
                        "measure": label,
                        "estimate": theta[j],
                        "lo": lo[j],
                        "hi": hi[j],
                        "valid": np.isfinite(sim[:, j]).sum(),
                    }
                )
    return result


def independent(a, q, expanded):
    """Construct same-date matches without the merged pair frame."""
    eligible = a[
        (a.games >= 8) & (a.pos == "RB") & a.year.between(1, 3 if expanded else 1)
    ]
    stats = {(r.id, r.start): r for r in eligible.itertuples()}
    book = {}
    for t in q[q.ok].itertuples():
        row = stats.get((t.id, t.start))
        if row is not None:
            book.setdefault(t.date, []).append((row, t.price))
    found = set()
    for date, board in book.items():
        for left, p in board:
            if left.high or left.year != 1 or not left.strong:
                continue
            peers = [
                (max(p, v) / min(p, v), r.id)
                for r, v in board
                if r.high
                and r.par - left.par <= 1
                and r.total - left.total <= 16
                and max(p, v) / min(p, v) <= 1.05
            ]
            if peers:
                best = min(peers)[0]
                found.update(
                    (date, left.id, i) for dist, i in peers if abs(best - dist) < 1e-12
                )
    return found


def effect(z, h):
    if z.empty:
        return np.nan
    delta = z["cash" + str(h) + "_h"] - z["cash" + str(h)]
    return weights(z) @ delta


def influence(lg, d):
    result = []
    for market in ("DP", "KTC"):
        q = quotes(market, lg)
        m = opportunities(d, q)
        for expanded in [False, True]:
            opp = m if expanded else m[m.year_h == 1]
            matches = choose(opp, "swap")
            assert independent(d, q, expanded) == set(
                zip(matches.date, matches.id, matches.id_h)
            )
            for h, first, last in [(1, 2022, 2025), (2, 2023, 2024)]:
                z = matches[matches.start.between(first, last)]
                active = opp[opp.start.between(first, last)]
                ids = set(z.id) | set(z.id_h)
                earliest = z[z.date == z.groupby(KEY[1:]).date.transform("min")]
                draws = []
                for i in ids:
                    alt = choose(active[(active.id != i) & (active.id_h != i)], "swap")
                    if len(alt):
                        draws.append(effect(alt, h))
                result.append(
                    {
                        "market": market,
                        "lg": lg,
                        "expanded": expanded,
                        "h": h,
                        "anchors": z.id.nunique(),
                        "peers": z.id_h.nunique(),
                        "usd": effect(z, h),
                        "first_quote": effect(earliest, h),
                        "drop_n": len(draws),
                        "empty": len(ids) - len(draws),
                        "drop_min": min(draws, default=np.nan),
                        "drop_max": max(draws, default=np.nan),
                    }
                )
    return result


if __name__ == "__main__":
    raw, lines = production()
    verify_production(lines)
    checks, parts, drops = [], [], []
    for lg in LG:
        d = outcomes(inputs(lg, raw), payouts(lg))
        checks += balance(lg, d)
        parts += mechanism(lg, d, lines)
        drops += influence(lg, d)
        print(
            lg,
            "weekly scoring, direct regressions and independent matches agree",
            flush=True,
        )
    save(checks, "direct")
    save(parts, "mechanism")
    save(drops, "influence")
