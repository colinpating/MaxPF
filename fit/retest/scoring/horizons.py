"""Extra age checks, never used for selection. First two books of interest are season 1-5 and 6+."""

from rescore import O, D, pd, np, lookup, load, recipes, timing, settle, aggregate


def run(lg):
    ctx = lookup(lg)
    delta = pd.read_pickle(O / f"deltas-{lg}.pkl")
    for c, *_ in recipes():
        if c[1:] not in ["08", "42", "14", "31", "83", "03", "02", "24", "60", "13"]:
            continue
        z = load(c, lg, ctx)
        years = list(map(int, z.origin.iloc[0].split(",")))
        scores = settle(z, c, ctx[0], delta)
        for period, cut in [
            ("five", lambda y: y <= 2021),
            ("six", lambda y: y <= 2020),
            ("recent", lambda y: y >= 2022),
        ]:
            eligible = [y for y in years if cut(y + int(timing(c) == "nfl"))]
            if not eligible:
                continue
            keep = z.t.isin(eligible)
            vals = {
                k: a[keep]
                for k, a in scores.items()
                if k in ["live", "market", "earned"]
            }
            for r in aggregate(z[keep], eligible, c, vals):
                yield dict(code=c, lg=lg, period=period, **r)


if __name__ == "__main__":
    x = pd.DataFrame([r for lg in ["sf", "1qb"] for r in run(lg)])
    x.to_csv(D / "scoring" / "horizons.csv", index=False, float_format="%.7f")
    print(
        x.query("code in ['R08','R42','A08','R14','A42'] and mark=='earned'")[
            ["lg", "code", "period", "cash_fraction", "book", "mean", "blocks"]
        ]
        .round(2)
        .to_string(index=False)
    )
