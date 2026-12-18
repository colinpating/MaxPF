"""Summarize payout replays and forward forecasts. Run with PAYOUT_OUT set."""

import sys
from pathlib import Path

import pandas as pd
from replay import FIT, fit

sys.path.insert(0, str(FIT / "level_check"))
from score_levels import metric
from thresholds import PAYOUT as OUT
from thresholds import SETS, om

names = ["live", "raw", "pay"] + (["clean"] if "clean" in SETS else [])


def compare(d, lg, group, by="season"):
    row = metric(d, names, by)
    alt = metric(d, ["raw", "pay"], by)
    return dict(lg=lg, test=group, **row, low=alt["lo_pay"], high=alt["hi_pay"])


def direct(a, lg):
    r = om.RULE[lg][0]
    d = a.copy()
    d["v"] = 100 * d.payout
    levels = {n: lv[r] for n, lv in SETS.items() if n in names}

    def par(df, L):
        return (df.pts - df.g * df.pos.map(L)).clip(lower=0)

    for n, L in levels.items():
        x = par(d, L)
        d[n] = x * (x @ d.v) / (x @ x)
    yield compare(d, lg, "full")
    for y in range(2016, 2026):
        test = d.season == y
        for n, L in levels.items():
            x = par(d, L)
            t = d.season < y
            d.loc[test, n] = x[test] * (x[t] @ d.v[t]) / (x[t] @ x[t])
    z = d[d.season > 2015]
    for p, q in [("all", z), *z.groupby("pos")]:
        yield compare(q, lg, "direct " + p)


def detail(lg, mode, a):
    tag = lg if lg != "premium" else "sf"
    r = om.RULE[tag][0]
    levels = {n: lv[r] for n, lv in SETS.items() if n in names}
    for target in ["payout", "first", "playoffs", "extended", "playoffs_full"]:
        if target == "playoffs_full":
            a = a.assign(playoffs_full=a.playoffs)
        pars = fit(a, target)
        yield dict(lg=lg, mode=mode, target=target, **pars)
    for key, g in [("all", a), *a.groupby("pos")]:
        x = (g.pts - g.g * g.pos.map(levels["pay"])).clip(lower=0)
        dollars = {
            col: (g[col] @ x) / (x @ x)
            for col in ["prize1", "prize2", "prize3", "weekly", "cash"]
        }
        rates = {}
        for n, L in levels.items():
            z = (g.pts - g.g * g.pos.map(L)).clip(lower=0)
            rates[n] = (g.cash @ z) / (z @ z)
        yield dict(lg=lg, mode=mode, target=key, **dollars, **rates)


def main():
    rows = []
    fits = []
    for lg in ["sf", "1qb", "premium"]:
        a = pd.read_csv(OUT / f"{lg}_base.csv")
        if lg != "premium":
            rows.extend(direct(a, lg))
            fits.extend(detail(lg, "all", a))
        fits.extend(
            detail(lg, "overlap", a[a.season >= (2023 if lg == "1qb" else 2025)])
        )
        for mode in ["exact", "mix"] + (["league", "mixleague"] if lg == "1qb" else []):
            b = pd.read_csv(OUT / f"{lg}_{mode}.csv")
            fits.extend(detail(lg, mode, b))
    pd.DataFrame(fits).to_csv(OUT / "detail.csv", index=False)
    pd.DataFrame(rows).to_csv(OUT / "direct.csv", index=False)


def vets(folder, original=None):
    rows = []
    for lg in ("sf", "1qb"):
        d = pd.read_parquet(folder / f"vet_{lg}.parquet")
        if original:
            old = pd.read_parquet(original / f"vet_{lg}.parquet")
            keys = ["pos", "player_id", "t"]
            pd.testing.assert_frame_equal(d[keys], old[keys])
            d[["live", "raw"]] = old[["live", "raw"]]
        for first, last, count in [(2016, 2020, 2920), (2021, 2024, 2387)]:
            z = d[d.t.between(first, last)]
            assert len(z) == count
            for p, g in [("all", z), *z.groupby("pos"), *z.groupby("t")]:
                rows.append(compare(g, lg, f"{first} {p}", "t"))
    pd.DataFrame(rows).to_csv(
        folder / ("veterans.csv" if not original else "unchanged.csv"), index=False
    )


if __name__ == "__main__":
    if len(sys.argv) == 1:
        main()
    else:
        vets(OUT, Path(sys.argv[1]) if sys.argv[1] != "new" else None)
