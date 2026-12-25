"""Would one dollar rate for rookies and veterans beat today's two? All 14 settled draft classes, 2008-21.

The draft rate was set on the 2015-21 classes. This repeats the question on every class with five finished seasons, with each
class priced by fits that never saw it. Three prices for the same held-out point forecasts:

  today      the draft rate ($3.28 SF, $3.82 1QB a point) and the small-season correction learned from NFL forecasts
  one rate   the NFL rate ($2.83, $3.20) and a small-season correction learned from rookie forecasts, same estimator and gate
  level      one rate, then every rookie scaled so all other classes returned $1 per $1

Four checks: points forecast against points scored, dollars returned per dollar of price for rookies and veterans on one
yardstick, choices in rookie drafts, and close rookie-for-veteran trades. Holding out one class at a time makes the first one come
out near 100% almost by construction, so it can't show that forecasts are unbiased. fresh.py has the tests that can.

usage: RAW=... python3 fit/conversion/fourteen.py PROSPECTS LATEST.json INPUTS
PROSPECTS is a checkout of the private prospect model after ./update.sh --offline (it needs work/). INPUTS holds orders.csv from
rookie_classes/inputs.py. Writes fourteen.json, totals only.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "fit/ktc/rookie_classes"), str(ROOT / "fit/ktc"), str(ROOT)]
import one_method as om
import study
from rank_pull import picks

PROS, LATEST, INPUTS = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
sys.path.insert(0, str(PROS / "tools"))
import trade_par as tp

from tools.typical import RATES as NFL

CLASSES, W = range(2008, 2022), tp.W
YEARS = pd.MultiIndex.from_arrays
RNG = np.random.default_rng(1225)


def learn(z):
    """one_method.discounts on another set of forecasts: value v against forecast f, each in value points."""
    fade, out = (1 - z.f / 2).clip(lower=0), {}
    z = z.assign(miss=fade * (z.v - z.f), mass=fade ** 2 * z.f)
    for pos, g in z.groupby("pos"):
        g = g.groupby("pid")[["miss", "mass"]].sum()
        m = g.mass.sum()
        raw = g.miss.sum() / m
        var = ((g.miss - raw * g.mass) ** 2).sum() / m ** 2
        out[pos] = float(np.clip(raw * (1 - 4 * var / raw ** 2) * m / (m + 10), -1, 1)) if raw ** 2 > 4 * var else 0.
    return out


def pairs(d, replay, k):
    """Annual forecast and replayed value for every season the replays cover."""
    return pd.DataFrame([(r.gid, r.cls, r.pos, r.par[h] * k, replay.get((r.gid, r.cls + h), 0.)) for r in d.itertuples() for h in range(5) if r.cls + h >= 2015],
                        columns="pid cls pos f v".split())


def forecasts(lg, rates, seasons):
    rows, frames = [], {}
    for pos in tp.POS:
        d = tp.read(pos, PROS / "work", PROS / "outputs")
        frames[pos] = d.assign(age=tp.entry_age(d)).set_index("row")
        for idx, par, _ in tp.project(d, seasons, lg, rates):
            g = frames[pos].loc[idx]
            if g.draft_class.iloc[0] not in CLASSES:
                continue
            for i, r, f, a in zip(idx, g.itertuples(), par, tp.targets(g, seasons, lg)):
                rows.append(dict(row=i, pos=pos, cls=int(r.draft_class), pick=r.pick, gid=r.gsis_id, name=r.player, par=f, real=a))
    return pd.DataFrame(rows), frames


def annual(z, k, b):
    return tp.price(np.stack(z.par), k, z.pos.map(b).values)


def lifetime(z, frames, k, b, career):
    """Today's export path: five annual values, then the career adjustment."""
    out = pd.Series(0., z.index)
    for (pos, cls), g in z.groupby(["pos", "cls"]):
        kk, bb = k(cls), b(cls)[pos]
        par = np.stack(g.par)
        pts = tp.price(par, kk, [bb] * len(g))
        fr = frames[pos].loc[g.row].assign(k=kk, beta=bb, par=par[:, -1], live=pts @ W)
        scale, _ = tp.extend(fr, career["held"].get(str(cls), career["live"]))
        out[g.index] = 37 * (pts * scale[:, None]) @ W
    return out


