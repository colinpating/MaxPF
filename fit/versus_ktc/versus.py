"""When we and KTC disagree on an NFL player, who was right? Research only, no price changes.

Our price at the time (prices.py) against KTC's on the same day (boards.py), 2020-24. Returned is replayed prize money from the
next season on, discounted 8% a year, plus what is left: half our price, half KTC $ (fit/SCORING.md). Every price is put on its
season's level first, so only who and which position can differ.

A call is a player we price 20% or more away from KTC, the Desk's own line, with $50 or more at stake. We trust it if, on December
boards and again on August boards, players moved our way by 10% or more on average, in at least three of five seasons, and still
moved our way without the three who helped us most. KTC gets the credit if they moved its way by 10% in at least three seasons. That
rule was set after seeing the results. So were two splits: quarterbacks in their first three seasons, where the live price uses a job
forecast and still runs low on first-rounders (fit/young_qb), and backs drafted in rounds 1-2 against every other back.

Those five boards share the seasons that followed, and part of the newer ones is an estimate. So each call is also held for one
season alone: bought at KTC $, credited with that season's prizes, sold at KTC $ the next December. No season is counted twice and
our price has no say in what a player is still worth. "plain" repeats that with fantasy points above one bar shared by backs,
receivers and tight ends in place of the replayed prizes, so nothing in the result comes from us.

The trade puts two calls together: a receiver (or quarterback) we'd sell for a back we'd buy at the same KTC price. The draft-round
check leaves our price out: two backs at the same KTC price, one drafted in rounds 1-2 and one later. "split" reruns both with the
prize money divided between positions the way it was in 2015-19, to take out the league's shift toward backs.

The last part asks what KTC knows that we don't, by mixing the two prices:
  position   our total for each position, split between its players the way KTC splits it
  half       halfway between that and ours
  theirs     KTC's total for each position, split our way

usage: RAW=... python3 versus.py PRICES_DIR BOARDS_DIR LATEST.json      after prices.py, own_team.py (PRICES_DIR is its signed folder)
and timing.py. Writes results.json, site-sf.json and site-1qb.json here.
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "fit/ktc/rookie_classes"), str(ROOT / "fit/ktc"), str(ROOT)]
import one_method as om
import study as rookies  # fit/ktc/rookie_classes/study.py, for the replayed prizes
import timing
from boards import Boards, canon
from compare_ktc import load_ktc
from market_price import POWER

LEAGUES, POS, SEASONS = ("sf", "1qb"), om.POS, range(2020, 2025)
GROUPS = ("QB", "young QB", "RB", "late RB", "WR", "TE")          # QB means year four or later, RB drafted in rounds 1-2
KICKOFF = {2020: "2020-09-10", 2021: "2021-09-09", 2022: "2022-09-08", 2023: "2023-09-07", 2024: "2024-09-05", 2025: "2025-09-04"}
WEEKS = (2, 4, 6, 8, 10, 12, 15)
AFTER = {"January 12": "01-12", "February 15": "02-15", "March 20": "03-20", "April 20": "04-20", "May 10": "05-10", "July 1": "07-01",
         "August 1": "08-01", "August 28": "08-28"}
MAIN = {"December": 15, "August": "August 28"}
WEIGHTS = (0, .25, .5, .75)
FLOOR, CALL, EARLY = 50, 1.2, 64
RNG = np.random.default_rng(1226)


def left(lg, book):
    """Today's dollars for every NFL player, ours and KTC's. The price book holds only players on a roster in the league, and an old
    call shouldn't lose what is left because nobody there holds him today. Ours leaves the team signs out, on the same total, so the
    test of those signs isn't graded with them."""
    d = pd.read_csv(ROOT / f"fit/ktc/current/dynasty_title{'' if lg == 'sf' else '_1qb'}.csv").set_index("player_id")
    d = d[(d.g + d.g_prev >= 4) | d.prior_weight.notna()]                 # the site prices nobody else
    t = d.filter(regex=r"^t20\d\d$").to_numpy()
    if "keep_next" in d:
        whole = t / d[["keep_next"] + ["keep_later"] * 4].to_numpy()
        t = whole * t.sum(0) / whole.sum(0)
    ours = 37 * t @ 1.08 ** -np.arange(5)
    quoted = [p for p in book["players"] if p.get("t") and (p.get("k") or 0) > 0]
    rate = sum(map(rookies.lifetime, quoted)) / sum(p["k"] ** POWER for p in quoted)
    k = load_ktc(lg).drop_duplicates(["key", "pos"], keep=False).set_index(["key", "pos"]).ktc
    k = k.reindex(pd.MultiIndex.from_arrays([d.name.map(canon), d.pos])).fillna(0).to_numpy(float)
    return dict(zip(d.index, ours)), dict(zip(d.index, rate * k ** POWER))


