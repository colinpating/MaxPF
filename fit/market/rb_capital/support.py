"""Where same-draft anchors lose support, before reading any returns."""

from market import choose, opportunities, quotes
from panel import LG, inputs, production, save


def quantify(a, q, market, lg):
    m = opportunities(a, q)
    for y, g in q.groupby("start"):
        season = a[a.start.eq(y) & a.pos.eq("RB") & a.games.ge(8) & a.year.eq(1)]
        late = season[~season.high & season.strong]
        high = season[season.high]
        seen = g[g.ok].id.unique()
        potential = late.merge(high, on="start", suffixes=("", "_h"))
        ok = potential[
            (potential.par_h <= potential.par + 1)
            & (potential.total_h <= potential.total + 16)
        ]
        table = m[m.start.eq(y) & m.year_h.eq(1)]
        yield {
            "market": market,
            "lg": lg,
            "year": y,
            "late": len(late),
            "late_seen": late.id.isin(seen).sum(),
            "high": len(high),
            "high_seen": high.id.isin(seen).sum(),
            "late_with_nfl_peer": ok.id.nunique(),
            "late_with_quoted_peer": choose(table, "price").id.nunique(),
            "matched": choose(table, "swap").id.nunique(),
            "strict": choose(table, "strict").id.nunique(),
        }


if __name__ == "__main__":
    data, _ = production()
    records = []
    for lg in LG:
        a = inputs(lg, data)
        for market in ["DP", "KTC"]:
            records.extend(quantify(a, quotes(market, lg), market, lg))
    save(records, "support")
