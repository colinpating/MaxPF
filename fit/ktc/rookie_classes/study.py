"""What rookie picks returned, 2010-2025, against players at the same KTC price. Research only, no price changes.

Every rookie goes at his place in a consensus taken after the NFL draft. His value is replayed prize dollars for 2015-25
(points above replacement converted by position for other seasons) plus today's price for what is left, discounted 8% a
year to his draft. Prices keep a five-season scale, so they are multiplied by 1 + excess (adjacent.json) to compare with
full careers. The player side uses expert dynasty rankings each December, because the KTC archive only keeps names KTC
still lists. The rank that costs as much as a first comes from today's KTC scores.

usage: python3 study.py INPUTS LATEST.json      (needs fit/ktc/current and the nflverse weekly files in RAW)
INPUTS holds orders.pkl ({league: {class: [(name, gsis_id, pos, nfl_pick)]}}) and december.csv (league, year, rank,
gsis_id, pos). They are compiled from the sources in README.md and stay outside Git.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

K = Path(__file__).resolve().parents[1]
RAW = Path(os.environ.get("RAW", "/tmp/nfl/raw"))
sys.path.insert(0, str(K))
import one_method  # noqa: E402

RULE = {"sf": "100", "1qb": "50"}
TIERS = ("Early", "Mid", "Late")


def lifetime(p):
    return 37 * (sum(p["t"]) + (p.get("extra") or 0))


def dollars(lg, pos, latest):
    """Prize dollars by player and season, and each rostered player's price for what is left."""
    weeks = []
    for y in range(2010, one_method.NOW + 1):
        d = pd.read_parquet(RAW / f"stats_player_week_{y}.parquet", columns=[
            "player_id", "week", "season_type", "fantasy_points", "fantasy_points_ppr", "receptions"])
        weeks.append(d[(d.season_type == "REG") & (d.week <= 17) & d.player_id.isin(pos)].assign(season=y))
    d = pd.concat(weeks).fillna(0)
    last = int(d[d.season == one_method.NOW].week.max())
    d["pos"] = d.player_id.map(pos)
    d["pts"] = (d.fantasy_points + d.fantasy_points_ppr) / 2 + (lg == "sf") * .5 * d.receptions * (d.pos == "TE")
    s = d.groupby(["player_id", "season"]).agg(pts=("pts", "sum"), g=("week", "nunique"), end=("week", "max")).reset_index()
    s["pos"] = s.player_id.map(pos)
    par = (s.pts - s.g * s.pos.map(one_method.LV[RULE[lg]])).clip(lower=0)
    cash = pd.read_csv(K / f"replay_payout_{lg}.csv").set_index(["pid", "season"]).cash
    s["usd"] = cash.reindex(pd.MultiIndex.from_arrays([s.player_id, s.season])).fillna(0).values
    replayed = s.season.between(2015, 2025)
    for p in one_method.POS:
        k = s.pos == p
        X = np.c_[par, par ** 2]
        b = np.linalg.lstsq(X[k & replayed], s.usd[k & replayed], rcond=None)[0]
        s.loc[k & ~replayed, "usd"] = X[k & ~replayed] @ b
    s.loc[(s.season == one_method.NOW) & (s.end >= last - 2), "usd"] *= 17 / last
    book = next(x for x in json.loads((K / "current/roster_titles.json").read_text())["leagues"] if x["key"] == lg)
    ids = {(r["name"], r["pos"]): r.get("gsis") for x in latest["leagues"] for r in x["rosters"]}
    left = {ids.get((p["n"], p["p"])): lifetime(p) for p in book["players"] if p["p"] != "PICK" and p.get("t")}
    return s.set_index(["player_id", "season"]).usd.to_dict(), left, book