def returned(lg, players, latest, size=None):
    """Prizes won so far, then what is left at our price and at KTC $, each discounted to the season after the price.

    size rescales a position's money by season, with the row "left" for what is left. See held()."""
    pos = players.drop_duplicates("gid").set_index("gid").pos.to_dict()
    usd, _, book = rookies.dollars(lg, pos, latest)
    career = 1 + json.loads((ROOT / "fit/ktc/adjacent.json").read_text())[lg]["excess"]
    ours, theirs = left(lg, book)
    end = om.NOW + 1
    much = (lambda y, g: 1.) if size is None else (lambda y, g: size.at[y, pos[g]])
    won = [sum(usd.get((g, y), 0) * much(y, g) / 1.08 ** (y - s) for y in range(s, end)) / career for g, s in zip(players.gid, players.cls)]
    fade = 1.08 ** -(end - players.cls.to_numpy(float)) * [much("left", g) for g in players.gid]
    return np.array(won), fade * players.gid.map(ours).fillna(0).to_numpy(), fade * players.gid.map(theirs).fillna(0).to_numpy()


def level(d, market="score", close=("ours", "theirs"), power=POWER):
    """Every price on the season's level. O ours, K KTC's, E our position totals in KTC's order, T their totals in our order.
    Y is what they returned over their careers. one and plain are what they were worth after a season."""
    y = d.won + sum(d["left_" + c] for c in close) / max(1, len(close))
    k = d[market] ** power
    by = lambda v: v.groupby(d.t).transform("sum")
    out = d.assign(Y=y, O=d.ours * by(y) / by(d.ours), K=k * by(y) / by(k))
    total = lambda c: out.groupby(["t", "pos"])[c].transform("sum")
    out["E"], out["T"] = out.K * total("O") / total("K"), out.O * total("K") / total("O")
    return out.assign(one=out.K * out.hold, plain=out.K * out.hold_plain) if "hold" in out else out


def pool(d):
    """Players either of us has at $20 or more."""
    return d[d[["O", "K"]].max(axis=1) >= 20].reset_index(drop=True)


def flips(d, price):
    """Close calls (fit/SCORING.md): what each player's changed calls earned against everyone we priced within $37 or 25% of him."""
    out = np.zeros(len(d))
    for ix in d.groupby("t").indices.values():
        a, b, y = d.O.to_numpy()[ix], price[ix], d.Y.to_numpy()[ix]
        near = np.abs(a[:, None] - a) <= np.maximum(37, .25 * np.maximum(a[:, None], a))
        np.fill_diagonal(near, False)
        turn = (np.sign(b[:, None] - b) - np.sign(a[:, None] - a)) / 2
        out[ix] = (turn * (y[:, None] - y) * near).sum(1) / np.maximum(1, near.sum(1))
    return out


def seasons(d, v):
    return pd.Series(v, d.index).groupby(d.t).mean().to_numpy()


def miss(d, price, keep=slice(None)):
    return float(np.sqrt(np.mean((price - d.Y.to_numpy())[keep] ** 2)))


def score(d, price, keep=None):
    keep = np.ones(len(d), bool) if keep is None else np.asarray(keep)
    by = pd.Series(flips(d, price)[keep]).groupby(d.t.to_numpy()[keep]).mean()
    return dict(trades=round(float(by.mean()), 1), ahead=f"{int((by > 0).sum())}/{len(by)}",
                miss=round(miss(d, price, keep) - miss(d, d.O.to_numpy(), keep), 1))


def swap(d, price, tol=.15):
    """Two players KTC prices within 15% of each other, at FLOOR or more. Take the one this price likes. What did that earn over the other?"""
    out = []
    for ix in d.groupby("t").indices.values():
        k, p, y = d.K.to_numpy()[ix], price[ix], d.Y.to_numpy()[ix]
        ok = (np.minimum(k[:, None], k) >= FLOOR) & (np.abs(k[:, None] - k) <= tol * np.maximum(k[:, None], k))
        side = np.sign(np.round(p[:, None] - p, 6)) * ok
        n = (side != 0).sum(1)
        out.append(((side * (y[:, None] - y)).sum(1)[n > 0] / n[n > 0]).mean())
    return [round(float(v), 1) for v in out]


