"""Do tight ends who caught little in college fall short of our prices? The evidence for the weekly review's flag.

Groups tight ends by their best college season: receiving yards per team pass attempt, adjusted for the defenses faced, over
all his team's games. Players with one college season are listed apart, since one year says little about a convert such as
Jimmy Graham.

Draft price: tight ends drafted 2010-25, our price fitted without his class against what he returned (study.py's dollars).
NFL forecast: after each of his first four seasons, our forecast replayed on earlier outcomes only, against the points above
replacement that followed, for up to five seasons, each after the first counting 8% less.

usage: python3 tight_ends.py INPUTS LATEST.json PROSPECTS     (PROSPECTS is a checkout of the private prospect model)
Writes tight_ends.json, totals only.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import late
import study

om = study.one_method
GROUPS = {"under 1.25": (-1, 1.25), "1.25-1.6": (1.25, 1.6), "over 1.6": (1.6, 9)}
DAY_TWO = 105          # rounds 1-3


def split(d, ours, actual):
    """Our number against what followed, by group and draft range."""
    out = {}
    for where, q in (("rounds 1-3", d.pick <= DAY_TWO), ("rounds 4-7", d.pick > DAY_TWO)):
        picks = {name: q & (d.seasons > 1) & (d.share > lo) & (d.share <= hi) for name, (lo, hi) in GROUPS.items()}
        for name, keep in {**picks, "one college season": q & (d.seasons == 1)}.items():
            g = d[keep]
            if len(g):
                out.setdefault(where, {})[name] = dict(players=len(g), ours=round(g[ours].mean(), 1), actual=round(g[actual].mean(), 1),
                                                       median=round(g[actual].median(), 1), beat=int((g[actual] > g[ours]).sum()))
    return out


def main():
    inputs, latest, prospects = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
    s = pd.DataFrame(json.loads((prospects / "outputs/te_seasons.json").read_text())["rows"])
    role = s[s.games > 0].groupby(["player", "draft_class"]).agg(seasons=("season", "size"), share=("yptpa_all_adj", "max"))
    out = {}
    cur, board = pd.read_csv(study.K / "current/dynasty_title.csv"), pd.read_csv(study.K / "current/prospect_recent.csv")
    import nflweek
    rows, _ = om.panel(nflweek.evidence_week(om.RAW, om.NOW), cur, expanded=True, prospects=board)
    rows = rows[(rows.g + rows.prev >= 4) | (rows.exp.between(0, 3) & (rows.pick < 300))]
    for lg in ("sf", "1qb"):
        d = late.panel(lg, inputs, latest, prospects)
        d = d[(d.pos == "TE") & d.cls.between(2008, 2025)].merge(role, left_on=["name", "cls"], right_index=True)
        out[lg] = dict(draft_price=split(d[d.cls >= 2010], "price", "got"), nfl_forecast={})
        rule = om.RULE[lg][0]
        past = []
        for t in range(2013, om.NOW - 1):
            forecast = om.project(rows, lg, t)
            z = rows[(rows.t == t) & (rows.t + rows.h < om.NOW) & (rows.pos == "TE") & rows.exp.between(0, 3) & rows.player_id.isin(d.gsis_id)]
            off = 1.08 ** -(z.h - 1)
            past.append(z.assign(ours=forecast.values[forecast.index.get_indexer(z.player_id), z.h.values - 1] * off,
                                 actual=np.maximum(0, z["total" + rule] - z.games * om.LV[rule]["TE"]) * off))
        z = pd.concat(past).groupby(["player_id", "t", "exp"])[["ours", "actual"]].sum().reset_index()
        z = z.merge(d[["gsis_id", "pick", "seasons", "share"]], left_on="player_id", right_on="gsis_id")
        for year, g in z.groupby("exp"):
            out[lg]["nfl_forecast"][f"after season {int(year) + 1}"] = split(g, "ours", "actual")
    (study.HERE / "tight_ends.json").write_text(json.dumps(out) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
