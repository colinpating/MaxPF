"""Additional guards for frozen diagnostic contrasts. No promotion by these tests."""

import numpy as np
import pandas as pd
from book import book4, combine, summary, widths
from confirm import LOCK, portfolio
from reasons import HOME, LEAGUES, panel, prediction
from seven import check


def stress(lg):
    options = LOCK["diagnostics"]

    def preds(d):
        return np.stack([prediction(d, s) for s in options.values()])

    tr, _ = panel("early", lg)
    bands = widths(tr, preds(tr))
    allrows, peers = portfolio(lg)
    for test, select in [
        ("primary", allrows.entry.le(2023)),
        ("five", allrows.t.le(2020)),
        ("recent", allrows.t.ge(2022)),
    ]:
        mask = allrows.t.isin(allrows.t[select])
        d = allrows[mask].reset_index(drop=True)
        keep = (select[mask].values & d.entry.ge(2016)).to_numpy()
        n = {"primary": np.minimum(3 - d.year, 2025 - d.t), "five": 5, "recent": 1}[
            test
        ]
        vals = combine(book4(d, peers, preds(d), n))
        cuts = {test: keep}
        if test == "recent":
            cuts["forward"] = keep & d.entry.ge(2023)
        else:
            for tier in [1, 2, 4]:
                cuts[f"{test}_tier{tier}"] = keep & d.tier.eq(tier)
        for name, m in cuts.items():
            yield from summary(
                d[m].reset_index(drop=True),
                lg,
                name,
                "p",
                "2/1" if test == "primary" else n,
                *[x[m] for x in vals],
                bands["one" if test == "recent" else test],
                rules=list(options),
            )
        print(lg, test, flush=True)


if __name__ == "__main__":
    rows = []
    for lg in LEAGUES:
        rows.extend(stress(lg))
    pd.DataFrame(rows).to_csv(HOME / "stress.csv", index=False, float_format="%.8f")
    pd.DataFrame(
        [
            dict(rule=name, **r)
            for lg in LEAGUES
            for name, s in LOCK["diagnostics"].items()
            for r in check(lg, s)
        ]
    ).to_csv(HOME / "stress-seven.csv", index=False, float_format="%.6f")