def ranges(d, price):
    """95% ranges at the chosen rule: players resampled, then whole seasons resampled. Seasons count equally in trades, as in score()."""
    e, a, b = flips(d, price), (price - d.Y.to_numpy()) ** 2, (d.O.to_numpy() - d.Y.to_numpy()) ** 2
    who = list(d.groupby("gid").indices.values())
    when = list(d.groupby("t").indices.values())
    year = np.unique(d.t, return_inverse=True)[1]
    out = {}
    for name, groups in (("players", who), ("seasons", when)):
        pick = RNG.integers(0, len(groups), (4000, len(groups)))
        if name == "seasons":
            t = np.array([e[i].mean() for i in groups])[pick].mean(1)
        else:
            total, size = (np.array([np.bincount(year[i], v[i], len(when)) for i in groups]) for v in (e, np.ones(len(e))))
            with np.errstate(invalid="ignore"):
                t = np.nanmean(total[pick].sum(1) / size[pick].sum(1), axis=1)
        draw = np.array([[a[i].sum(), b[i].sum(), len(i)] for i in groups])[pick].sum(1)
        m = np.sqrt(draw[:, 0] / draw[:, 2]) - np.sqrt(draw[:, 1] / draw[:, 2])
        out[name] = dict(trades=[round(float(v), 1) for v in np.percentile(t, [2.5, 97.5])], miss=[round(float(v), 1) for v in np.percentile(m, [2.5, 97.5])])
    return out


def calls(d):
    """Players we have 20% or more away from KTC, by position: KTC's price, what they returned, and the seasons we were right."""
    out = {}
    for p in GROUPS:
        for way, sign in (("buy", 1), ("sell", -1)):
            z = side(d, p, way)
            by = z.groupby("t")[["K", "Y"]].sum()
            helped = (sign * (z.Y - z.K)).groupby(z.gid).sum()
            best, worst = helped.nlargest(3).index, helped.nsmallest(3).index
            out[f"{way} {p}"] = r = dict(
                n=len(z), ktc=round(z.K.mean()), ours=round(z.O.mean()), returned=round(z.Y.mean()), change=change(z),
                by_year=yearly(by, "Y"), right=[bool(sign * (by.Y - by.K).get(t, 0) > 0) for t in SEASONS], each=round(float((sign * (z.Y - z.K) > 0).mean()), 2),
                without_best3=change(z[~z.gid.isin(best)]), best3=names(z, best), without_worst3=change(z[~z.gid.isin(worst)]), worst3=names(z, worst),
                players=spread(z, "gid"), seasons=spread(z, "t"))
            for name, v in (("one_season", "one"), ("one_season_plain_points", "plain")):
                if v not in z:
                    continue
                q = z[z.K > 0]
                by = q.groupby("t")[["K", v]].sum()
                best = (sign * (q[v] - q.K)).groupby(q.gid).sum().nlargest(3).index
                r[name] = dict(value=round(q[v].mean()), change=change(q, v), by_year=yearly(by, v),
                               right=[bool(sign * (by[v] - by.K).get(t, 0) > 0) for t in SEASONS], without_best3=change(q[~q.gid.isin(best)], v))
    return out


def yearly(by, value):
    return [round(float(by[value].get(t, 0) / by.K.get(t, np.inf) - 1), 2) if t in by.index else None for t in SEASONS]


def change(z, value="Y"):
    return round(float(z[value].sum() / z.K.sum() - 1), 3)


