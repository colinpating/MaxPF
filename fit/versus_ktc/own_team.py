"""Has his own team moved on from him? Two signs our price can't see, tested on every end-of-season board 2012-24. Research only.

Players no longer with the team they started with have returned less than our price at every position. So have players whose team
then drafted another one at their position early and hasn't extended them since, except at receiver. fit/ktc/team_signs.py defines both signs and holds
the cut each one gets.

Each sign has one cut for every position: one factor for next season and one for the four after it. They're fitted on two copies of
each board, one with the teams at the end of the season and one with the teams in the next Week 1, so one set of factors serves all
year. A season is graded with factors from earlier prices only and what those had returned by then, so grades start in 2016. Weeks 2
to 12 of 2020-24 then check the same factors inside a season. The last part asks whether KTC's price saw the first sign.

usage: RAW=... python3 own_team.py OUT_DIR BOARDS LATEST.json      after prices.py for weeks 2 4 6 8 10 12 15 17
Writes own_team.json, and OUT_DIR/signed, the same prices with the signs in, for versus.py and fixes.py.
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import fixes as F
import versus as V

import team_signs as S          # versus.py puts fit/ktc on the path

HERE, SIGNS = Path(__file__).resolve().parent, ("moved", "rival")
PEOPLE, ROSTERS, DEALS = S.people(F.RAW), S.rosters(F.RAW, V.om.NOW), S.extensions(F.RAW)
FIRST = ROSTERS.groupby("gsis_id").team.first().to_dict()
NAME = PEOPLE.display_name
# The contracts file gives an extension's year, not its date. These came after Week 1, with the last week played by then, from the news.
# They're everyone at $20 or more whose mark a same-season extension would cancel. The others had signed by Week 1.
DURING = {("Michael Crabtree", 2015): 13, ("Alshon Jeffery", 2017): 12, ("Willie Snead", 2019): 8, ("Robert Woods", 2020): 1, ("Adam Shaheen", 2020): 7,
          ("Tim Patrick", 2021): 10, ("Courtland Sutton", 2021): 11, ("David Montgomery", 2024): 7, ("Chuba Hubbard", 2024): 9,
          ("Christian Watson", 2025): 1, ("Jeremy Ruckert", 2025): 15}
LATE = {(i, year): week for (name, year), week in DURING.items() for i in PEOPLE.index[NAME == name] if any(y == year for _, y in DEALS.get(i, []))}
if len(LATE) != len(DURING):
    raise ValueError("DURING needs one extension for each name")


def teams(season, week, ahead=False):
    """Who everyone played for after a week, or in the next Week 1, and who was still on a roster then."""
    r = ROSTERS[ROSTERS.season == season + ahead]
    r = r[r.week == r.week.min()] if ahead else r[r.week <= (week if week < 17 else 99)]
    last = r.groupby("gsis_id")[["team", "status"]].last()
    here = last[~last.status.isin(["CUT", "RET", "UFA"])].team.to_dict()
    return here if ahead else last.team.to_dict(), here


def deals(season, week):
    """The extensions known after that week of a season, 0 for Week 1 itself."""
    return {i: [x for x in all if x[1] < season or LATE.get((i, x[1]), 0) <= week] for i, all in DEALS.items()}


def signed(d, week, ahead=False):
    """How much of each sign every player on the board had, 0 to 1. Anyone on no roster in Week 1 keeps his last team. A rival has to
    be on a roster."""
    out = pd.DataFrame(0., d.index, SIGNS)
    for t, k in d.groupby("t"):
        now, here = teams(t, week)
        if ahead:
            spring, here = teams(t, week, True)
            now = {**now, **spring}
        r = S.rivals(k.gid, k.pos, k.t - k.exp, now, FIRST, PEOPLE[PEOPLE.index.isin(here)], t + ahead, (t, week), deals(t + ahead, 0 if ahead else week))
        out.loc[k.index, "moved"] = [float(i in now and i in FIRST and now[i] != FIRST[i]) for i in k.gid]
        out.loc[k.index, "rival"] = r.left.to_numpy()
    return out


def share(size, kept):
    """What's left of each of the five seasons, for a sign this strong that keeps kept of next season and of the four after it."""
    return 1 - np.asarray(size, float)[:, None] * (1 - np.array([kept[0]] + [kept[1]] * 4))


