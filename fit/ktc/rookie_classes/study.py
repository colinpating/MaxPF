"""What rookie picks returned, 2010-2025: how often they hit, what a hit was worth, and how they did against players at the
same KTC price. Research only, no price changes.

Every rookie goes at his place in a consensus taken after the NFL draft. His value is replayed prize dollars for 2015-25
(points above replacement converted by position for other seasons) plus what is left, discounted 8% a year to his rookie
season. What is left is half our price and half KTC $, so neither side grades itself (fit/SCORING.md). Dollars use the
site's five-season scale: full careers divided by 1 + excess (adjacent.json).
A hit returned at least FLOOR, the "anything at all" line. A pick paid off when it returned more than KTC charges now for a
2027 pick at that spot. Only classes through SETTLED count, because an estimate of what is left passes for a hit before a
young player has had time to miss.

Picks against players: rank each summer's dynasty start-ups without that summer's rookies, as our December list has none.
Take the players within WIDE places of the rank whose KTC $ matches a first's (KTC's tight end setting in Super Dynasty, like
the site) and follow both, each held to the first's KTC price. That wide a window keeps its average price within 5% of a first's, and moving the rank a place or
two doesn't change the answer. The KTC archive can't supply the boards because it only keeps names KTC still lists.

usage: python3 study.py INPUTS LATEST.json      (needs fit/ktc/current and the nflverse weekly files in RAW)
INPUTS holds orders.pkl ({league: {class: [(name, gsis_id, pos, nfl_pick)]}}, FantasyPros from 2021 and KTC for 2026) and
summer.csv (one-quarterback start-ups: year, rank, gsis_id, pos), kept outside Git. mfl_orders.py supplies every order through
2020 and the superflex start-ups. Writes summary.json, classes.csv and the two files behind Dynasty Desk's Draft / Pick values.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
K = HERE.parent
RAW = Path(os.environ.get("RAW", "/tmp/nfl/raw"))
sys.path.insert(0, str(K))
import one_method  # noqa: E402

RULE = {"sf": "100", "1qb": "50"}
TIERS = [f"{t} {r}" for r in ("1st", "2nd", "3rd") for t in ("Early", "Mid", "Late")]
SPOTS = {"1.01-1.04": (1, 4), "1.05-1.12": (5, 12), "2nd round": (13, 24), "3rd round": (25, 36)}
FLOOR = 50
SETTLED = 2021                  # classes with six seasons or more: 94% of their value is already won
LAST = 2025                     # the newest class shown
WIDE = 15
OFFENSE = ("QB", "RB", "WR", "TE", "FB")


def lifetime(p):
    return 37 * (sum(p["t"]) + (p.get("extra") or 0))


def dollars(lg, pos, latest):
    """Prize dollars by player and season, and each rostered player's row in the price book."""
    weeks = []
    for y in range(2010, one_method.NOW + 1):
        d = pd.read_parquet(RAW / f"stats_player_week_{y}.parquet", columns=[
            "player_id", "week", "season_type", "fantasy_points", "fantasy_points_ppr", "receptions"])
        weeks.append(d[(d.season_type == "REG") & (d.week <= (16 if y <= 2020 else 17)) & d.player_id.isin(pos)].assign(season=y))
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
    priced = {ids.get((p["n"], p["p"])): p for p in book["players"] if p["p"] != "PICK" and p.get("t")}
    return s.set_index(["player_id", "season"]).usd.to_dict(), priced, book


def split(v, cost):
    """Hit rate times value when hit, plus the little the misses returned, makes the average. Paid off means it beat its cost."""
    v = np.asarray(v, float)
    hit = v >= FLOOR
    return dict(count=len(v), hit=round(float(hit.mean()), 4), paid=round(float((v > cost).mean()), 4), worth=round(float(v[hit].mean())),
                average=round(float(v.mean())), median=round(float(np.median(v))))


def steady(v):
    """The average without the three best picks."""
    return round(float(np.sort(v)[:-3].mean()))