def plain_points(lg):
    """Season points above a bar shared by backs, receivers and tight ends (the last flex starter) and, for quarterbacks, the last starter."""
    out = {}
    for y in range(SEASONS[0] + 1, SEASONS[-1] + 2):
        d = pd.read_parquet(om.RAW + f"/stats_player_week_{y}.parquet",
                            columns=["player_id", "position", "week", "season_type", "fantasy_points", "fantasy_points_ppr", "receptions"])
        d = d[(d.season_type == "REG") & (d.week <= 17)].fillna(0)
        d["pos"] = d.position.replace("FB", "RB")
        d["pts"] = (d.fantasy_points + d.fantasy_points_ppr) / 2 + (lg == "sf") * .5 * d.receptions * (d.pos == "TE")
        s = d[d.pos.isin(POS)].groupby(["player_id", "pos"]).agg(pts=("pts", "sum"), g=("week", "nunique")).reset_index()
        s["ppg"] = s.pts / s.g
        full = s[s.g >= 6]
        flex = full[full.pos != "QB"]
        flex = flex.drop(pd.concat([flex[flex.pos == p].nlargest(n, "ppg") for p, n in (("RB", 24), ("WR", 24), ("TE", 12))]).index)
        bar = np.where(s.pos == "QB", full[full.pos == "QB"].nlargest(24 if lg == "sf" else 12, "ppg").ppg.min(),
                       flex.nlargest(36 if lg == "sf" else 24, "ppg").ppg.min())
        out.update({(g, y): v for g, v in zip(s.player_id, s.g * (s.ppg - bar).clip(lower=0))})
    return out


def one_season(boards, lg, d, latest):
    """What each player was worth after one season, per $1 of KTC price: that season's prizes and his KTC price a year later. Then plain points.

    KTC's scores need a dollar size here. It is the one at which buying everyone earns 8%, and each season's average is then taken out."""
    a, b = d.score ** POWER, []
    for t, g in d.groupby("t"):
        later = boards.add(g[["gid", "pos", "ours"]], lg, pd.Timestamp(KICKOFF[t + 1]) + pd.Timedelta(days=7 * 15 - 2))
        b.append(pd.Series(later.score.fillna(0).to_numpy() ** POWER, g.index))
    b = pd.concat(b).reindex(d.index)
    prizes = rookies.dollars(lg, d.drop_duplicates("gid").set_index("gid").pos.to_dict(), latest)[0]
    out = []
    for source in (prizes, plain_points(lg)):
        cash = np.array([source.get((g, t + 1), 0) for g, t in zip(d.gid, d.t)])
        size = cash.sum() / (1.08 * a.sum() - b.sum())
        end = cash + size * b
        average = end.groupby(d.t).transform("sum") / (size * a).groupby(d.t).transform("sum")
        out.append(end / average / (size * a).where(a > 0))
    return out


def side(d, group, way, line=CALL):
    on = d.O >= line * d.K if way == "buy" else d.K >= line * d.O
    pos = group.split()[-1]
    if pos in ("QB", "RB"):
        on &= (d.exp >= 3 if pos == "QB" else d.pick <= EARLY) == (group == pos)
    return d[on & (d[["O", "K"]].max(axis=1) >= FLOOR) & (d.pos == pos)]


def drafted(d, pos, early):
    return d[(d.pos == pos) & ((d.pick <= EARLY) == early)]


def trade(d, give, get, value="Y", tol=.15, skip=()):
    """Get one player, give another KTC prices within 15% of him, both $50 or more there. give and get pick them from a season's board."""
    out, won, cost = [], [], []
    for t, g in d[d.K >= FLOOR].groupby("t"):
        a, b = give(g), get(g)
        b = b[~b.gid.isin(skip)]
        near = np.abs(a.K.to_numpy()[:, None] - b.K.to_numpy()) <= tol * np.maximum(a.K.to_numpy()[:, None], b.K.to_numpy())
        use = near.any(0)
        gain = b[value].to_numpy()[use] - (near * a[value].to_numpy()[:, None]).sum(0)[use] / near.sum(0)[use]
        out.append(round(float(gain.mean()), 1))
        won += [(g, t, x) for g, x in zip(b.gid[use], gain)]
        cost.append(b.K[use].mean())
    by = pd.DataFrame(won, columns=["gid", "t", "gain"])
    # Every draw averages its seasons equally, like the gain itself.
    total, size = (by.pivot_table(index="gid", columns="t", values="gain", aggfunc=f, fill_value=0).to_numpy(float) for f in ("sum", "count"))
    who = RNG.integers(0, len(total), (4000, len(total)))
    with np.errstate(invalid="ignore"):
        players = np.nanmean(total[who].sum(1) / size[who].sum(1), axis=1)
    each = by.groupby("t").gain.mean().to_numpy()
    seasons = each[RNG.integers(0, len(each), (4000, len(each)))].mean(1)
    reach = {k: [round(float(x)) for x in np.percentile(v, [2.5, 97.5])] for k, v in (("players", players), ("seasons", seasons))}
    return dict(price=round(float(np.mean(cost))), gain=round(float(np.mean(out)), 1), years=out, backs=len(by), won=round(float((by.gain > 0).mean()), 2),
                **reach, best3=list(by.groupby("gid").gain.sum().nlargest(3).index))