def main():
    inputs, latest = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    orders, dec = pd.read_pickle(inputs / "orders.pkl"), pd.read_csv(inputs / "december.csv")
    ktc = pd.read_csv(K / "current/ktc.csv")
    picks = json.loads((K / "current/pick_values.json").read_text())
    out, summary = [], {}
    for lg in ("sf", "1qb"):
        pos = dict(zip(dec.gsis_id, dec.pos)) | {g: p for o in orders[lg].values() for _, g, p, _ in o}
        usd, left, book = dollars(lg, pos, latest)
        full = 1 + json.loads((K / "adjacent.json").read_text())[lg]["excess"]
        score = "sf" if lg == "sf" else "oneqb"
        quoted = [p for p in book["players"] if p.get("t") and (p.get("k") or 0) > 0]
        rate = sum(map(lifetime, quoted)) / sum(p["k"] ** 1.9 for p in quoted)

        def worth(g, start):
            earned = sum(usd.get((g, y), 0) / 1.08 ** (y - start) for y in range(start, one_method.NOW + 1))
            return earned, full * left.get(g, 0) / 1.08 ** (one_method.NOW + 1 - start)

        rows = [(c, i, *worth(g, c)) for c, o in orders[lg].items() for i, (_, g, _, _) in enumerate(o[:36], 1)]
        d = pd.DataFrame(rows, columns=["cls", "slot", "earned", "left"]).assign(value=lambda x: x.earned + x.left)
        d["round"] = (d.slot + 11) // 12
        for (c, r), z in d[d["round"] <= 2].groupby(["cls", "round"]):
            out.append(dict(league=lg, cls=c, round=r, mean=round(z.value.mean()), median=round(z.value.median()),
                            under50=int((z.value < 50).sum()), earned_share=round(z.earned.sum() / z.value.sum(), 2)))
        board = dec[dec.league == lg]
        board = board.assign(value=[sum(worth(g, y + 1)) for g, y in zip(board.gsis_id, board.year)])
        price = np.sort(ktc[ktc.pos != "PICK"][score].to_numpy(float))[::-1] ** 1.9
        slots = {s: full * np.array([37 * sum(v / 1.08 ** i for i, v in enumerate(x[:5])) for x in picks[lg][f"spots_{s}"]])
                 for s in (2027, 2028)}
        res = {}
        for r in (1, 2):
            z = d[(d["round"] == r) & (d.cls <= 2025)].value
            res[f"round {r}, 2010-25"] = dict(mean=round(z.mean()), median=round(z.median()), under50=round((z < 50).mean(), 2),
                                              ours=round(slots[2028][12 * r - 12:12 * r].mean()))
            for s in (2027, 2028):
                q = ktc[(ktc.pos == "PICK") & (ktc.season == s) & (ktc["round"] == r)]
                cost = (q[score] ** 1.9).mean()
                rank, wide, lag = int((price > cost).sum() + 1), 10 if r == 1 else 20, s - 2027
                years = [y for y in sorted(board.year.unique()) if y + 1 + lag <= one_method.NOW]
                a = board[board["rank"].between(rank - wide, rank + wide) & board.year.isin(years)].value
                b = d[(d["round"] == r) & d.cls.isin([y + 1 + lag for y in years])].value / 1.08 ** lag
                res[f"{s} round {r}"] = dict(ktc=round(rate * cost), same_price_as_player=rank,
                                            players=dict(mean=round(a.mean()), median=round(a.median()), under50=round((a < 50).mean(), 2)),
                                            picks=dict(mean=round(b.mean()), median=round(b.median()), under50=round((b < 50).mean(), 2)))
        pool = board[board["rank"] <= 300].groupby("year").value.sum()
        now = full * sum(sorted(left.values(), reverse=True)[:300])
        three = d[d.slot <= 36].groupby("cls").value.sum()
        for lag, s in ((1, 2027), (2, 2028)):
            act = [three[y + lag] / 1.08 ** (lag - 1) / pool[y] for y in pool.index if y + lag <= 2025]
            res[f"three rounds of {s} against the top 300 players"] = dict(
                actual=round(float(np.mean(act)), 3), ours=round(slots[s][:36].sum() / 1.08 ** (lag - 1) / now, 3))
        res["top 300 players, full careers"] = dict(actual=round(pool.mean()), ours=round(now))
        summary[lg] = res
    here = Path(__file__).parent
    pd.DataFrame(out).to_csv(here / "classes.csv", index=False)
    (here / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
