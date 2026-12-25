"""Pull late rookie prices partway toward what their place in rookie rankings has returned.

The prospect model prices a rookie from his NFL draft slot, age and college record. Late in the draft it stays high on
players that rookie drafters pass on, such as blocking tight ends and undersized backs. Past the START-th rookie his price
moves toward what that rank has returned, up to WEIGHT of the way by FULL. It fades in on a log scale, so no single place in
the rankings moves a price sharply. Nobody ranked in the top START changes. A player on no list moves halfway toward what
such players have returned.

usage: python3 rank_pull.py INPUTS LATEST.json PROSPECTS
Writes rank_pull.json: the rule, what each rank returned (settled classes, 2010-21) and the test. The prospect model keeps a
copy in boards/ and applies it to the 2027 class with tools/late_rookies.py.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

import late
import study

START, FULL, WEIGHT, LAST = 24, 60, .5, 80


def basis(rank):
    r = np.log(np.clip(np.asarray(rank, float), 1, LAST))
    return np.column_stack([np.ones(len(r)), r, r ** 2])


def curve(rank, got):
    """Smooth average return by rank: a log-quadratic mean, so a class of busts can't drive it below zero."""
    x, y = basis(rank), np.maximum(got, 0)
    loss = lambda b: (np.exp(np.clip(x @ b, -10, 9)) - y * (x @ b)).sum() / max(y.mean(), 1) + .01 * (b[1:] ** 2).sum()
    b = minimize(loss, np.array([np.log(y.mean() + 1), 0, 0]), method="BFGS").x
    return np.exp(basis(np.arange(1, LAST + 1)) @ b)


def returns(d):
    """What each rank returned, and what players on no list did."""
    on = d["rank"].notna()
    return curve(d["rank"][on], d.got[on].values), max(d.got[~on].mean(), 0)


def pull(price, rank, returned, off):
    """New price. returned[r - 1] is what rank r has returned, off what a player on no list has."""
    rank = np.asarray(rank, float)
    r = np.nan_to_num(rank, nan=LAST)
    w = WEIGHT * np.log(np.clip(r, START, FULL) / START) / np.log(FULL / START)
    toward = np.where(np.isnan(rank), off, np.asarray(returned)[np.clip(r, 1, LAST).astype(int) - 1])
    return (1 - w) * np.asarray(price, float) + w * toward


def picks(d, price, lo, hi):
    """Follow the board with everyone left: at each spot take the best price among players nobody has taken by then."""
    out = []
    for c, g in d.groupby("cls"):
        for s in range(lo, hi + 1):
            left = g[(g["rank"] >= s) | g["rank"].isna()]
            i = price[left.index].idxmax()
            out.append((c, g["name"][i], g.got[i]))
    return pd.DataFrame(out, columns=["cls", "name", "got"])


def main():
    inputs, latest, prospects = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
    ranks = pd.concat([pd.read_csv(study.HERE / "mfl_ranks.csv"), pd.read_csv(inputs / "orders.csv").rename(columns={"slot": "rank"})])
    out = dict(start=START, full=FULL, weight=WEIGHT, returned={}, off_list={}, test={})
    for lg in ("sf", "1qb"):
        d = late.panel(lg, inputs, latest, prospects)
        d = d[d.cls.between(2010, 2025)].reset_index(drop=True)
        at = ranks[ranks.league == lg].drop_duplicates(["cls", "gsis_id"]).set_index(["cls", "gsis_id"])["rank"]
        d["rank"] = [at.get((c, g), np.nan) for c, g in zip(d.cls, d.gsis_id)]
        done = d[d.cls <= study.SETTLED]
        by_rank, off = returns(done)
        out["returned"][lg], out["off_list"][lg] = [round(float(v), 2) for v in by_rank], round(float(off), 2)
        d["new"] = 0.
        for c, z in d.groupby("cls"):       # each class is judged on a curve that never saw it
            d.loc[z.index, "new"] = pull(z.price, z["rank"], *returns(done[done.cls != c]))
        res = out["test"][lg] = {}
        for era, (a, b) in dict(all=(2010, 2025), **late.ERAS).items():
            z = d[d.cls.between(a, b)]
            old, new = [picks(z, z[k], 13, 48).groupby("cls").got.mean() for k in ("price", "new")]
            skipped = z[(z.pick > 32) & ~(z["rank"] <= 36) & (z.price >= 75)]
            late_on, off_list = z[z["rank"] > START], z[z["rank"].isna()]
            past = z[~(z["rank"] <= START)]
            miss = lambda g: [((g[k] - g.got) ** 2).mean() ** .5 for k in ("price", "new")]
            closer = sum(b < a for a, b in (miss(g) for _, g in past.groupby("cls")))
            three = lambda g: dict(players=len(g), price=round(g.price.mean()), new=round(g.new.mean()), returned=round(g.got.mean()))
            res[era] = dict(rmse=[round(v, 1) for v in miss(past)], classes_closer=int(closer), classes=int(z.cls.nunique()), before=round(old.mean()), after=round(new.mean()), classes_up=int((new - old > 1).sum()), classes_down=int((new - old < -1).sum()),
                            by_round=[[round(picks(z, z[k], lo, lo + 11).groupby("cls").got.mean().mean()) for k in ("price", "new")] for lo in (13, 25, 37)],
                            skipped=dict(three(skipped), beat=int((skipped.got > skipped.price).sum())),
                            lowered=three(late_on[late_on.new < late_on.price]), raised=three(late_on[late_on.new > late_on.price]), off_list=three(off_list))
    (study.HERE / "rank_pull.json").write_text(json.dumps(out) + "\n")
    print(json.dumps(out["test"], indent=1))


if __name__ == "__main__":
    main()
