"""Put KTC's side of the position history on the same price as the Desk: score to the power 1.9.

The study's priced books stay outside Git, so this converts the published export with the community KTC archive.
For each month it measures how much the star premium moves each position's share on that board, then applies that
move to the published share. Where the repo holds KTC's full list for that date it is used directly. Otherwise players
the archive lacks take their price from the next full list within eight months, and missing pick tiers take the shape
of the nearest quoted ladder. Months with fewer direct quotes stay marked as estimated. Model shares, lifetime
settlement and the DynastyProcess audit are untouched. Super Dynasty's tight ends use KTC's TE+ setting in every month,
matching the 1.00 per catch the model side uses throughout.

usage: python3 -I fit/market/v2/star_premium.py SF_ARCHIVE.csv 1QB_ARCHIVE.csv
Archive: docs.google.com/spreadsheets/d/1n5aqip8iFCpltO8deiS7q9m3u_dFvKTZpwzfZXVTpgs (gid 991742784 SF, 699541356 1QB)
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
KTC = HERE.parents[1] / "ktc"
sys.path[:0] = [str(HERE.parents[2]), str(KTC)]
from fit.ktc.market_price import POWER  # noqa: E402
from market_names import canon  # noqa: E402

ROLES = ["QB", "RB", "WR", "TE", "PICK"]
ROUNDS = ["1st", "2nd", "3rd", "4th"]


def positions(players_file):
    known = [pd.read_csv(p)[["name", "pos"]] for p in [KTC / "current/ktc.csv", *sorted((KTC / "history").glob("**/*.csv"))]]
    known += [pd.read_csv(KTC / f"replay_title_odds_{lg}.csv")[["name", "pos"]] for lg in ("sf", "1qb")]
    if players_file:
        p = pd.read_csv(players_file, low_memory=False)
        p = p[p.last_season >= 2018]
        known.append(p[["display_name", "position"]].set_axis(["name", "pos"], axis=1))
    a = pd.concat(known)
    a = a[a.pos.isin(ROLES[:4])]
    return a.assign(key=a.name.map(canon)).drop_duplicates("key").set_index("key").pos


def ladder(quotes, draft):
    names = [f"{draft} {t} {r}" for r in ROUNDS for t in ("Early", "Mid", "Late") for _ in range(4)]
    v = quotes.reindex(names)
    return v.to_numpy(float) if v.notna().all() else None


def te_plus(p):
    """KTC's TE+ price from its base list (compare_ktc.tep_value). KTC ranks three drafts' tiers. This board holds one."""
    tiers = p.price[p.pos == "PICK"].unique()
    rank = p.price.map(lambda v: 1 + (p.price[p.pos != "PICK"] > v).sum() + 3 * (tiers > v).sum())
    return p.price.where(p.pos != "TE", (1.1 * p.price + rank / 500 * 250 + 50).clip(upper=9998))


def shares(frame, power):
    x = (frame.price**power).groupby(frame.pos).sum().reindex(ROLES, fill_value=0)
    return x / x.sum()


def full_lists(lg):
    """KTC's complete lists kept in this repo, by date."""
    out = {}
    for path in [*sorted((KTC / "history").glob("**/*.csv")), KTC / "current/ktc.csv"]:
        d = pd.read_csv(path)
        d = d.assign(price=d["sf" if lg == "sf" else "oneqb"], key=d.name.map(canon))
        out[pd.Timestamp(d.scraped.iloc[0]).tz_convert(None).normalize()] = d[d.price > 0]
    return out


