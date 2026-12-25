"""Are late tight ends priced too low, and late first-round backs too high? Research only, no price changes.

Compares the prospect model's price for each past pick, fitted without his draft class, with what he returned (study.py's
dollars). Then asks whether a different price would have led to better picks: at each spot take the best price among the next
few players in the rookie-draft order. A class counts once. "On the list" means he went in the first three rounds of rookie
drafts that year.

usage: python3 late.py INPUTS LATEST.json PROSPECTS     (PROSPECTS is a checkout of the private prospect model)
Writes late.json, totals only.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import study

K = study.K
ERAS = {"2010-21": (2010, 2021), "2022-25": (2022, 2025)}      # the newer classes still lean on our estimate of what's left


def panel(lg, inputs, latest, prospects):
    nfl = pd.read_parquet(study.RAW / "players.parquet").dropna(subset=["gsis_id", "draft_year", "draft_pick"]).drop_duplicates("gsis_id")
    ids = {(int(r.draft_year), int(r.draft_pick)): r.gsis_id for r in nfl.itertuples()}
    rows = []
    for pos in study.one_method.POS:
        for r in json.loads((prospects / f"outputs/{pos.lower()}_players.json").read_text())["rows"]:
            if r.get("pick") and r.get("title_1qb") is not None:
                rows.append(dict(cls=int(r["draft_class"]), pick=int(r["pick"]), pos=pos, name=r["player"], gsis_id=ids.get((int(r["draft_class"]), int(r["pick"]))),
                                 price=37 * sum(r[f"title_points_{lg}_{y}"] / 1.08 ** (y - 1) for y in range(1, 6))))
    d = pd.DataFrame(rows)
    usd, priced, book = study.dollars(lg, dict(zip(d.gsis_id, d.pos)), latest)
    career = 1 + json.loads((K / "adjacent.json").read_text())[lg]["excess"]
    quoted = [p for p in book["players"] if p.get("t") and (p.get("k") or 0) > 0]
    rate = sum(map(study.lifetime, quoted)) / sum(p["k"] ** 1.9 for p in quoted)
    left = {g: (study.lifetime(p) + rate * (p.get("k") or 0) ** 1.9) / 2 for g, p in priced.items()}
    now = study.one_method.NOW
    d["got"] = [sum(usd.get((g, y), 0) / 1.08 ** (y - c) for y in range(c, now + 1)) / career + left.get(g, 0) / 1.08 ** (now + 1 - c)
                for g, c in zip(d.gsis_id, d.cls)]
    order = pd.concat([pd.read_csv(study.HERE / "mfl_orders.csv"), pd.read_csv(inputs / "orders.csv")])
    slot = order[(order.league == lg) & (order.slot <= 36)].drop_duplicates(["cls", "gsis_id"]).set_index(["cls", "gsis_id"]).slot
    d["slot"] = [slot.get((c, g), np.nan) for c, g in zip(d.cls, d.gsis_id)]
    return d


def pair(z):
    return dict(picks=len(z), price=round(z.price.mean()), returned=round(z.got.mean())) if len(z) else None


def choose(d, price, lo, hi, among):
    """Best price among the next few in the rookie-draft order, or among everyone left when among is None."""
    out = []
    for c, g in d.groupby("cls"):
        for s in range(lo, hi + 1):
            left = g[(g.slot >= s) | g.slot.isna()] if among is None else g[g.slot >= s].nsmallest(among, "slot")
            if left.empty:          # the last players taken went undrafted by the NFL and have no price
                continue
            i = price[left.index].idxmax()
            out.append(dict(cls=c, spot=s, pos=g.pos[i], got=g.got[i], name=g["name"][i], on=g.slot[i] <= 36))
    return pd.DataFrame(out)


def main():
    inputs, latest, prospects = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
    out = {}
    for lg in ("sf", "1qb"):
        d = panel(lg, inputs, latest, prospects)
        res = out[lg] = dict(rounds={}, tight_ends={}, day_two={}, change={}, off_list={})
        for era, (a, b) in ERAS.items():
            z = d[d.cls.between(a, b)]
            res["rounds"][era] = {f"{n} {p}": pair(z[z.slot.between(lo, hi) & (z.pos == p)]) for n, lo, hi in
                                  (("1.01-1.04", 1, 4), ("1.05-1.12", 5, 12), ("2nd-3rd", 13, 36)) for p in study.one_method.POS}
            late = z[(z.pos == "TE") & z.slot.between(13, 36)].sort_values("got", ascending=False)
            best = 3 if a == 2010 else 1
            res["tight_ends"][era] = dict(all=pair(late), best=list(late["name"].head(best)), rest=pair(late.iloc[best:]))
            res["day_two"][era] = {p: dict(on=pair(q[q.slot.notna()]), off=pair(q[q.slot.isna()])) for p in study.one_method.POS
                                   for q in [z[(z.pos == p) & z.pick.between(33, 140)]]}
            third = choose(z, z.price, 25, 36, None)
            off = third[~third.on].drop_duplicates(["cls", "name"])
            res["off_list"][era] = dict(share=round(float((~third.on).mean()), 2), players=len(off), hits=int((off.got >= study.FLOOR).sum()), returned=round(off.got.mean()))
        z = d[d.cls.between(*ERAS["2010-21"])]
        for label, who, lo, hi, scales in (("late tight ends", (z.pos == "TE") & z.slot.between(13, 36), 13, 36, (1.25, 1.5, 2)),
                                           ("backs at 1.05-1.12", (z.pos == "RB") & z.slot.between(5, 12), 5, 12, (.9, .8, .7))):
            for among in (4, 6, 10):
                live = choose(z, z.price, lo, hi, among)
                res["change"][f"{label}, next {among}"] = dict(ours=round(live.got.mean()), crowd=round(z[z.slot.between(lo, hi)].got.mean()), share=round(float((live.pos == z.pos[who].iloc[0]).mean()), 2),
                                                               **{f"x{k}": round(choose(z, z.price.where(~who, z.price * k), lo, hi, among).got.mean() - live.got.mean()) for k in scales})
    (study.HERE / "late.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