BUY = lambda g, line=CALL: side(g, "RB", "buy", line)
SELL = {p: lambda g, line=CALL, p=p: side(g, p, "sell", line) for p in ("WR", "QB")}


def looks(d, august, give, get):
    """A trade over careers and one season, on plain points, from August, and without its three best."""
    full, one = trade(d, give, get), trade(d, give, get, "one")
    return dict(career=full, season=one, plain_points=trade(d, give, get, "plain"), august=trade(august, give, get),
                without_best3=trade(d, give, get, skip=full["best3"])["years"], season_without_best3=trade(d, give, get, "one", skip=one["best3"])["years"])


def named(out, d, august):
    for k, v in out.items():
        if isinstance(v, dict):
            v["best3"] = names(august if k == "august" else d, v["best3"])
    return out


def trades(d, august, pos):
    anyone = lambda g: g[g.pos == pos]
    out = looks(d, august, SELL[pos], BUY)
    for name, early in (("any_early", True), ("any_late", False)):
        out[name] = trade(d, anyone, lambda g: drafted(g, "RB", early))
        out[name + "_season"] = trade(d, anyone, lambda g: drafted(g, "RB", early), "one")
    return named(out, d, august)


def rounds(d, august, pos):
    """Two players at the same KTC price, one drafted in rounds 1-2 and one later, whatever we thought of either."""
    return named(looks(d, august, lambda g: drafted(g, pos, False), lambda g: drafted(g, pos, True)), d, august)


def longer(lg, p, latest):
    """The same check at our own price, every December since 2012."""
    d = p.assign(name=p.gid)
    won, ours, theirs = returned(lg, d, latest)
    d["Y"] = won + (ours + theirs) / 2
    d["K"] = d.ours * d.groupby("t").Y.transform("sum") / d.groupby("t").ours.transform("sum")
    out = trade(d, lambda g: drafted(g, "RB", False), lambda g: drafted(g, "RB", True))
    rest = trade(d, lambda g: drafted(g, "RB", False), lambda g: drafted(g, "RB", True), skip=out.pop("best3"))
    return out | dict(first=int(d.t.min()), without_best3=rest["years"])


def waiting(at):
    """What the receiver-for-back trade costs later in the offseason, against the same calls in December."""
    base = level(at[15])
    out = {}
    for name in AFTER:
        rows = []
        for t in SEASONS:
            g = base[base.t == t]
            later = at[name][at[name].t == t].set_index("gid").score.reindex(g.gid).fillna(0).to_numpy() ** POWER
            then = (g.score ** POWER).to_numpy()
            on = {w: g.index.isin(side(g, p, w).index) & (then > 0) for p, w in (("RB", "buy"), ("WR", "sell"))}
            rows.append((later[on["buy"]].sum() / then[on["buy"]].sum()) / (later[on["sell"]].sum() / then[on["sell"]].sum()))
        out[name] = [round(float(r), 2) for r in rows]
    return out


def drift(at):
    """What was left of KTC's January 12 price by each later date, for the players behind each December call, and in how many years it
    had dropped. No games are played in between."""
    base, out = level(at[15]), {}
    for call in (f"{way} {p}" for way in ("buy", "sell") for p in GROUPS):
        way, p = call.split(" ", 1)
        usd = {name: np.zeros(len(SEASONS)) for name in AFTER}
        for i, t in enumerate(SEASONS):
            g = base[base.t == t]
            ids = g.gid[g.index.isin(side(g, p, way).index)]
            for name in AFTER:
                d = at[name][at[name].t == t].set_index("gid")
                usd[name][i] = (d.score.reindex(ids).fillna(0) ** POWER).sum()
        first = usd["January 12"]
        out[call] = {name: [round(float(v.sum() / first.sum()), 2), int((v < first).sum())] for name, v in usd.items()}
    return out