def factors(boards, sign, t, first=None):
    """What the marked players kept of our price by the end of season t, next season then the four after it, pulled toward no cut.

    first is what the other sign already keeps, so this one is fitted on what it left."""
    out = []
    for since, to in ((1, 1), (2, 5)):
        short = marked = seasons = 0
        for d, size in boards:
            if first:
                d = d.assign(**dict(zip(F.YEARS, (d[F.YEARS].to_numpy() * share(size.moved, first)).T)))
            got, said, n = F.known(d, t, since, to)
            s = np.where(d.ours >= F.LEAST, size[sign], 0)
            short, marked, seasons = short + ((said - got)[s > 0]).sum(), marked + (s * said).sum(), seasons + (n * s).sum()
        out.append(1 - short / max(marked, 1e-9) * seasons / (seasons + F.PULL))
    return out


def learned(boards, t):
    """Both cuts as they stood after season t, the first sign's before the second's."""
    one = factors(boards, "moved", t)
    return one, factors(boards, "rival", t, one)


def keep(d, size, cuts, signs=SIGNS, week=17):
    """What each player keeps of every season, each year at the cuts known at the time. A row a player. Before the season is over
    that means the cuts from the season before."""
    out = np.ones((len(d), 5))
    for t in sorted(d.t.unique()):
        k = (d.t == t).to_numpy()
        for sign, kept in zip(SIGNS, cuts[t - (week < 17)]):
            if sign in signs:
                out[k] *= share(size[sign][k], kept)
    return out


def priced(d, kept):
    path = d[F.YEARS].to_numpy() * F.W
    return d.O.to_numpy() * (path * kept).sum(1) / path.sum(1).clip(1e-9)


def per(d, k):
    return dict(n=int(k.sum()), returned=round(float(d.Y[k].sum() / d.O[k].sum()), 2))


def graded(d, p, base=None):
    who, e = (d.t >= F.FROM).to_numpy(), d if base is None else d.assign(O=base)
    at = lambda q: {k: v for k, v in F.grade(e, p, who & (d.pos == q).to_numpy()).items() if k in ("gain", "ahead")}
    return dict(F.grade(e, p, who), positions={q: at(q) for q in V.POS})


def examples(d, p, size, n=6):
    """The marked players our price missed most, and the ones the cut got most wrong."""
    k = (d.t >= F.FROM) & (size.max(axis=1) > 0) & (d.O >= 100)
    x = pd.DataFrame(dict(name=d.gid.map(NAME), pos=d.pos, year=d.t + 1, price=d.O, cut=p, returned=d.Y))[k].round(0)
    x["better"] = (x.price - x.returned).abs() - (x["cut"] - x.returned).abs()
    rows = lambda y: json.loads(y.drop_duplicates("name").head(n).drop(columns="better").to_json(orient="records"))
    return dict(hits=rows(x.sort_values("better", ascending=False)), misses=rows(x.sort_values("better")))


def market(lg, saved, boards, latest):
    """What players off their first team returned per $1 of KTC's price, against everyone else at their position.

    First from January 5 on, the way the calls in versus.py count it. Then for one season alone, bought in December at KTC's price
    and sold a year later at KTC's price, once with replayed prizes and once with plain fantasy points. Our price has no say in that."""
    def board(week, day):
        d = pd.concat([boards.add(saved[week][lg].query("t == @t").reset_index(drop=True), lg, day(t)) for t in V.SEASONS], ignore_index=True)
        d["won"], d["left_ours"], d["left_theirs"] = V.returned(lg, d, latest)
        return d

    jan, dec = board(17, lambda t: f"{t + 1}-01-05"), board(15, lambda t: pd.Timestamp(V.KICKOFF[t]) + pd.Timedelta(days=7 * 15 - 2))
    dec["prizes"], dec["points"] = V.one_season(boards, lg, dec, latest)
    jan, dec = V.pool(V.level(jan)), V.level(dec)
    off, moved = signed(jan, 17).moved > 0, signed(dec, 15).moved > 0
    some, held = jan.E >= F.LEAST, dec.E >= F.LEAST
    pair = lambda k: [round(float(jan.Y[k & x].sum() / jan.E[k & x].sum()), 2) for x in (off, ~off)]

    def season(k, source):
        r = lambda k: float((dec[source] * dec.E)[k].sum() / dec.E[k & dec[source].notna()].sum())
        return [round(r(k & moved), 2), round(r(k & ~moved), 2), sum(r(k & moved & (dec.t == t)) < r(k & ~moved & (dec.t == t)) for t in V.SEASONS)]

    catch = some & jan.pos.isin(["WR", "TE"])
    return dict(career=dict(all=pair(some), seasons={t + 1: pair(some & (jan.t == t)) for t in V.SEASONS}, positions={p: pair(some & (jan.pos == p)) for p in V.POS},
                            receivers_and_tight_ends={name: pair(catch & jan.age.between(*ages)) for name, ages in (("under 27", (0, 26.99)), ("27-29", (27, 29.99)), ("30+", (30, 99)))}),
                one_season={p: season(held & (dec.pos == p), "prizes") for p in V.POS}, one_season_plain_points={p: season(held & (dec.pos == p), "points") for p in V.POS})


