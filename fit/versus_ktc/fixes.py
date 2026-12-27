"""KTC orders players inside a position at least as well as we do. Can our own price catch up without KTC? Research only.

Two kinds of player stood out: quarterbacks whose job changed and early-round backs coming off a hurt or down year. Both are tested
on every December board 2012-24.

Quarterbacks: once next season's Week 1 starters are known, cut the ones who aren't among them, by one factor for that season and
another for the four after it. Raising the ones who won a job is tried too. The starter is whoever threw the most passes for his
team that week, because the schedule file lists the wrong one in some games. Backs: count the draft pick for more, or lean on a
hurt or down back's past best. Every strength comes from earlier prices and only what they had returned by then, so gains start in
2016, and players are picked by their price at the time. next_starters.py uses the cut fitted on end-of-season prices, because the
list goes in after the season.

Then the size of KTC's edge by late August, once our price has seen the whole season too, and whether it sits with players whose
situation changed. That needs prices.py run for week 17 as well.

usage: RAW=... python3 fixes.py OUT_DIR BOARDS LATEST.json      after prices.py, the same arguments as versus.py
Writes fixes.json.
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import versus as V

HERE = Path(__file__).resolve().parent
FROM, PULL, LEAST = 2016, 20, 20          # First season graded, quarterback seasons that pull a factor toward 1, dollars to count
W, YEARS = 1.08 ** -np.arange(5), [f"y{h}" for h in range(1, 6)]
STRENGTHS = np.array([0, .1, .2, .3, .4, .5, .7, .9])
RAW = Path(V.om.RAW)


def december(lg, saved, latest):
    """Every player's price and what he returned, both on the same total each season. Nobody is left out for how he turned out."""
    d = saved[lg].copy()
    won, ours, theirs = V.returned(lg, d, latest)
    d["Y"] = won + (ours + theirs) / 2
    d["O"] = d.ours * d.groupby("t").Y.transform("sum") / d.groupby("t").ours.transform("sum")
    usd = V.rookies.dollars(lg, d.drop_duplicates("gid").set_index("gid").pos.to_dict(), latest)[0]
    for h in range(1, 6):                   # what he won in each season after the price
        d[f"r{h}"] = [usd.get((g, t + h), 0) for g, t in zip(d.gid, d.t)]
    return d


def known(d, t, first=1, last=5):
    """What earlier prices had returned by the end of season t, counting only the first to the last season after each. Then what our
    price said the same seasons were worth, on the same total, and how many of them each player has."""
    seen = (np.arange(1, 6) <= (t - d.t).to_numpy()[:, None]) & (np.arange(1, 6) >= first) & (np.arange(1, 6) <= last)
    got, said = (pd.Series((d[c].to_numpy() * W * seen).sum(1), d.index) for c in ([f"r{h}" for h in range(1, 6)], YEARS))
    total = lambda x: x.groupby(d.t).transform("sum")
    return got.to_numpy(), (said * total(got) / total(said).replace(0, 1)).to_numpy(), seen.sum(1)


def games():
    d = pd.concat([pd.read_parquet(RAW / f"stats_player_week_{t}.parquet", columns=["player_id", "season", "week", "team", "season_type",
                                                                                 "attempts", "fantasy_points_ppr"]) for t in range(2010, V.om.NOW + 1)])
    return d[d.season_type == "REG"]


def jobs(d, g):
    """kept: started late this season and in Week 1 of the next. back: a starter before he was hurt or benched. won, lost, neither."""
    top = g[g.attempts > 0].sort_values("attempts").groupby(["season", "week", "team"]).player_id.last().reset_index()
    count = lambda x: x.groupby(["season", "player_id"]).size()
    late, early, first = count(top[top.week.between(11, 15)]), count(top[top.week <= 10]), count(top[top.week == 1])
    has = lambda s, t, n: s.reindex(pd.MultiIndex.from_arrays([t, d.gid])).fillna(0).to_numpy() >= n
    now, was, opens = has(late, d.t, 2), has(early, d.t, 5), has(first, d.t + 1, 1)
    return np.select([d.pos != "QB", opens & now, opens & was, opens, now], ["", "kept", "back", "won", "lost"], "neither")


def grade(d, price, who):
    """Dollars gained a close trade among these players, by season, then without the two who helped most, and the typical miss.

    A player counts from $20, at the old price or the new one."""
    held = np.maximum(d.O, price) >= LEAST
    d, price, who = d[held].reset_index(drop=True), np.asarray(price)[held], np.asarray(who)[held]
    def gain(d, price, who):
        e = pd.Series(V.flips(d, price))[who]
        return e, e.groupby(d.t[who]).mean()
    e, by = gain(d, price, who)
    keep = ~d.gid.isin(e.groupby(d.gid[who]).sum().nlargest(2).index).to_numpy()
    _, rest = gain(d[keep].reset_index(drop=True), price[keep], who[keep])
    miss = lambda p: round(float(np.sqrt(np.mean((p[who] - d.Y.to_numpy()[who]) ** 2))))
    return dict(gain=round(float(by.mean()), 1), years=[round(float(x), 1) for x in by], ahead=int((by > 0).sum()),
                without_best2=round(float(rest.mean()), 1), miss=[miss(d.O.to_numpy()), miss(price)])