def stress(d):
    """The calls and the trade with another dollar curve for KTC's scores, and with FantasyPros rankings as the market. Then the trade
    with the 20% line and the 15% price match moved, because one player on the line can carry a back in or out."""
    out, draws, z = {}, RNG.bit_generator.state, level(d)
    out["cutoffs"] = {f"{line} {tol}": [t["gain"], sum(x > 0 for x in t["years"])] for line in (1.15, 1.2, 1.25) for tol in (.1, .15, .2, .25)
                      for t in [trade(z, lambda g: SELL["WR"](g, line), lambda g: BUY(g, line), tol=tol)]}
    RNG.bit_generator.state = draws
    for name, how in (("power 1.6", dict(power=1.6)), ("power 2.2", dict(power=2.2)), ("rankings", dict(market="ranked"))):
        z = level(d.drop(columns=["hold", "hold_plain"], errors="ignore"), **how)
        both = dict(trade=trade(z, SELL["WR"], BUY), rounds=trade(z, lambda g: drafted(g, "RB", False), lambda g: drafted(g, "RB", True)))
        out[name] = {c: [v["change"], sum(v["right"]), v["without_best3"]] for c, v in calls(z).items()} | {
            k: [t["gain"], sum(x > 0 for x in t["years"])] for k, t in both.items()}
    return out


def split(lg, latest):
    """Each position's share of the prizes, by season. This season's is so far."""
    d = pd.read_csv(ROOT / f"fit/ktc/replay_payout_{lg}.csv")
    who = pd.read_parquet(om.RAW + "/players.parquet").dropna(subset=["gsis_id"]).drop_duplicates("gsis_id").set_index("gsis_id").position.replace("FB", "RB")
    who = who[who.isin(POS)]
    s = d.assign(pos=d.pid.map(who)).pivot_table(index="season", columns="pos", values="cash", aggfunc="sum")[list(POS)]
    now = pd.Series({g: v for (g, y), v in rookies.dollars(lg, who.to_dict(), latest)[0].items() if y == om.NOW})
    s.loc[om.NOW] = now.groupby(now.index.map(who)).sum()
    return s.div(s.sum(axis=1), axis=0)


def held(lg, d, latest):
    """How much of the edge is the league shifting toward backs? The same trades with every season's prize split, and today's prices,
    held at what positions earned in 2015-19, then in 2015-16, the best stretch for receivers."""
    s = split(lg, latest)
    recent, draws = s.loc[2023:2025].mean(), RNG.bit_generator.state
    out = dict(shares={f"{a}-{b}": {p: round(100 * float(v), 1) for p, v in s.loc[a:b].mean().items()}
                       for a, b in ((2015, 2016), (2015, 2019), (2015, 2020), (2020, 2022), (2021, 2025), (2023, 2025), (om.NOW, om.NOW))})
    anyone = lambda pos: lambda g: g[g.pos == pos]
    kinds = dict(trade=(SELL["WR"], BUY), any_back=(anyone("WR"), anyone("RB")), rounds=(lambda g: drafted(g, "RB", False), lambda g: drafted(g, "RB", True)))
    for name, then in (("as_it_happened", None), ("2015-19", s.loc[2015:2019].mean()), ("2015-16", s.loc[2015:2016].mean())):
        z = d.drop(columns=["hold", "hold_plain"], errors="ignore")
        if then is not None:
            size = then / s
            size.loc["left"] = then / recent
            z["won"], z["left_ours"], z["left_theirs"] = returned(lg, z, latest, size)
        z = level(z)
        out[name] = {k: [t["gain"], sum(v > 0 for v in t["years"])] for k, t in ((k, trade(z, *who)) for k, who in kinds.items())}
    RNG.bit_generator.state = draws         # so this check leaves every other range as it was
    return out


def names(z, ids):
    return [z.name[z.gid == i].iloc[0] for i in ids]


def spread(z, unit):
    """95% range of the change when players, or whole seasons, are resampled."""
    s = z.groupby(unit)[["Y", "K"]].sum().to_numpy()
    draw = s[RNG.integers(0, len(s), (4000, len(s)))].sum(1)
    return [round(float(v), 2) for v in np.percentile(draw[:, 0] / draw[:, 1] - 1, [2.5, 97.5])]