def ratio(d, price):
    a = d.assign(p=price).groupby("cls")[["got", "p"]].sum().values
    draw = [(lambda i: a[i, 0].sum() / a[i, 1].sum())(RNG.integers(0, len(a), len(a))) for _ in range(4000)]
    return dict(all=round(a[:, 0].sum() / a[:, 1].sum(), 2), range=[round(float(v), 2) for v in np.percentile(draw, [2.5, 97.5])],
                **{p: round(g.got.sum() / price[g.index].sum(), 2) for p, g in d.groupby("pos")})


def returned_rows(lg, d, value):
    """Replayed prizes since each row's first season plus what is left (half ours, half KTC $), on the scale of our prices."""
    usd, priced, book = value
    career = 1 + json.loads((study.K / "adjacent.json").read_text())[lg]["excess"]
    q = [p for p in book["players"] if p.get("t") and (p.get("k") or 0) > 0]
    rate = sum(map(study.lifetime, q)) / sum(p["k"] ** 1.9 for p in q)
    left = {g: (study.lifetime(p) + rate * (p.get("k") or 0) ** 1.9) / 2 for g, p in priced.items()}
    return [sum(usd.get((g, y), 0) / 1.08 ** (y - s) for y in range(s, om.NOW + 1)) / career + left.get(g, 0) / 1.08 ** (om.NOW + 1 - s)
            for g, s in zip(d.gid, d.cls)]


