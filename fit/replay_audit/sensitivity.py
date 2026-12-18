"""Separate draw noise from season risk. Hold NFL outcomes, player pools and formats fixed."""

import numpy as np
import pandas as pd
from engine import PATH, Pool, T, fixtures, frame, impacts, ledger
from real import load
from score import data, estimates, evaluate, price
from stress import one


def check_seed(lg, weight):
    # A fresh block of 150 drafts and 40 schedules per season.
    out = []
    for year in range(2015, 2026):
        p = Pool(lg, year)
        rng = np.random.default_rng(5511000 + year)
        sums = np.zeros((2, len(p.test), 3))
        for j in range(150):
            own = p.deal(rng)
            target = rng.integers(0, T, len(p.test)).astype("i")
            opp = fixtures(40, p.reg, rng)
            for i, w in enumerate([0, weight]):
                shuffled = p.cluster(own, w, 75100000 + year * 1000 + j)
                wa = p.waivers(shuffled)
                _, _, _, A, Z, dm = p.simulate(shuffled, wa, p.test, target)
                sums[i] += np.column_stack(
                    [impacts(A, Z, target, opp, np.full(T, -1, "i")), dm]
                )
        out.append([frame(p, k / 150) for k in sums])
    rates = []
    training = {}
    for i, m in enumerate(["base", "fix"]):
        a = pd.concat([b[i] for b in out])
        training[m] = a[a.season < 2025]
        rates.append(dict(lg=lg, mode=m, **estimates(a, lg)))
    pred = price(out[-1][0], training, lg)
    errors = []
    for label in ["exact", "mix", "league", "mixleague"]:
        errors.extend(evaluate(lg, label, data(label, lg, [2025]), pred))
    return rates, errors


def points(lg, year):
    p = Pool(lg, year)
    own, _, _, _, total, outside, opp, div, _ = load(p)
    act = p.simulate(own)[0]
    rng = np.random.default_rng(202612)
    perm = np.stack([rng.permutation(T) for _ in range(256)])
    fx = perm[
        np.arange(len(perm))[:, None, None],
        opp[0][np.arange(14)[None, :, None], perm.argsort(1)[:, None, :]],
    ].astype("i")
    for label, scores, divisions in [
        ("actual", total, div),
        ("projected", act, None),
        ("rules", act + outside, div),
    ]:
        for kind, fixtures_ in [("exact", opp), ("mix", fx)]:
            yield dict(
                lg=lg,
                year=year,
                mode=label,
                draw=kind,
                **one(scores, fixtures_, divisions),
                **ledger(scores, 14, fixtures_, divisions),
            )


if __name__ == "__main__":
    p = [
        r
        for lg, y in [
            ("sf", 2025),
            ("premium", 2025),
            ("1qb", 2023),
            ("1qb", 2024),
            ("1qb", 2025),
        ]
        for r in points(lg, y)
    ]
    pd.DataFrame(p).to_csv(PATH / "points.csv", index=False)
    fits = []
    scores = []
    for lg in ["sf", "1qb"]:
        rates, errors = check_seed(lg, float((PATH / "weight").read_text()))
        fits.extend(rates)
        scores.extend(errors)
    pd.DataFrame(fits).to_csv(PATH / "second.csv", index=False)
    pd.DataFrame(scores).to_csv(PATH / "second_errors.csv", index=False)