def status(name, december, august):
    """trust, mixed (good in December but not on every check), few (too few players), ktc (it did better) or even."""
    sign, c = 1 if name.startswith("buy") else -1, december[name]
    if c["n"] < 20:
        return "few"
    good = [sign * x["change"] >= .1 and sum(x["right"]) >= 3 for x in (c, august[name])]
    if all(good) and all(sign * x["without_best3"] > 0 for x in (c, august[name])):
        return "trust"
    if good[0]:
        return "mixed"
    return "ktc" if sign * c["change"] <= -.1 and sum(c["right"]) <= 2 else "even"


def by_rank(d):
    """Stars or depth: what each $1 of KTC price returned by KTC rank, and a top-12 star against the two players KTC calls even."""
    d = d[d.K > 0].assign(rank=lambda x: x.groupby("t").K.rank(ascending=False, method="first"))
    tiers = {}
    for lo, hi in ((1, 12), (13, 36), (37, 150), (151, 300)):
        by = d[d["rank"].between(lo, hi)].groupby("t")[["Y", "K"]].sum()
        tiers[f"{lo}-{hi}"] = [round(float(v), 2) for v in by.Y / by.K]
    pairs = []
    for t, g in d.groupby("t"):
        for s in g[g["rank"] <= 12].itertuples():
            pairs.append((t, s.Y, 2 * g.loc[(g.K - s.K / 2).abs().nsmallest(10).index, "Y"].mean()))
    by = pd.DataFrame(pairs, columns=["t", "star", "pair"]).groupby("t").mean()
    return dict(tiers=tiers, star=round(by.star.mean()), pair=round(by.pair.mean()), ahead=int((by.star > by.pair).sum()))


def page(lg, res):
    """What Dynasty Desk shows. Each call: side, position, players, KTC $, returned, seasons right, % of players right, one season (change
    and seasons right, then the same on plain points), status."""
    december, august = res["main"]["December"], res["main"]["August"]
    calls = [[*c.split(" ", 1), v["n"], v["ktc"], v["returned"], [int(r) for r in v["right"]], round(100 * v["each"]),
              [x for k in ("one_season", "one_season_plain_points") for x in (round(100 * v[k]["change"]), sum(v[k]["right"]))], res["status"][c]]
             for c, v in december["calls"].items()]
    pick = lambda t: [round(t["gain"]), sum(v > 0 for v in t["years"])]
    return dict(schema=1, league=lg, seasons=[SEASONS[0], SEASONS[-1]], line=CALL, calls=calls,
                trade={p: dict(price=t["career"]["price"], career=pick(t["career"]), season=pick(t["season"]), august=pick(t["august"]),
                               any=pick(t["any_early"]), late=pick(t["any_late"]), won=round(100 * t["career"]["won"])) for p, t in res["trade"].items()},
                held=[round(res["split"]["2015-19"]["trade"][0]), res["split"]["2015-19"]["trade"][1]],
                rounds=dict(career=pick(res["rounds"]["RB"]["career"]), season=pick(res["rounds"]["RB"]["season"]), august=pick(res["rounds"]["RB"]["august"]),
                            rest=round(float(np.mean(res["rounds"]["RB"]["without_best3"]))), missed=december["calls"]["sell RB"]["worst3"]),
                waiting={d: [round(100 * float(np.mean(v)) - 100), sum(x > 1 for x in v)] for d, v in res["waiting"].items() if d in ("January 12", "August 28")},
                drift={c: v["August 28"] for c, v in res["drift"].items()},
                timing=timing.shown(json.loads((HERE / "timing.json").read_text())[lg]),
                moved=json.loads((HERE / "own_team.json").read_text())[lg]["ktc"]["one_season"],
                swap=[[round(float(np.mean(m["swaps"]["ours"]))), sum(v > 0 for v in m["swaps"]["ours"])] for m in (december, august)],
                stars=dict(tiers=[round(float(np.mean(v)), 2) for v in december["stars"]["tiers"].values()],
                           **{k: december["stars"][k] for k in ("star", "pair", "ahead")}))