def board(row, date, full, size, pos, picks, pick_share):
    if date in full:
        d = full[date]
        p = d[d.pos.isin(ROLES[:4])][["price", "pos"]]
    else:
        p = row[~row.index.str.match(r"^\d{4} ")]
        p = pd.DataFrame({"price": p.to_numpy(), "key": [canon(n) for n in p.index]})
        p["pos"] = p.key.map(pos)
        p = p.dropna()
        later = [t for t in full if date < t <= date + pd.DateOffset(months=8)]
        if later:
            d = full[min(later)]
            p = pd.concat([p, d[d.pos.isin(ROLES[:4]) & ~d.key.isin(p.key)][["price", "pos"]]])
    p = p.sort_values("price", ascending=False).head(size)[["price", "pos"]]
    # Shape only. The study's own pick share sets the level.
    picks = picks * (p.price.sum() * pick_share / (1 - pick_share) / picks.sum())
    return pd.concat([p, pd.DataFrame({"price": picks, "pos": "PICK"})], ignore_index=True), len(p)


def convert(doc, archive, pos):
    a = archive[archive.index.notna()]
    a = a[~a.index.duplicated(keep="last")].apply(pd.to_numeric, errors="coerce")
    full = full_lists(doc["format"])
    months = [m for m in doc["months"] if m["ktc"]]
    ladders, rows = {}, {}
    for t, d in full.items():
        v = ladder(d.set_index("name").price, t.year + 1 if t.month > 4 else t.year)
        if v is not None:
            ladders[t] = v
    for m in months:
        r = a.loc[m["ktcDate"]].dropna()
        rows[m["month"]] = r = r[r > 0]
        v = ladder(r, m["draft"])
        if v is not None:
            ladders.setdefault(pd.Timestamp(m["ktcDate"]), v)
    check = []
    for m in months:
        k, date = m["ktc"], pd.Timestamp(m["ktcDate"])
        raw = pd.Series(k["share"]) / 100
        sf = doc["format"] == "sf"
        near = min(ladders, key=lambda t: abs(t - date))
        b, n = board(rows[m["month"]], date, full, doc["players"], pos, ladders[near], raw.PICK)
        priced = b.assign(price=te_plus(b)) if sf else b
        new = raw * shares(priced, POWER) / shares(b, 1)
        new = (100 * new / new.sum()).round(3)
        check.append((m["month"], n, str(near.date()), (100 * (shares(b, 1) - raw)).round(1).to_dict(), new.to_dict()))
        k["share"] = new.to_dict()
        k["players"] = (100 * new[ROLES[:4]] / new[ROLES[:4]].sum()).round(3).to_dict()
        if sf and k["ratio"].get("TE6"):
            te = b[b.pos == "TE"].price.nlargest(6).index[-1]
            k["ratio"]["TE6"] *= priced.price.loc[te] / b.price.loc[te]
        k["ratio"] = {p: round(v**POWER, 3) for p, v in k["ratio"].items()}
    market = pd.Series(months[-1]["ktc"]["share"])
    for table in (doc["today"][f"ktc-{doc['players']}"], doc["published"]):
        for g in table.values():
            gap = (pd.Series(g["share"]) - market) / 100 * g["total"] / 12
            g["perTeam"] = gap.round(1).to_dict()
            # These splits and ranges came from raw scores.
            for old in ("sameCurve", "top12", "depth", "composition95"):
                g.pop(old, None)
    doc["today"] = {f"ktc-{doc['players']}": doc["today"][f"ktc-{doc['players']}"]}
    doc["ktcPower"] = POWER
    doc["ktcTE"] = "TE+" if doc["format"] == "sf" else "off"
    return check


if __name__ == "__main__":
    pos = positions(sys.argv[3] if len(sys.argv) > 3 else None)
    for lg, path in zip(("sf", "1qb"), sys.argv[1:3]):
        target = HERE / f"positional-{lg}.json"
        doc = json.loads(target.read_text())
        if "ktcPower" in doc:
            raise SystemExit(f"{target.name} is already converted")
        check = convert(doc, pd.read_csv(path, index_col="Date", low_memory=False), pos)
        for c in check[:: max(1, len(check) // 9)] + check[-1:]:
            print(lg, *c)
        target.write_text(json.dumps(doc, allow_nan=False, indent=1) + "\n")