def main():
    inputs, latest = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    orders = pd.read_pickle(inputs / "orders.pkl")
    summer = {"1qb": pd.read_csv(inputs / "summer.csv"), "sf": pd.read_csv(HERE / "superflex_boards.csv")}
    real = pd.read_csv(HERE / "mfl_orders.csv")
    for (lg, c), z in real.groupby(["league", "cls"]):
        orders[lg][c] = list(z[["player", "gsis_id", "pos", "slot"]].itertuples(index=False, name=None))
    ktc = pd.read_csv(K / "current/ktc.csv")
    nfl = pd.read_parquet(RAW / "players.parquet", columns=["gsis_id", "position"]).drop_duplicates("gsis_id").set_index("gsis_id").position
    prices = json.loads((K / "current/pick_values.json").read_text())
    out, summary = [], {}
    for lg in ("sf", "1qb"):
        board = summer[lg]
        pos = dict(zip(board.gsis_id, board.pos)) | {g: p for o in orders[lg].values() for _, g, p, _ in o}
        usd, priced, book = dollars(lg, pos, latest)
        career = 1 + json.loads((K / "adjacent.json").read_text())[lg]["excess"]
        score = "sf" if lg == "sf" else "oneqb"
        quoted = [p for p in book["players"] if p.get("t") and (p.get("k") or 0) > 0]
        rate = sum(map(lifetime, quoted)) / sum(p["k"] ** 1.9 for p in quoted)
        market = sorted((p for p in quoted if p["p"] != "PICK"), key=lambda p: -p["k"])
        left = {g: (lifetime(p) + rate * (p.get("k") or 0) ** 1.9) / 2 for g, p in priced.items()}

        def earned(g, start, end=one_method.NOW):
            return sum(usd.get((g, y), 0) / 1.08 ** (y - start) for y in range(start, end + 1)) / career

        def worth(g, start):
            return earned(g, start), left.get(g, 0) / 1.08 ** (one_method.NOW + 1 - start)

        rows = [(c, i, n, g, p, *worth(g, c)) for c, o in orders[lg].items() for i, (n, g, p, _) in enumerate(o[:36], 1)]
        d = pd.DataFrame(rows, columns=["cls", "slot", "name", "gsis_id", "pos", "won", "left"]).assign(value=lambda x: x.won + x.left)
        d["round"], d["tier"] = (d.slot + 11) // 12, (d.slot - 1) // 4
        tags = ktc[(ktc.pos == "PICK") & (ktc.season == 2027)].set_index("name")[score]
        costs = [round(float(rate * tags[f"2027 {t}"] ** 1.9), 2) for t in TIERS]
        d["cost"] = np.take(costs, d.tier)
        d["early"] = [earned(g, c, c + 1) for g, c in zip(d.gsis_id, d.cls)]
        past = d[d.cls <= SETTLED]
        for (c, r), z in d[d.cls <= LAST].groupby(["cls", "round"]):
            out.append(dict(league=lg, cls=c, round=r, **split(z.value, z.cost), won_share=round(z.won.sum() / z.value.sum(), 2)))
        new = {(y, x[1]) for l in orders for y, o in orders[l].items() for x in o}
        board = board[[k not in new for k in zip(board.year, board.gsis_id)]].copy()
        board["rank"] = board.groupby("year").cumcount() + 1
        board["won"], board["left"] = zip(*(worth(g, y) for g, y in zip(board.gsis_id, board.year)))
        board["value"] = board.won + board.left
        slots = {s: np.array([37 * sum(v / 1.08 ** i for i, v in enumerate(x[:5])) for x in prices[lg][f"spots_{s}"]])
                 for s in (2027, 2028)}
        res = dict(rounds={r: split(z.value, z.cost) | dict(cost=round(np.mean(costs[3 * r - 3:3 * r])), ours=round(slots[2028][12 * r - 12:12 * r].mean()),
                                                            without_best3=steady(z.value), first_two_seasons=round(float(z.early.sum() / z.value.sum()), 3))
                           for r, z in past.groupby("round")},
                   tiers={TIERS[i]: split(z.value, z.cost) | dict(cost=costs[i], ours=round(slots[2028][4 * i:4 * i + 4].mean()), without_best3=steady(z.value))
                          for i, z in past[past.slot <= 24].groupby("tier")},      # third-round order is too loose to split
                   positions={f"{a} {p}": split(z.value, z.cost) for a, spots in SPOTS.items() for p in one_method.POS
                              if len(z := past[past.slot.between(*spots) & (past.pos == p)])}, versus=[])
        # The next draft's first starts winning when the players do. A first two drafts away gives up a season.
        for wait in (0, 1):
            q = ktc[(ktc.pos == "PICK") & (ktc.season == 2027 + wait) & (ktc["round"] == 1)]
            cost = (q[score] ** 1.9).mean()
            rank, years = sum(bool(p["k"] ** 1.9 > cost) for p in market) + 1, [y for y in sorted(board.year.unique()) if y + wait <= SETTLED]
            near = board[board["rank"].between(rank - WIDE, rank + WIDE) & board.year.isin(years)]
            firsts = d[(d["round"] == 1) & d.cls.isin([y + wait for y in years])].assign(
                value=lambda x: x.value / 1.08 ** wait, won=lambda x: x.won / 1.08 ** wait)
            by = {int(y): round(firsts[firsts.cls == y + wait].value.mean() - near[near.year == y].value.mean()) for y in years}
            ours = [lifetime(p) for p in market[rank - WIDE - 1:rank + WIDE]]
            paid = np.mean([p["k"] ** 1.9 for p in market[rank - WIDE - 1:rank + WIDE]])
            best = firsts.value.nlargest(3).index
            price = round(float(rate * cost), 2)
            res["versus"].append(dict(wait=wait, rank=rank, ktc=price, players_ktc=round(rate * paid), picks=split(firsts.value, price), players=split(near.value, price),
                                      edge=round(firsts.value.mean() / near.value.mean() - 1, 4), edge_won_only=round(firsts.won.mean() / near.won.mean() - 1, 4),
                                      edge_without_best3=round(firsts.value.drop(best).mean() / near.value.mean() - 1, 4),
                                      by_summer=by, ours=dict(picks=round(slots[2027 + wait][:12].mean() / 1.08 ** wait), players=round(np.mean(ours)))))
        res["two rounds against the best 100 players"] = {}
        for wait in (0, 1):
            actual = [d[(d["round"] <= 2) & (d.cls == y + wait)].value.sum() / 1.08 ** wait / board[(board.year == y) & (board["rank"] <= 100)].value.sum()
                      for y in sorted(board.year.unique()) if y + wait <= SETTLED]
            res["two rounds against the best 100 players"][2027 + wait] = dict(
                actual=round(float(np.mean(actual)), 3), median=round(float(np.median(actual)), 3),
                ours=round(slots[2027 + wait][:24].sum() / 1.08 ** wait / sum(map(lifetime, market[:100])), 3))
        firsts = [(ktc[(ktc.pos == "PICK") & (ktc.season == y) & (ktc["round"] == 1)][score] ** 1.9).mean() for y in (2027, 2028, 2029)]
        res["KTC marks a first down each year"] = [round(1 - b / a, 4) for a, b in zip(firsts, firsts[1:])]
        summary[lg] = res
        # No price means no estimate. nflverse lists Travis Hunter at cornerback, so the book skips him.
        show = {int(c): [[n, p, round(w, 1), None if c > SETTLED and nfl.get(g) not in OFFENSE else round(x, 1)]
                         for n, g, p, w, x in zip(z["name"], z.gsis_id, z.pos, z.won, z.left)]
                for c, z in d[d.cls <= LAST].groupby("cls")}
        built = json.loads((K / "current/roster_titles.json").read_text())["built"]
        site = dict(schema=1, league=lg, prices=built, floor=FLOOR, costs=costs, settled=SETTLED, classes=show,
                    boards=[int(board.year.min()), int(board.year.max())],
                    generic=[round(slots[2028][4 * i:4 * i + 4].mean()) for i in range(len(TIERS))],
                    early=[res["rounds"][r]["first_two_seasons"] for r in (1, 2, 3)], markdown=res["KTC marks a first down each year"][0],
                    versus=[{k: v[k] for k in ("wait", "rank", "ktc", "edge", "edge_without_best3")} | dict(ahead=sum(x > 0 for x in v["by_summer"].values()), summers=len(v["by_summer"])) | {k: {a: v[k][a] for a in ("count", "hit", "paid", "worth", "average")}
                                                                  for k in ("picks", "players")} for v in res["versus"]])
        (HERE / f"returns-{lg}.json").write_text(json.dumps(site, ensure_ascii=False, separators=(",", ":")) + "\n")
    pd.DataFrame(out).to_csv(HERE / "classes.csv", index=False)
    (HERE / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
