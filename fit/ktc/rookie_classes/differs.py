"""When our rookie prices and the rookie rankings disagreed most, who was right? Research only, no price changes.

For each class, compares our price with what players ranked at the same spot in other classes have returned, and takes the four
rookies we liked most and least against their ranking. The price is fitted without his class and leans toward the rankings
late, as the live one does (rank_pull.py). Rankings are from after the NFL draft, so both sides knew where he went.

usage: python3 differs.py INPUTS LATEST.json PROSPECTS     (PROSPECTS is a checkout of the private prospect model)
Writes differs.json, totals only. The Desk shows the first line of each league under "Where we differ from the rankings".
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import late
import rank_pull
import study

EACH, LAST = 4, 60


def panel(lg, inputs, latest, prospects):
    ranks = pd.concat([pd.read_csv(study.HERE / "mfl_ranks.csv"), pd.read_csv(inputs / "orders.csv").rename(columns={"slot": "rank"})])
    at = ranks[ranks.league == lg].drop_duplicates(["cls", "gsis_id"]).set_index(["cls", "gsis_id"])["rank"]
    d = late.panel(lg, inputs, latest, prospects)
    d = d[d.cls.between(2010, 2025)].reset_index(drop=True)
    d["rank"] = [at.get((c, g), np.nan) for c, g in zip(d.cls, d.gsis_id)]
    done = d[d.cls <= study.SETTLED]
    for c, z in d.groupby("cls"):       # what each rank returned, from classes that aren't this one
        returned, off = rank_pull.returns(done[done.cls != c])
        d.loc[z.index, "ours"] = rank_pull.pull(z.price, z["rank"], returned, off)
        d.loc[z.index, "worth"] = np.asarray(returned)[z["rank"].fillna(rank_pull.LAST).clip(1, rank_pull.LAST).astype(int) - 1]
    d = d[d["rank"] <= LAST].copy()
    d["gap"] = d.ours - d.worth
    return d


def total(z):
    ahead = (z.got - z.worth).groupby(z.cls).sum()
    return dict(players=len(z), ours=round(z.ours.mean()), pick=round(z.worth.mean()), returned=round(z.got.mean()),
                beat=round(float((z.got > z.worth).mean()), 2), classes_ahead=int((ahead > 0).sum()), classes=len(ahead))


def main():
    inputs, latest, prospects = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
    out = dict(each=EACH, first=2010, last=2025)
    for lg in ("sf", "1qb"):
        d = panel(lg, inputs, latest, prospects).sort_values("gap")
        res = out[lg] = {}
        for side, z in (("higher", d.groupby("cls").tail(EACH)), ("lower", d.groupby("cls").head(EACH))):
            res[side] = total(z)
            res[side]["checks"] = dict(
                without_five_best=total(z.sort_values("got").iloc[:-5]), ranked_4_on=total(z[z["rank"] > 3]),
                y2010_19=total(z[z.cls < 2020]), y2022_25=total(z[z.cls > 2021]),
                by_position={p: total(z[z.pos == p]) for p in study.one_method.POS if (z.pos == p).any()})
        # how much of each dollar of disagreement came back, over everyone ranked in the top 60
        for name, z in (("all", d), ("2010-19", d[d.cls < 2020]), ("ranks 4-36", d[d["rank"].between(4, 36)])):
            pick, gap = np.linalg.lstsq(z[["worth", "gap"]].to_numpy(float), z.got.to_numpy(float), rcond=None)[0]
            res.setdefault("came_back", {})[name] = dict(pick=round(float(pick), 2), gap=round(float(gap), 2))
    (study.HERE / "differs.json").write_text(json.dumps(out) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
