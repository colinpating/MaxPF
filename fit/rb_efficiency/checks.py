"""Diagnostics only. Do not use these slices to select a pricing rule."""

from fit.rb_efficiency.scoring import np, pd, EXTRA, D, FEATS, PAR, price, boot, bounds


def probes():
    a = pd.read_parquet(EXTRA / "panel.parquet")
    rows = []
    from fit.rb_efficiency.examples import NAMES

    for _, v in a[(a.t == 2026) & a.name.isin(NAMES)].iterrows():
        g = a[(a.week == 14) & (a.t >= 2018) & ((a.carries - v.carries).abs() <= 10)]
        rows.append([v["name"], len(g), g.ngs.count(), *g[FEATS].median()])
    pd.DataFrame(rows, columns=["player", "n", "tracked", *FEATS]).to_csv(
        D / "matched.csv", index=False, float_format="%.5f"
    )
    pred = pd.read_parquet(EXTRA / "pred.parquet")
    # Form the low/high efficiency groups from out-of-time *forecasts* alone.
    records = []
    for h, q in pred[(pred.t >= 2016) & (pred.targetYear <= 2025)].groupby("h"):
        v = q.copy()
        v["d"] = v.carry1 - v.carry0
        v["miss"] = v.carry - v.carry0
        for band, g in v.groupby(pd.qcut(v.d, 5, labels=False)):
            e = g.groupby("t").miss.agg(["sum", "size"])
            sims = boot(e)
            lo, hi = bounds(sims[:, 0] / sims[:, 1])
            records.append(
                [
                    h,
                    band + 1,
                    len(g),
                    g.carry0.mean(),
                    g.carry1.mean(),
                    g.carry.mean(),
                    g.miss.mean(),
                    lo,
                    hi,
                ]
            )
    pd.DataFrame(
        records, columns="ahead quintile n control efficiency actual miss lo hi".split()
    ).to_csv(D / "warning.csv", index=False, float_format="%.6f")
    interval_table(pred)


def interval_table(pred, folder=D, scratch=EXTRA):
    # Leave one origin out of descriptive lifetime intervals. No true past
    # end-of-2025 settlements could have existed at an origin in 2016–24.
    notes = []
    for lg in PAR:
        d = price(lg, pred, scratch)
        v = d[d.anchor].copy()
        v["band"] = pd.cut(v.old, [-1, 37, 100, 300, np.inf])
        for key in ("blend", "market"):
            for rule in ("old", "new"):
                correct = []
                widths = []
                for (t, band), g in v.groupby(["t", "band"], observed=True):
                    training = v[(v.t != t) & (v.band == band)]
                    width = (training[key] - training[rule]).abs().quantile(0.8)
                    widths.extend([width * 2] * len(g))
                    correct.extend((g[key] - g[rule]).abs() <= width)
                notes.append(
                    [lg, key, rule, len(correct), np.mean(correct), np.mean(widths)]
                )
    pd.DataFrame(notes, columns="format settle model n coverage width".split()).to_csv(
        folder / "lifetime_intervals.csv", index=False, float_format="%.5f"
    )


if __name__ == "__main__":
    probes()
