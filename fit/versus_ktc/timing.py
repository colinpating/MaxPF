"""When do KTC's prices move? Research only.

Offseason: the 250 most expensive NFL players on January 5 of 2021-26, followed to August 28 with nobody dropped for washing out
(boards.py fills in the ones KTC stopped listing). No games are played in between, so a change is only timing. Season: the same from
August 28 to the next January 5, 2021-25, with that year's rookies on their own.

Everything is KTC $ (score to the power 1.9), added up over a group, as a share of the first day. "up" counts the years the group was
worth more than on the first day. "typical" is the middle player instead of the sum. Rookies join KTC's fixed 0-9,999 scale each
spring, so part of every veteran's summer drop is them coming in. In a swap, compare the two sides.

usage: RAW=... python3 timing.py BOARDS_DIR      Writes timing.json. versus.py puts what the site shows into its own files.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "fit/ktc")]
import one_method as om
from boards import Boards
from market_price import POWER

OFF = ["01-05", "02-15", "03-20", "04-20", "05-10", "07-01", "08-01", "08-28"]          # the NFL draft falls between the fourth and fifth
SEASON = ["08-28", "09-15", "10-15", "11-15", "12-15", "01-05"]
AGES = {"1-3": (1, 3), "4-6": (4, 6), "7+": (7, 99)}                                   # seasons played by January
TOP = 250


def players(t, info):
    """Everyone at the four positions on a roster in season t, with the seasons he'll have played by its end."""
    d = pd.read_parquet(Path(om.RAW) / f"roster_weekly_{t}.parquet", columns=["gsis_id", "position"]).dropna().drop_duplicates("gsis_id")
    d = d[d.position.isin(om.POS)]
    return pd.DataFrame(dict(gid=d.gsis_id, pos=d.position, played=(t + 1 - d.gsis_id.map(info.rookie_season)).fillna(9), ours=1.)).reset_index(drop=True)


def follow(boards, lg, days, seasons, info):
    """KTC $ on every date for the players who were in the top 250 on the first."""
    out = []
    for t in seasons:
        year = lambda day: t + 1 if days is OFF or day == "01-05" else t
        d = players(t, info)
        usd = {day: boards.add(d, lg, f"{year(day)}-{day}").score.fillna(0) ** POWER for day in days}
        d = d.assign(year=year(days[0]), **usd)
        out.append(d[d[days[0]] >= np.sort(d[days[0]])[-TOP]])
    return pd.concat(out, ignore_index=True)


def path(d, days):
    total = d.groupby("year")[days].sum()
    return dict(n=len(d), share=[round(float(total[x].sum() / total[days[0]].sum()), 2) for x in days],
                up=[int((total[x] > total[days[0]]).sum()) for x in days], typical=[round(float((d[x] / d[days[0]]).median()), 2) for x in days])


def best(d, days):
    """The dates it was worth most and least on average, and how often the first beat the second."""
    total = d.groupby("year")[days].sum()
    high, low = total.sum().idxmax(), total.sum().idxmin()
    return dict(high=high, low=low, gap=round(float(total[low].sum() / total[high].sum() - 1), 2), years=int((total[high] > total[low]).sum()))


def picks(boards, lg, days):
    """First-round rookie picks for that year's draft. The archive has them from 2023."""
    d, out = boards.ktc[lg], {}
    for year in range(2023, om.NOW + 1):
        cols = [f"{year} {x} 1st" for x in ("Early", "Mid", "Late")]
        usd = [sum(float(v) ** POWER for v in pd.to_numeric(d.loc[:f"{year}-{day}", cols].iloc[-1], errors="coerce")) for day in days] if set(cols) <= set(d) else []
        if usd and np.isfinite(usd[0]):
            out[year] = [None if not np.isfinite(v) else round(v / usd[0], 2) for v in usd]
    return out


def main():
    boards, out = Boards(sys.argv[1], om.RAW), {}
    info = pd.read_parquet(Path(om.RAW) / "players.parquet").dropna(subset=["gsis_id"]).drop_duplicates("gsis_id").set_index("gsis_id")
    for lg in om.RULE:
        off, on = follow(boards, lg, OFF, range(2020, om.NOW), info), follow(boards, lg, SEASON, range(2021, om.NOW), info)
        group = lambda d, p, a, b: d[(d.pos == p) & d.played.between(a, b)]
        res = out[lg] = dict(
            offseason=dict(days=OFF, years=int(off.year.nunique()), all=path(off, OFF), positions={p: dict(path(off[off.pos == p], OFF), **best(off[off.pos == p], OFF)) for p in om.POS},
                           groups={p: {k: dict(path(x, OFF), **best(x, OFF)) for k, y in AGES.items() for x in [group(off, p, *y)]} for p in om.POS},
                           firsts=picks(boards, lg, OFF[:5])),
            season=dict(days=SEASON, years=int(on.year.nunique()), groups={p: {k: path(group(on, p, *y), SEASON) for k, y in dict(rookie=(1, 1), **{"2-3": (2, 3)}, **{k: v for k, v in AGES.items() if k != "1-3"}).items()}
                                                                            for p in om.POS}))
        for p in om.POS:
            print(lg, p, res["offseason"]["positions"][p], "\n    ", {k: (v["share"], v["up"], v["high"], v["low"], v["gap"], v["years"]) for k, v in res["offseason"]["groups"][p].items()},
                  "\n     season", {k: (v["n"], v["share"], v["up"], v["typical"][-1]) for k, v in res["season"]["groups"][p].items()})
        print(lg, "all", res["offseason"]["all"], "firsts", res["offseason"]["firsts"])
    (HERE / "timing.json").write_text(json.dumps(out, indent=1) + "\n")


def shown(res):
    """What the site needs: each position's change in % on four dates, with the years it was up, then the best and worst dates for
    each career stage, and the season's change for rookies and for players in year seven or later."""
    off, on = res["offseason"], res["season"]
    days = ["03-20", "04-20", "05-10", "08-28"]
    pct = lambda x: round(100 * x - 100)
    return dict(years=off["years"], days=days, change={p: [[pct(v["share"][i]), v["up"][i]] for i in map(OFF.index, days)] for p, v in off["positions"].items()},
                best={p: {k: [v["high"], v["low"], round(100 * v["gap"]), v["years"]] for k, v in g.items()} for p, g in off["groups"].items()},
                season=dict(years=on["years"], **{name: {p: [pct(g[k]["share"][-1]), g[k]["up"][-1]] for p, g in on["groups"].items()}
                                                  for name, k in (("rookie", "rookie"), ("late", "7+"))}))


if __name__ == "__main__":
    main()
