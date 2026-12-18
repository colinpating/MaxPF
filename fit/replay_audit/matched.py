"""Put synthetic teams on the historical fixtures. No outcome enters the draft."""

import numpy as np
import pandas as pd
from engine import PATH, Pool, T, bracket, frame, impacts
from real import load
from score import estimates


def seasons(lg, year):
    p = Pool(lg, year)
    own, _starters, matched, _core, total, outside, opp, div, _extra = load(p)
    rng = np.random.default_rng(202612)
    perm = np.stack([rng.permutation(T) for _ in range(256)])
    fx = perm[
        np.arange(len(perm))[:, None, None],
        opp[0][np.arange(14)[None, :, None], perm.argsort(1)[:, None, :]],
    ].astype("i")
    rows = []

    def measure(a, samples, tag, division=None):
        table = np.pad(a, ((0, 17 - p.W), (0, 0)))
        path = bracket(table, samples, division)[0]
        pf = a[:14].sum(0)
        row = {
            "lg": lg,
            "year": year,
            "tag": tag,
            "sixth": pf[path[:, 5]].mean(),
            "avg": a[:14].mean(),
            "sd": a[:14].std(),
            "p10": np.quantile(a[:14], 0.1),
            "p90": np.quantile(a[:14], 0.9),
            "pf": pf.mean(),
            "psd": pf.std(),
            "gap": pf.max() - np.median(pf),
            "span": np.ptp(pf),
        }
        if year < 2026:
            row.update(
                champ=pf[path[:, 6]].mean(),
                final=a[-1, path[:, 6]].mean(),
                runner=a[-1, path[:, 7]].mean(),
            )
        rows.append(row)

    base = p.simulate(own)[0]
    measure(total, opp, "actual", div)
    for tag, a in [("observed", matched), ("projected", base)]:
        measure(a, opp, tag)
        measure(a, fx, tag + "_mix")
        measure(a + outside, opp, tag + "_league", div)
    fits = []
    for mode, w in [("base", 0), ("fix", float((PATH / "weight").read_text()))]:
        output = {
            name: np.zeros((len(p.test), 3))
            for name in ["schedule", "reassigned", "rules"]
        }
        for j, team, target, circle in p.cases(150):
            team = p.cluster(team, w, year * 10000 + j)
            kw = {"players": p.test, "target": target} if year < 2026 else {}
            act, _, _, A, B, dm = p.simulate(team, p.waivers(team), **kw)
            selected = fx[np.arange(40 * j, 40 * j + 40) % len(fx)]
            measure(act, circle, mode + "_random")
            measure(act, opp, mode)
            measure(act, selected, mode + "_mix")
            measure(act + outside, opp, mode + "_league", div)
            if year == 2026:
                continue
            for name, schedules, division, addition in [
                ("schedule", opp, None, 0),
                ("reassigned", selected, None, 0),
                ("rules", opp, div, outside),
            ]:
                result = impacts(
                    A + addition, B + addition, target, schedules, division
                )
                output[name] += np.column_stack([result, dm]) / 150
        if year < 2026:
            for name, values in output.items():
                fits.append(
                    dict(
                        lg=lg,
                        year=year,
                        mode=mode,
                        schedule=name,
                        **estimates(frame(p, values), lg),
                    )
                )
    return pd.DataFrame(rows).groupby(
        ["lg", "year", "tag"], as_index=False
    ).mean(), fits


if __name__ == "__main__":
    outcomes = []
    odds = []
    for lg, years in [
        ("sf", [2025, 2026]),
        ("1qb", range(2023, 2027)),
        ("premium", [2025]),
    ]:
        for yr in years:
            df, results = seasons(lg, yr)
            outcomes.append(df)
            odds.extend(results)
            print(lg, yr, flush=True)
    pd.concat(outcomes).to_csv(PATH / "seeding.csv", index=False)
    pd.DataFrame(odds).to_csv(PATH / "schedule.csv", index=False)