def main():
    folder, latest, out, with_signs = Path(sys.argv[1]), json.loads(Path(sys.argv[3]).read_text()), {}, {}
    ktc = V.Boards(sys.argv[2], F.RAW)
    saved = {w: pickle.loads((folder / f"prices-w{w}.pkl").read_bytes()) for w in (2, 4, 6, 8, 10, 12, 15, 17)}
    for lg in V.LEAGUES:
        d = F.december(lg, saved[17], latest)
        boards = [(d, signed(d, 17, ahead)) for ahead in (False, True)]
        cuts = {t: learned(boards, t) for t in range(d.t.min() - 1, d.t.max() + 1)}
        used = {sign: [round(float(x), 2) for x in v] for sign, v in zip(SIGNS, learned(boards, V.om.NOW - 1))}
        res = out[lg] = dict(factors=used)
        some = d.O >= F.LEAST
        for (_, size), when in zip(boards, ("season_end", "week_1")):
            a, b = priced(d, keep(d, size, cuts, ["moved"])), priced(d, keep(d, size, cuts))
            res[when] = dict(moved=graded(d, a), rival=graded(d, b, a), both=graded(d, b),
                             returned={q: {s: [per(d, some & (d.pos == q) & (size[s] > 0)), per(d, some & (d.pos == q) & (size[s] == 0))] for s in SIGNS
                                           if s == "moved" or q in S.POS}
                                       for q in V.POS}, examples=examples(d, b, size))
        off = boards[0][1].moved > 0
        res["moved_by_season"] = {int(t) + 1: [per(d, some & (d.t == t) & k)["returned"] for k in (off, ~off)] for t in sorted(d.t.unique())}
        res["moved_by_years_in_nfl"] = {name: [per(d, some & d.exp.between(*years) & k) for k in (off, ~off)]
                                        for name, years in (("2 to 4", (1, 3)), ("5 to 7", (4, 6)), ("8 or more", (7, 30)))}
        res["in_season"] = {}
        for w, prices in saved.items():
            e = F.december(lg, prices, latest)
            kept = keep(e, signed(e, w), cuts, week=w)
            if w <= 12:
                res["in_season"][f"week {w}"] = {k: v for k, v in F.grade(e, priced(e, kept), (e.t > 0).to_numpy()).items() if k != "miss"}
            # The same boards with the signs in, for versus.py and fixes.py.
            y = prices[lg][F.YEARS].to_numpy() * kept
            with_signs.setdefault(w, {})[lg] = prices[lg].assign(ours=y @ F.W, **{c: y[:, j] for j, c in enumerate(F.YEARS)})
        res["ktc"] = market(lg, saved, ktc, latest)
        print(lg, json.dumps(res["ktc"]))
        print(lg, json.dumps(used), "\n  season end", {k: (v["gain"], v["ahead"], v["without_best2"], v["miss"]) for k, v in res["season_end"].items() if "gain" in v},
              "\n  week 1    ", {k: (v["gain"], v["ahead"], v["without_best2"], v["miss"]) for k, v in res["week_1"].items() if "gain" in v},
              "\n  in season ", {k: (v["gain"], v["ahead"]) for k, v in res["in_season"].items()}, "\n  moved, by season", res["moved_by_season"],
              "\n  moved, by years in the NFL", res["moved_by_years_in_nfl"])
        for when in ("season_end", "week_1"):
            print("  ", when, {q: (res[when]["moved"]["positions"][q], res[when]["rival"]["positions"][q]) for q in V.POS})
            print("  ", when, res[when]["returned"])
        print("  ", json.dumps(res["week_1"]["examples"]))
    (HERE / "own_team.json").write_text(json.dumps(out, indent=1) + "\n")
    (folder / "signed").mkdir(exist_ok=True)
    for w, prices in with_signs.items():
        (folder / "signed" / f"prices-w{w}.pkl").write_bytes(pickle.dumps(prices))


if __name__ == "__main__":
    main()
