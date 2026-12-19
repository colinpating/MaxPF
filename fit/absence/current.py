"""Explain movements using only the public Week 14 export and NFL context."""

import json

import numpy as np
import pandas as pd
from book import W
from confirm import LOCK, SETTINGS
from prospect_years import annual_prices, future
from reasons import HOME, SPEC, K, attach, new_weight, weekly, weekly_weight

C = K / "current"
YEARS = [f"t{year}" for year in range(2027, 2032)]


def at_week(d, w):
    hist = weekly()
    stats = hist[(hist.season == 2026) & (hist.week <= w) & hist.carries.notna()]
    g = (
        d.career_games
        - d.g
        + d.player_id.map(stats.groupby("player_id").size()).fillna(0)
    )
    q = attach(d.assign(career=g), week=w)
    old = weekly_weight(q.pos, g, q.exp, w, SPEC)
    new = new_weight(q, SETTINGS, w)
    return old, new, q


def rebuild(lg):
    board = pd.read_csv(C / "prospect_recent.csv")
    sf = pd.read_csv(C / ("dynasty_title" + ("" if lg == "sf" else "_1qb") + ".csv"))
    sf["quote"] = sf[YEARS].values @ W
    d = sf[sf.exp.le(1) & sf.prior_weight.notna()].copy().reset_index(drop=True)
    d = d.assign(t=2026, year=1 + d.exp, entry=2026 - d.exp)
    annual_prices(board, lg, board["title_" + lg])
    shares = json.loads((K / f"rookie_shares_{lg}.json").read_text())["shares"]
    p = board.set_index("player_id").loc[d.player_id]
    prior = np.array(
        [
            [future(r, lg, y, shares[r.pos]["share"]) for y in range(2027, 2032)]
            for _, r in p.iterrows()
        ]
    )
    old, new, q = at_week(d, 14)
    np.testing.assert_allclose(q.career, q.career_games)
    np.testing.assert_allclose(q.prior_weight, old)
    nfl = (q[YEARS].values - prior * old[:, None]) / (1 - old[:, None])
    assert np.min(nfl) > -1e-7
    q["prior"] = prior @ W
    q["nfl"] = nfl @ W
    q["new"] = new
    q["after"] = q.quote + (new - old) * (q.prior - q.nfl)
    for key, rule in LOCK["diagnostics"].items():
        q[key] = q.quote + (new_weight(q, rule) - old) * (q.prior - q.nfl)
    week = np.array([at_week(d, i)[:2] for i in range(15)])
    step = np.diff(week, axis=0)
    np.testing.assert_allclose(week[0][:, d.exp == 0], 1)
    print(
        lg,
        "weekly weight maxima (live, shadow, added change)",
        *np.max(abs(step), axis=(0, 2)),
        np.max(abs(step[:, 1] - step[:, 0])),
    )
    print(
        lg,
        "max extra change in price at fixed Week 14 endpoints",
        np.max(abs((step[:, 1] - step[:, 0]) * (q.prior - q.nfl).values)),
    )
    q["delta"] = q.after - q.quote
    q["incumbent"] = q.player_id.map(incumbents())
    desk = json.loads((C / "desk" / f"trades-{lg}.json").read_text())
    prices = sf.drop_duplicates("name", keep=False).set_index("name").quote.to_dict()
    changes = q.set_index("name").delta.to_dict()
    trades = []
    for r in desk["comparisons"]:
        aliases = {
            "KC Concepcion Jr.": "KC Concepcion",
            "Travis Etienne Jr.": "Travis Etienne",
            "Oronde Gadsden": "Oronde Gadsden II",
            "James Cook III": "James Cook",
        }
        a, b = [aliases.get(r[side], r[side]) for side in ["send", "receive"]]
        if a in prices and b in prices:
            margin = prices[b] - prices[a]
            new_margin = margin + changes.get(b, 0) - changes.get(a, 0)
            trades.append([a, b, *r["raw"], prices[a], prices[b], margin, new_margin])
    z = pd.DataFrame(
        trades,
        columns=["send", "receive", "ktc_a", "ktc_b", "a", "b", "before", "after"],
    )
    assert len(z) == len(desk["comparisons"])
    print(
        lg,
        "Desk names matched",
        len(z),
        len(desk["comparisons"]),
        "flips",
        sum(z.before * z.after < 0),
    )
    print(
        z.loc[(z.before - z.after).abs().nlargest(4).index]
        .round(3)
        .to_string(index=False)
    )
    return q


def incumbents():
    w = weekly()
    ids = w.set_index("player_id").display_name.to_dict()
    # Include veteran names in lookup without using subsequent playing time.
    from labels import RAW

    ids.update(
        pd.read_parquet(RAW / "players.parquet")
        .set_index("gsis_id")
        .display_name.to_dict()
    )
    b = w[(w.season == 2026) & (w.week <= 14) & w.reason.eq("blocked")]
    return b.groupby("player_id").ahead.agg(lambda x: x.mode().iat[0]).map(ids)


if __name__ == "__main__":
    q = rebuild("sf")
    one = rebuild("1qb")
    d = q.merge(
        one[["player_id", "quote", "after", "delta"]],
        on="player_id",
        suffixes=("", "1"),
    )
    d["size"] = d[["delta", "delta1"]].abs().max(axis=1)
    print("changed", sum(d["size"] > 1e-9), "of", len(d))
    top = d.nlargest(10, "size")[
        [
            "name",
            "pos",
            "pick",
            "year",
            "blocked",
            "active_blocked",
            "injured",
            "incumbent",
            "prior_weight",
            "new",
            "prior",
            "nfl",
            "quote",
            "after",
            "quote1",
            "after1",
        ]
    ]
    top.to_csv(HOME / "movers.csv", index=False, float_format="%.5f")
    print(top.round(3).to_string(index=False))
    print(
        d.loc[
            d.name.isin(
                ["Ty Simpson", "Jeremiyah Love", "Jonah Coleman", "Jaxson Dart"]
            ),
            ["name", "quote", "after", "medical", "cash", "full"],
        ].round(3)
    )
