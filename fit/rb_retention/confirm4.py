"""Apply the committed forward specification without reselecting or tuning."""

import json

import numpy as np
import pandas as pd

from continuous import book4, combine, forward, prepare
from era2 import weekly
from evaluate_retention import summary, weights
from study import HOME, LG, arr, book

LOCK = json.loads((HOME / "frozen4.json").read_text())
SPECS = LOCK["finalists"] + LOCK["stress"]
RULES = ["A", "B", "A_stress", "B_stress"]


def direct(d, vals, lg):
    _, _, _, b, z, y = vals
    strong = d.games1.ge(8) & d["prod"].gt(0)
    for name, use in {
        "strong_late": strong & d.tier.eq(4),
        "other_late": ~strong & d.tier.eq(4),
        "early": d.tier.le(2),
        "r1": d.tier.eq(1),
        "r23": d.tier.eq(2),
        "strong_early": strong & d.tier.le(2),
    }.items():
        use &= d.year.eq(1) & d.entry.between(2016, 2023)
        sub = d[use].reset_index(drop=True)
        err = np.column_stack([b, z])[use] - y[use, None]
        wc, wp = weights(sub)
        for j, rule in enumerate(["live", *RULES]):

            def ci(w, e=err[:, j]):
                return np.quantile(w[1:] @ e, [0.025, 0.975])

            yield {
                "lg": lg,
                "group": name,
                "rule": rule,
                "players": len(sub),
                "classes": sub.entry.nunique(),
                "real": wc[0] @ y[use],
                "bias": wc[0] @ err[:, j],
                "class_lo": ci(wc)[0],
                "class_hi": ci(wc)[1],
                "player_lo": ci(wp)[0],
                "player_hi": ci(wp)[1],
            }


def detailed(d, lg, name, use, vals, width, h, full=False):
    mask = np.asarray(use)
    for row in summary(
        d[mask].reset_index(drop=True),
        lg,
        name if full else "year_" + name,
        "p",
        h,
        *[a[mask] for a in vals],
        width,
        rules=RULES,
    ):
        row["sample"] = name
        yield row


def score(lg, w):
    train, allrb, p = prepare("later", lg, w)
    pred, coefs = forward(train, allrb, lg, SPECS)
    untouched = allrb.year.values[:, None] + np.arange(1, 6) > 5
    base = arr(allrb, "base")
    assert np.all(pred[:, untouched] == base[untouched])
    assert np.isfinite(allrb.factor).all()
    # Both sides are revalued at the horizon of the anchor.
    rows = []
    counts = []
    bias = []
    parameters = []
    for t, models in coefs.items():
        for rule, m in zip(RULES, models):
            parameters.append(dict(lg=lg, t=t, rule=rule, **m))
    for test in ["primary", "five", "recent", "redraw"]:
        filter_by = {
            "primary": allrb.entry.le(2023),
            "five": allrb.t.le(2020),
            "recent": allrb.t.ge(2022),
            "redraw": allrb.entry.le(2023),
        }[test]
        # Include calendar peers outside entry filters when also subject to an update.
        ix = allrb.t.isin(allrb.t[filter_by])
        d = allrb[ix].reset_index(drop=True)
        n = {"primary": 3 - d.year, "redraw": 3 - d.year, "five": 5, "recent": 1}[test]
        quote = pred[:, ix]
        assert (d.t + n <= 2025).all() or test in ("primary", "redraw")
        live = d.entry.ge(2016) & filter_by[ix].values
        # Unscored 2024 rookies need one observed year solely as peers in 2024.
        if test in ["primary", "redraw"]:
            assert (d.t[live] + n[live] <= 2025).all()
            n = np.minimum(n, 2025 - d.t)
        outcomes = "other" if test == "redraw" else "cash"
        panel = book4(d, p, quote, n, truth=outcomes, validate=test == "primary")
        vals = combine(panel)
        width = np.array(
            LOCK["widths"][lg][
                {
                    "primary": "primary",
                    "redraw": "primary",
                    "five": "five",
                    "recent": "one",
                }[test]
            ]
        )
        h = "2/1" if test in ["primary", "redraw"] else n
        rows.extend(detailed(d, lg, test, live, vals, width, h, True))
        if test == "redraw":
            continue
        for year in sorted(d.entry[live].unique()):
            rows.extend(
                detailed(
                    d, lg, f"{test}_{year}", live & d.entry.eq(year), vals, width, h
                )
            )
        if test == "recent":
            rows.extend(
                detailed(
                    d, lg, "forward", live & d.entry.ge(2023), vals, width, 1, True
                )
            )
            for y in [2023, 2024, 2025]:
                rows.extend(
                    detailed(d, lg, f"return_{y}", live & d.t.eq(y - 1), vals, width, 1)
                )
            continue
        for tier in [1, 2, 4]:
            mask = live & d.tier.eq(tier)
            rows.extend(
                detailed(d, lg, f"{test}_tier{tier}", mask, vals, width, h, True)
            )
            for typ, (_, cnt, _) in panel[0].items():
                for checkpoint in [0, 1, 2]:
                    use = mask & (d.year.eq(checkpoint) if checkpoint else True)
                    counts.append(
                        {
                            "lg": lg,
                            "test": test,
                            "tier": tier,
                            "checkpoint": checkpoint,
                            "kind": typ,
                            "pairs": cnt[use].sum(),
                            "players": d.player_id[use & (cnt > 0)].nunique(),
                            "available": d.player_id[use].nunique(),
                        }
                    )
        for typ in ["vet", "pick", "young", "no_picks"]:
            group = combine(panel, ["vet", "young"] if typ == "no_picks" else [typ])
            rows.extend(detailed(d, lg, test + "_" + typ, live, group, width, h))
        for j in [1, 2]:
            rows.extend(
                detailed(
                    d, lg, f"{test}_y{j}", live & d.year.eq(j), vals, width, h, True
                )
            )
        rows.extend(
            detailed(d, lg, test + "_formats", live & d.t.ge(2018), vals, width, h)
        )
        mask = live & d.year.eq(1) if test == "primary" else live
        vets = combine(panel, ["vet"])
        # Independent original-book comparison, identical quote vector and matches.
        old = book(
            d[mask].reset_index(drop=True),
            p[p.kind.eq("vet") & p.t.isin(d.t[mask])],
            2 if test == "primary" else 5,
            quote[:, mask],
        )
        for new, ref in zip(vets, old):
            np.testing.assert_allclose(new[mask], ref, atol=1.0e-7)
        rows.extend(detailed(d, lg, test + "_original", mask, vets, width, h))
        if test == "primary":
            bias.extend(direct(d, vals, lg))
            # Descriptive breakdown of the direct-bias cohorts.
            strong = d.games1.ge(8) & d["prod"].gt(0)
            for name, group in [
                ("strong_late", strong & d.tier.eq(4)),
                ("other_late", ~strong & d.tier.eq(4)),
                ("r13", d.tier.le(2)),
            ]:
                rows.extend(
                    detailed(d, lg, name, live & d.year.eq(1) & group, vals, width, 2)
                )
        print(lg, test, int(vals[1][live].sum()), flush=True)
    return rows, counts, bias, parameters


def run():
    w, _ = weekly(2025)
    outputs = [score(lg, w) for lg in LG]
    for name, rows in zip(["checks4", "pairs4", "direct4", "history4"], zip(*outputs)):
        pd.DataFrame(rows[0] + rows[1]).to_csv(
            HOME / f"{name}.csv", index=False, float_format="%.9g"
        )


if __name__ == "__main__":
    run()
