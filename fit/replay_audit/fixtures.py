"""Conditional spread from schedule assignment, plus actual starters and historical rules."""

import numpy as np
import pandas as pd
from engine import PATH, Pool, T, bracket
from real import load
from score import SETS, data, par


def trials(A, Z, target, fx, division):
    # Scenarios share both the league schedule and every player-target pair.
    k = len(fx)
    out = np.empty((len(A), k), np.int8)
    for idx in np.array_split(np.arange(len(A)), 40):
        a = bracket(A[idx], fx, division)[:, :, 6]
        z = bracket(Z[idx], fx, division)[:, :, 6]
        out[idx] = (z == target[idx, None]).astype(np.int8) - (a == target[idx, None])
    return out.reshape(-1, T, k).mean(axis=1) * 100


def run(lg, year):
    p = Pool(lg, year)
    own, starters, _matched, _core, total, outside, opp, div, _extra = load(p)
    gen = np.random.default_rng(202612)
    perm = np.array([gen.permutation(T) for _ in range(256)])
    fx = perm[
        np.arange(len(perm))[:, None, None],
        opp[0][np.arange(14)[None, :, None], perm.argsort(1)[:, None, :]],
    ].astype("i")
    tar = np.tile(np.arange(T, dtype="i"), len(p.test))
    players = np.repeat(p.test, T)
    _act, _mx, _starts, A, Z, _dm = p.simulate(own, players=players, target=tar)
    a = p.info()
    x = par(a, SETS["own"]["125" if p.sf else "50"])
    res = []
    for label, o, division in [("mix", 0, None), ("mixleague", outside, div)]:
        if label == "mixleague" and p.sf:
            continue
        y = trials(A + o, Z + o, tar, fx, division)
        np.testing.assert_allclose(
            y.mean(1), data(label, lg, [year]).d_title * 100, atol=1e-10
        )
        rate = 100 * (x @ y) / (x @ x)
        res.append(pd.DataFrame({"lg": lg, "year": year, "kind": label, "rate": rate}))
    # Start with the actual skill starters, keep the original K and defense.
    # Hold all other starts fixed. When removing a starter, allow one
    # projected same-position bench sub. Otherwise no bench changes.
    locked = np.full_like(own, -1)
    for w in range(p.W):
        for t in range(T):
            s = starters[w, t]
            locked[w, s[s >= 0]] = t
    # Absent starters are treated as empty. No unrostered fallback from
    # another bench is allowed. Recompute donors using the full roster
    # only to fill one position, preserving observed starts otherwise.
    _, _, _, LA, LZ, _ = p.simulate(locked, players=players, target=tar)
    for w in range(p.W):
        for t in range(T):
            found = np.flatnonzero((own[w] == t) & (locked[w] < 0))
            used = np.flatnonzero(locked[w] == t)
            for i in used:
                if i not in p.test:
                    continue
                bench = found[(p.p[found] == p.p[i]) & (p.exp[w, found] > 0)]
                if len(bench):
                    sub = p.pts[w, bench[p.exp[w, bench].argmax()]]
                else:
                    sub = 0.0
                idx = np.where(players == i)[0]
                LA[idx, w, t] = sub - p.pts[w, i]
                LZ[idx, w, t] = np.where(tar[idx] == t, 0, LA[idx, w, t])
            # Keep any original, unstarted player on the bench when
            # his own manager is the counterfactual target.
            own_target = (tar == t) & (own[w, players] == t) & (locked[w, players] != t)
            LZ[own_target, w, t] = 0
    # Convert non-donor entries from levels to deltas.
    # The original projected choice among the starters excludes no
    # positive player unless eligibility differs from Sleeper.
    origin = p.simulate(locked)[0]
    for w in range(p.W):
        for t in range(T):
            nond = locked[w, players] != t
            LA[nond, w, t] = 0
            change = nond & ((tar != t) | (own[w, players] != t))
            LZ[change, w, t] -= origin[w, t]
    y = trials(LA + total, LZ + total, tar, np.concatenate([opp, fx]), div)
    for label, observed in [("starters", y[:, 0]), ("starters_mix", y[:, 1:].mean(1))]:
        a.assign(d_title=observed / 100).to_csv(
            PATH / f"{label}_{p.key}.csv", index=False
        )
    return res


if __name__ == "__main__":
    parts = []
    for lg, yr in [
        ("1qb", 2023),
        ("1qb", 2024),
        ("1qb", 2025),
        ("sf", 2025),
        ("premium", 2025),
    ]:
        parts.extend(run(lg, yr))
        print(lg, yr, flush=True)
    pd.concat(parts).to_csv(PATH / "fixture.csv", index=False)