def factor(d, job, group, t):
    """What a group had returned per $1 of our price by the end of season t, pulled toward 1: next season, then the four after it.

    Only quarterbacks we had at $20 or more at the time."""
    out, k = [], np.isin(job, group) & (d.ours >= LEAST).to_numpy()
    for first, last in ((1, 1), (2, 5)):
        got, said, n = known(d, t, first, last)
        out.append((n[k].sum() * got[k].sum() / max(said[k].sum(), 1e-9) + PULL) / (n[k].sum() + PULL))
    return out


def move(d, job, moved):
    """Each group moves by its factors. Returns the prices and the factors after the last season."""
    p, path = d.O.to_numpy(float).copy(), d[YEARS].to_numpy() * W
    soon = path[:, 0] / path.sum(1).clip(1e-9)
    for t in range(FROM, d.t.max() + 1):
        for g in moved:
            k, (one, later) = np.isin(job, g) & (d.t == t).to_numpy(), factor(d, job, g, t)
            p[k] *= (one * soon + later * (1 - soon))[k]
    return p, {g[0]: [round(float(x), 2) for x in factor(d, job, g, V.om.NOW - 1)] for g in moved}


def tilt(d, price, pos, x, c):
    """exp(c x) for one position, its total held."""
    k = (d.pos == pos).to_numpy()
    p, total = pd.Series(np.where(k, price * np.exp(c * x), 0)), lambda v: v.groupby(d.t).transform("sum")
    return np.where(k, p * total(pd.Series(np.where(k, price, 0))) / total(p).replace(0, 1), price)


def learned(d, pos, x):
    """The strength that missed least on what earlier prices had returned by then."""
    who, p = ((d.pos == pos) & (d.ours >= LEAST)).to_numpy(), d.O.to_numpy(float).copy()
    for t in range(FROM, d.t.max() + 1):
        got, said, _ = known(d, t)
        before, k = who & (d.t < t).to_numpy(), (d.t == t).to_numpy()
        best = min(STRENGTHS, key=lambda c: ((tilt(d, said, pos, x, c) - got)[before] ** 2).sum())
        p[k] = tilt(d, d.O.to_numpy(float), pos, x, best)[k]
    return grade(d, p, ((d.pos == pos) & (d.t >= FROM)).to_numpy())


def signs(d, g):
    """How far a season sits below his best of the two before it, and the share of games he missed after a full season."""
    s = g.groupby(["player_id", "season"]).fantasy_points_ppr.agg(["mean", "size"])
    cut = g[g.week <= 15].groupby(["player_id", "season"]).fantasy_points_ppr.agg(["mean", "size"])
    at = lambda s, t: s.reindex(pd.MultiIndex.from_arrays([d.gid, t]))
    ppg = lambda x, n: x["mean"].where(x["size"] >= n).to_numpy()
    now, one, two = at(cut, d.t), at(s, d.t - 1), at(s, d.t - 2)
    down = np.nan_to_num(np.clip(np.log(np.maximum(np.fmax(ppg(one, 6), ppg(two, 6)), 1) / np.maximum(ppg(now, 4), 1)), 0, .7))
    full = np.fmax(one["size"].fillna(0).to_numpy(), two["size"].fillna(0).to_numpy()) >= 8
    return down, np.where(full, np.clip(1 - now["size"].fillna(0).to_numpy() / 13, 0, 1), 0)


def changed(d, job):
    """New team, off every roster, on reserve in Week 1, a quarterback's job, or a top-100 pick at his position on his team."""
    seen = {t: pd.read_parquet(RAW / f"roster_weekly_{t}.parquet", columns=["gsis_id", "team", "status", "week", "game_type"]).query("game_type == 'REG'")
            .dropna(subset=["gsis_id"]).sort_values("week").groupby("gsis_id") for t in range(d.t.min(), d.t.max() + 2)}
    short = {"OAK": "LV", "SD": "LAC", "STL": "LA", "LAR": "LA", "JAC": "JAX", "WSH": "WAS", "ARZ": "ARI", "BLT": "BAL", "CLV": "CLE", "HST": "HOU"}
    rookies = pd.read_parquet(RAW / "players.parquet").query("draft_pick <= 100")
    drafted = set(zip(rookies.draft_year, rookies.draft_team.replace(short), rookies.position.replace("FB", "RB")))
    out = pd.Series(False, d.index)
    for t, k in d.groupby("t"):
        was, now = seen[t].last(), seen[t + 1].first()
        a, b = (k.gid.map(x.team).replace(short) for x in (was, now))
        rival = np.array([(t + 1, team, pos) in drafted for team, pos in zip(b, k.pos)])
        out[k.index] = (a != b) | k.gid.map(now.status).isin(["RES", "PUP", "NON", "SUS"]) | rival
    return out.to_numpy() | np.isin(job, ("back", "won", "lost"))