def main():
    prices, latest = Path(sys.argv[1]), json.loads(Path(sys.argv[3]).read_text())
    boards = Boards(sys.argv[2], om.RAW)
    saved = {w: pickle.loads((prices / f"prices-w{w}.pkl").read_bytes()) for w in WEEKS}
    result, site = {}, {}
    for lg in LEAGUES:
        at = {}
        for name in (*WEEKS, *AFTER):
            rows = []
            for t in SEASONS:
                p = saved[15 if name in AFTER else name][lg]
                when = f"{t + 1}-{AFTER[name]}" if name in AFTER else pd.Timestamp(KICKOFF[t]) + pd.Timedelta(days=7 * name - 2)
                rows.append(boards.add(p[p.t == t].reset_index(drop=True), lg, when))
            d = pd.concat([r for r in rows if r is not None], ignore_index=True)
            d["won"], d["left_ours"], d["left_theirs"] = returned(lg, d, latest)
            at[name] = d
        at[15]["hold"], at[15]["hold_plain"] = one_season(boards, lg, at[15], latest)
        res = result[lg] = dict(dates={}, main={})
        for name, d in at.items():
            d = pool(level(d))
            gap = d.O - d.E
            res["dates"][f"week {name}" if isinstance(name, int) else name] = dict(
                best=round(float((gap * (d.Y - d.E)).sum() / (gap ** 2).sum()), 2),
                **{str(w): score(d, (w * d.O + (1 - w) * d.E).to_numpy()) for w in WEIGHTS})
        for label, name in MAIN.items():
            full = level(at[name])
            d = pool(full)
            half = ((d.O + d.E) / 2).to_numpy()
            cut = {"QB": d.pos == "QB", "RB": d.pos == "RB", "WR": d.pos == "WR", "TE": d.pos == "TE", "rookies": d.exp == 0, "years 2-3": d.exp.between(1, 2),
                   "years 4-6": d.exp.between(3, 5), "year 7 on": d.exp >= 6}
            stars = d.groupby("gid").Y.max().nlargest(5).index
            keep = d[~d.gid.isin(stars)].reset_index(drop=True)
            won = pool(level(at[name], close=()))
            other = pool(level(at[name], "ranked"))
            closing = pool(level(at[name], close=("theirs",)))
            mid = lambda x: ((x.O + x.E) / 2).to_numpy()
            share = full.groupby(["t", "pos"])[["K", "O", "Y"]].sum()
            share = share / share.groupby("t").transform("sum")
            res["main"][label] = dict(
                players=len(d), filled=int(at[name].assign(r=full.groupby("t").K.rank(ascending=False)).query("r <= 150 and filled").shape[0]),
                position=score(d, d.E.to_numpy()), half=score(d, half), theirs=score(d, d["T"].to_numpy()), ranges=ranges(d, half),
                groups={k: score(d, half, v) for k, v in cut.items()}, without_five=score(keep, mid(keep)), prizes_only=score(won, mid(won)),
                ktc_closes=score(closing, mid(closing)), rankings=score(other, mid(other)),
                swaps={"ours": swap(d, d.O.to_numpy()), "position": swap(d, d.E.to_numpy()), "half": swap(d, half)},
                calls=calls(full), stars=by_rank(full),
                shares={p: {c: [round(100 * float(v), 1) for v in share.xs(p, level="pos")[k]]
                            for c, k in (("ktc", "K"), ("ours", "O"), ("returned", "Y"))} for p in POS})
        december, august = res["main"]["December"], res["main"]["August"]
        res["status"] = {c: status(c, december["calls"], august["calls"]) for c in december["calls"]}
        full = level(at[15]), level(at["August 28"])
        res["trade"] = {p: trades(*full, p) for p in (("WR", "QB") if lg == "sf" else ("WR",))}
        res["rounds"] = {p: rounds(*full, p) for p in ("RB", "WR", "TE")} | dict(our_price=longer(lg, saved[15][lg], latest))
        res["waiting"], res["drift"], res["stress"], res["split"] = waiting(at), drift(at), stress(at[15]), held(lg, at[15], latest)
        site[lg] = page(lg, res)
    (HERE / "results.json").write_text(json.dumps(result, indent=1) + "\n")
    for lg in LEAGUES:
        (HERE / f"site-{lg}.json").write_text(json.dumps(site[lg], separators=(",", ":")) + "\n")
    for lg in LEAGUES:
        print("\n", lg)
        for k, v in result[lg]["dates"].items():
            print(f"  {k:12s} best weight {v['best']:5.2f}  " +
                  "  ".join(f"{w}: {v[str(w)]['miss']:+.1f} {v[str(w)]['trades']:+.1f} {v[str(w)]['ahead']}" for w in WEIGHTS))
        for k, v in result[lg]["main"].items():
            print(" ", k, json.dumps(v))
        print("  site", site[lg])


if __name__ == "__main__":
    main()
