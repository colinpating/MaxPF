"""Post-score attribution only. Does the quote jump before the rookie plays?"""

import pandas as pd

from archetype_panel import RAW, RUN, panel, prices
from archetypes import BASE


def run():
    rows = []
    meta = (
        pd.read_parquet(RAW / "players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    meta["entry_year"] = meta.draft_year.fillna(meta.rookie_season)
    for lg in ["sf", "1qb"]:
        raw = pd.read_parquet(RUN / f"published-{lg}.parquet")
        d, cover = panel(lg)
        for book in cover:
            if not book["order"]:
                continue
            y, m = book["year"], book["month"]
            june = raw[raw.date.eq(pd.Timestamp(book["order"]))]
            prices_june, _ = prices(june, y, 6, meta)
            subset = d[(d.year == y) & (d.month == m) & (d.rnd == 1)].copy()
            assert len(subset) == 12 and subset.mark.notna().all()
            start = subset.q.to_numpy()
            middle = prices_june.q.loc[subset.id].to_numpy()
            finish = subset.mark.to_numpy()
            rows.append(
                {
                    "lg": lg,
                    "year": y,
                    "month": m,
                    "through_june": 100 * (middle / start - 1).mean(),
                    "after_june": 100 * ((finish - middle) / start).mean(),
                    "net": 100 * (finish / start - 1).mean() - 3,
                }
            )
    scores = pd.DataFrame(rows)
    print(scores.groupby(["lg", "month"]).mean().round(1))
    scores.to_csv(BASE / "archetype_bridge.csv", index=False, float_format="%.8g")


if __name__ == "__main__":
    run()