def august(lg, saved, boards, latest, g):
    """What half of KTC's order would have added in late August, with our price through Week 15 and through Week 17."""
    out = {}
    for week, prices in saved.items():
        d = pd.concat([boards.add(prices[lg].query("t == @t").reset_index(drop=True), lg, f"{t + 1}-08-28") for t in V.SEASONS], ignore_index=True)
        d["won"], d["left_ours"], d["left_theirs"] = V.returned(lg, d, latest)
        d = V.pool(V.level(d))
        e = pd.Series(V.flips(d, ((d.O + d.E) / 2).to_numpy()))
        mean = lambda k: round(float(e[k].groupby(d.t[k]).mean().mean()))
        new = changed(d, jobs(d, g))
        out[f"week {week}"] = dict(all=mean(d.O > -1), **{p: mean(d.pos == p) for p in V.POS}, changed=mean(new), unchanged=mean(~new))
    return out


def main():
    saved = {w: pickle.loads((Path(sys.argv[1]) / f"prices-w{w}.pkl").read_bytes()) for w in (15, 17)}
    latest, g, out, boards = json.loads(Path(sys.argv[3]).read_text()), games(), {}, V.Boards(sys.argv[2], V.om.RAW)
    names = pd.read_parquet(RAW / "players.parquet").dropna(subset=["gsis_id"]).drop_duplicates("gsis_id").set_index("gsis_id").display_name
    for lg in V.LEAGUES:
        d = december(lg, saved[15], latest)
        job = jobs(d, g)
        per = lambda k: round(float(d.Y[k].sum() / d.O[k].sum()), 2)
        graded = (d.t >= FROM).to_numpy()
        some = (d.O >= LEAST).to_numpy()
        res = out[lg] = dict(quarterbacks=dict(groups={k: dict(n=int((some & (job == k)).sum()), returned=per(some & (job == k)))
                                                       for k in ("kept", "back", "won", "lost", "neither")}))
        off, young = some & np.isin(job, ("lost", "neither")), (d.exp <= 2).to_numpy()
        res["quarterbacks"]["off_the_list"] = dict(n=int(off.sum()), beat_our_price=round(float((d.Y > d.O)[off].mean()), 2), veteran=per(off & ~young),
                                                   young=per(off & young), young_first_round=per(off & young & (d.pick <= 32).to_numpy()))
        end = december(lg, saved[17], latest)
        role = jobs(end, g)
        p, used = move(end, role, [("lost", "neither")])
        res["quarterbacks"]["end_of_season"] = dict(grade(end, p, (end.pos == "QB").to_numpy() & (end.t >= FROM).to_numpy()), factors=used)
        for name, moved in (("cut_the_rest", [("lost", "neither")]), ("move_the_changed", [("lost",), ("won", "back")]),
                            ("move_everyone", [("kept",), ("back",), ("won",), ("lost",), ("neither",)])):
            p, used = move(d, job, moved)
            res["quarterbacks"][name] = dict(grade(d, p, (d.pos == "QB").to_numpy() & graded), factors=used)
        down, missed = signs(d, g)
        pick = np.log(301 / d.pick.clip(1, 300)).to_numpy() / 4
        res["tilts"] = {k: {p: learned(d, p, x) for p in V.POS} for k, x in (("draft_pick", pick), ("down_year", down), ("missed_games", missed))}
        hurt = ((d.pos == "RB") & (d.O >= LEAST) & (d.pick <= V.EARLY)).to_numpy() & (np.maximum(down / .7, missed) > .5)
        recent = hurt & (d.t >= 2020).to_numpy()
        best = (d.Y - d.O)[recent].groupby(d.gid[recent]).sum().nlargest(3).index
        res["hurt_or_down_early_backs"] = dict(n=int(hurt.sum()), beat_our_price=round(float((d.Y > d.O)[hurt].mean()), 2), before_2020=per(hurt & ~recent),
                                               since_2020=per(recent), without_best3=per(recent & ~d.gid.isin(best).to_numpy()), best3=[names[g] for g in best])
        res["august"] = august(lg, saved, boards, latest, g)
        print(lg, json.dumps(res["quarterbacks"]), "\n  ", json.dumps(res["hurt_or_down_early_backs"]), "\n  ", json.dumps(res["august"]))
        for k, v in res["tilts"].items():
            print("  ", k, {p: (x["gain"], x["ahead"], x["without_best2"]) for p, x in v.items()})
    (HERE / "fixes.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