def main():
    rates, career, seasons = json.loads((PROS / "boards/trade_par.json").read_text()), json.loads((PROS / "boards/adjacent.json").read_text()), tp.seasons()
    cur, board = pd.read_csv(study.K / "current/dynasty_title.csv"), pd.read_csv(study.K / "current/prospect_recent.csv")
    import nflweek
    B, _ = om.panel(nflweek.evidence_week(om.RAW, om.NOW), cur, expanded=True, prospects=board)
    ranks = pd.concat([pd.read_csv(study.HERE / "mfl_ranks.csv"), pd.read_csv(INPUTS / "orders.csv").rename(columns={"slot": "rank"})])
    out = {}
    for lg in ("sf", "1qb"):
        res = out[lg] = {}
        d, frames = forecasts(lg, rates[lg], seasons)
        d["f"], d["a"] = [p @ W for p in d.par], [p @ W for p in d.real]
        per = lambda g: round(g.f.sum() / g.a.sum(), 2)
        res["points_forecast_over_scored"] = dict(all=per(d), **{p: per(g) for p, g in d.groupby("pos")}, **{"2008-14": per(d[d.cls < 2015]), "2015-21": per(d[d.cls > 2014])})
        d = d[d.gid.notna()].reset_index(drop=True)
        d["got"] = returned_rows(lg, d, study.dollars(lg, dict(zip(d.gid, d.pos)), LATEST, CLASSES[0]))
        R, k = om.replay_points(lg), NFL[lg]
        z = pairs(d, R, k)
        own = {c: learn(z[z.cls != c]) for c in CLASSES}
        res["rookie_correction"], res["nfl_correction"] = learn(z), rates[lg]["live"][1]
        held = lambda c: rates[lg].get(str(c), rates[lg]["live"])
        today = lifetime(d, frames, lambda c: held(c)[0], lambda c: held(c)[1], career[lg])
        one = lifetime(d, frames, lambda c: k, lambda c: own[c], career[lg])
        t, up = d.assign(p=one).groupby("cls")[["got", "p"]].sum(), {}
        for c in CLASSES:       # the other classes' level, with this class out of their corrections as well
            rest = d[d.cls != c]
            less = {u: learn(z[~z.cls.isin([u, c])]) for u in CLASSES}
            up[c] = rest.got.sum() / lifetime(rest, frames, lambda u: k, lambda u: less[u], career[lg]).sum()
        price = {"today": today, "one rate": one, "level": one * d.cls.map(up)}
        res["level"] = round(float(t.got.sum() / t.p.sum()), 3)
        res["returned_per_dollar"] = {n: ratio(d, p) for n, p in price.items()}
        res["rmse"] = {n: round(float(((p - d.got) ** 2).mean() ** .5), 1) for n, p in price.items()}
        res["mean_price"] = {n: {**{"all": round(p.mean())}, **{q: round(p[g.index].mean()) for q, g in d.groupby("pos")}} for n, p in price.items()}

        # Veterans on the same yardstick: every player our method would have priced after 2013-20.
        rows = []
        v = B[B.g + B.prev >= 4]
        value = study.dollars(lg, v.drop_duplicates("player_id").set_index("player_id").pos.to_dict(), LATEST)
        disc = om.discounts(v, lg, k)
        for t0 in range(2013, 2021):
            o, frame = om.project(v, lg, t0, with_fifth=True)
            g = v[(v.t == t0) & (v.h == 1)].drop_duplicates("player_id")
            par = o.loc[g.player_id].values
            f = par * k
            f = f * (1 + g.pos.map(disc).values[:, None] * (1 - f / 2).clip(min=0))
            age, _ = om.extend_prices(lg, frame.loc[g.player_id].reset_index().assign(
                age=g.age.values + 1, pos=g.pos.values, par=par[:, -1], k=k, beta=g.pos.map(disc).values, live=f @ W))
            w = pd.DataFrame(dict(gid=g.player_id.values, cls=t0 + 1, pos=g.pos.values, p=37 * f @ W * np.asarray(age)))     # age-adjusted, as rookies are
            rows.append(w.assign(got=returned_rows(lg, w, value)))
        w = pd.concat(rows, ignore_index=True)
        res["veterans_returned_per_dollar"] = ratio(w, w.p)

        # Rookie drafts: follow each board with everyone still there. Count each changed choice once.
        at = ranks[ranks.league == lg].drop_duplicates(["cls", "gsis_id"]).set_index(["cls", "gsis_id"])["rank"]
        q = d[d.cls >= 2010].assign(rank=[at.get((c, g), np.nan) for c, g in zip(d.cls[d.cls >= 2010], d.gid[d.cls >= 2010])])
        base, res["draft_choices"] = picks(q, today, 1, 48), {}
        for n in ("one rate", "level"):
            new = picks(q, price[n], 1, 48)
            ch = pd.DataFrame(dict(c=base.cls, x=base["name"], y=new["name"], gain=new.got - base.got)).query("x != y").drop_duplicates(["c", "x", "y"])
            res["draft_choices"][n] = dict(changed=len(ch), better=int((ch.gain > 0).sum()), mean=round(ch.gain.mean()), median=round(ch.gain.median()),
                                           per_pick=[round(base.groupby("cls").got.mean().mean()), round(new.groupby("cls").got.mean().mean())])

        # Close trades, rookies against veterans within the larger of $37 or 25%. Five seasons of replayed dollars.
        gain = {}
        for c in range(2015, 2022):
            o = om.project(B[(B.g + B.prev >= 4) | (B.exp.between(0, 3) & (B.pick < 300))], lg, c - 1)
            g = B[(B.t == c - 1) & (B.h == 1) & B.player_id.isin(o.index)].drop_duplicates("player_id")
            f = o.loc[g.player_id].values * k
            vp = 37 * (f * (1 + g.pos.map(rates[lg]["live"][1]).values[:, None] * (1 - f / 2).clip(min=0))) @ W
            five = lambda who, first: 37 * np.column_stack([R.reindex(YEARS([who, [first + h] * len(who)])).fillna(0).values for h in range(5)]) @ W
            vy, r = five(g.player_id.values, c), d[d.cls == c]
            ry = five(r.gid.values, c)
            p0 = 37 * annual(r, *held(c)) @ W
            near, use = np.abs(p0[:, None] - vp[None]) <= np.maximum(37, .25 * p0[:, None]), p0 >= 20
            for n, p in {"one rate": 37 * annual(r, k, own[c]) @ W, "level": 37 * up[c] * annual(r, k, own[c]) @ W}.items():
                move = (np.sign(p[:, None] - vp[None]) - np.sign(p0[:, None] - vp[None])) / 2
                each = (move * (ry[:, None] - vy[None]) * near).sum(1) / np.maximum(1, near.sum(1))
                gain.setdefault(n, []).append(each[use].mean())
        res["close_trades"] = {n: dict(gain=round(float(np.mean(x)), 2), classes_up=int(sum(np.array(x) > 0)),
                                                 range=[round(float(b), 2) for b in np.percentile([np.mean(np.array(x)[RNG.integers(0, 7, 7)]) for _ in range(4000)], [2.5, 97.5])])
                               for n, x in gain.items()}
        print(lg, json.dumps(res, indent=1), flush=True)
    (HERE / "fourteen.json").write_text(json.dumps(out) + "\n")


if __name__ == "__main__":
    main()
