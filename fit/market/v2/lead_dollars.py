"""Re-express the existing zero-cost comparisons in opening-season dollars.

Run with the archived v2 inputs. Save only season aggregates. No fitted prices,
grade decisions, exit flags or samples are altered.
"""

import json

import numpy as np
import pandas as pd


def marked(d):
    """Reprice the exit share in the original board's units, at its original rate."""
    if not (d.q.gt(0).all() and d.cost.gt(0).all()):
        raise ValueError("Invalid opening price")
    budget = d.cost / d.q
    np.testing.assert_allclose(budget, budget.iloc[0])
    change = (d.mark - d.q) * budget
    np.testing.assert_allclose(change, (d.mark / d.q - 1) * d.cost, atol=1e-9)
    return change


def matched(lg, raw):
    from archetype_panel import RUN
    from panels import ROLES, markets, pairs, signals
    from study import combine, outcomes, price

    ids = pd.read_csv(RUN / "ids.csv", low_memory=False)
    aug, may, _, _ = markets(RUN, ids, lg)
    model = pd.concat([pd.read_parquet(RUN / f"model-{p}.parquet") for p in ROLES])
    obs = outcomes(aug, lg)
    for y in may:
        z = raw[raw.year.eq(y) & raw.month.eq(8)].set_index("id")
        assert z.index.equals(aug[y].index[:180])
        aug[y]["age"] = z.age
        cases = signals(aug[y], may[y], model[model.lg.eq(lg)], y)
        for h in ["H3", "H1"] if lg == "1qb" else ["H3"]:
            book = pd.DataFrame(pairs(cases[h], 1.05)).assign(year=y)
            d = combine(book, obs)
            cash = price(d, "winning", 0).net
            market = price(d, "market", 0).net
            # v2 measured the change in the pair spread as % of side B.
            dollars = market * d.b.map(z.cost) / 100
            change = marked(z)
            np.testing.assert_allclose(
                dollars, d.a.map(change) - d.b.map(change), atol=1e-8
            )
            yield {
                "lg": lg,
                "h": h,
                "year": y,
                "payout": cash.mean(),
                "pct": market.mean(),
                "resale": dollars.mean(),
                "n": cash.count(),
                "marks": market.count(),
                "common": (cash + dollars).count(),
                "joint": (cash + dollars).mean(),
            }


def profiles(lg, raw):
    from archetypes import groups, mean, targets

    data = targets(raw, "market", 0)
    for h, mask in groups(data, lg).items():
        if h not in {"A", "B", "F", "G"}:
            continue
        selected = data.assign(focal=mask)
        (month,) = selected.loc[mask, "month"].unique()
        for y, z in selected[selected.month.eq(month)].groupby("year"):
            z = z.assign(resale=marked(z), payout=z.pay - z.cost)
            z["joint"] = z.payout + z.resale
            a, b = z[z.focal], z[z.rnd.eq(0)]
            if a.empty:
                continue

            def difference(name, a=a, b=b):
                return mean(a, name) - mean(b, name)

            yield {
                "lg": lg,
                "h": h,
                "year": y,
                "payout": difference("payout"),
                "pct": difference("gross"),
                "resale": difference("resale"),
                "n": a.payout.count(),
                "marks": a.resale.count(),
                "common": a.joint.count(),
                "joint": difference("joint"),
            }


def verify(frame):
    from panels import HERE

    # Reproduce each season in the registered tests, including missing data.
    for old, file, field in [
        (True, "blocks", "estimate"),
        (False, "archetype_years", "effect"),
    ]:
        source = pd.read_csv(HERE / "no_cost" / f"{file}.csv")
        tests = frame[frame.h.str.startswith("H") == old]
        keys = ["lg", "h", "year"]
        for claim, col, num in [("winning", "payout", "n"), ("market", "pct", "marks")]:
            x = source[source.claim.eq(claim)].set_index(keys)
            y = tests.set_index(keys)
            assert len(x[x.index.isin(y.index)]) == len(y)
            np.testing.assert_allclose(
                x.loc[y.index, field], y[col], rtol=1e-6, atol=1e-6
            )
            np.testing.assert_array_equal(x.loc[y.index, "n"], y[num])


def run():
    from archetype_panel import panel
    from panels import HERE

    rows = []
    coverage = pd.read_csv(HERE / "archetype_coverage.csv").set_index(
        ["lg", "year", "month"]
    )
    for lg in ("sf", "1qb"):
        raw, log = panel(lg)
        for rec in log:
            y, m = rec["year"], rec["month"]
            old = coverage.loc[lg, y, m]
            assert (old.opening, old.closing) == (rec["opening"], rec["closing"])
            assert rec["checkpoint"] == int(old.opening[:4]) - 1
            assert rec["checkpoint"] == y - (2 if m == 11 else 1)
            np.testing.assert_allclose(rec["rate"], old.rate, rtol=1e-6)
            z = raw[raw.year.eq(y) & raw.month.eq(m)]
            np.testing.assert_allclose(z.cost, z.price * old.rate, rtol=1e-6)
        rows.extend(matched(lg, raw))
        rows.extend(profiles(lg, raw))
    frame = pd.DataFrame(rows)
    verify(frame)
    path = HERE / "no_cost" / "lead_years.json"
    path.write_text(
        json.dumps(frame.round(9).to_dict(orient="records"), allow_nan=False, indent=2)
        + "\n"
    )
    print(
        frame.groupby(["lg", "h"])[["payout", "pct", "resale", "joint"]].mean().round(3)
    )


if __name__ == "__main__":
    run()
