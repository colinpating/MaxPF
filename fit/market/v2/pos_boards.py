"""Dated, roster-sized positional books. Raw rows stay outside Git."""

import io
import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from panels import alias, publication_times
from releases import ARCH, POS, B
from trade_boards import DRAFT_END, T, after_draft, calendar, checkpoint, rights

DRAFT_END[2019] = "04-28"
NOW = pd.Timestamp("2026-12-18 12:16")
ROLES = [*POS, "PICK"]
SIZE = {"sf": 300, "1qb": 288}
R = Path(os.environ["R"])
LIVE = Path(__file__).resolve().parents[2] / "ktc/current"
PICKS = [f"slot{i}" for i in range(1, 49)]
SUFFIX = {"sf": "", "1qb": "_1qb"}


def live(lg):
    return pd.read_csv(LIVE / f"dynasty_title{SUFFIX[lg]}.csv")


def current(lg, other, a):
    ids = live(lg)
    k = pd.concat(
        [
            ids.rename(columns={"player_id": "id"})[["name", "id", "pos"]],
            other[["name", "id", "pos"]],
        ]
    ).dropna()
    k = k.assign(key=k.name.map(alias) + k.pos).drop_duplicates("key").set_index("key")
    a["id"] = (
        a.name.replace(
            {"Chigoziem Okonkwo": "Chig Okonkwo", "Kenneth Gainwell": "Kenny Gainwell"}
        ).map(alias)
        + a.pos
    ).map(k.id)
    a["pick"] = a.pos.eq("PICK")
    a["entry"] = np.nan
    a["price"] = a["sf" if lg == "sf" else "oneqb"]
    return a.assign(date=pd.Timestamp(a.scraped.iloc[0]).tz_convert(None), kind="full")


def load(lg):
    d = pd.read_parquet(ARCH / f"published-{lg}.parquet")
    d["date"] = d.date.map(publication_times(B))
    assert d.date.notna().all()
    d = pd.concat([d, pd.read_parquet(R / f"current-{lg}.parquet")], ignore_index=True)
    c = pd.concat(
        [
            pd.read_parquet(B / f"KTC-{lg}.parquet"),
            pd.read_parquet(R / f"ktc-{lg}.parquet"),
        ],
        ignore_index=True,
    )
    # Frozen set of real, two-format Desk refreshes. Only use an actual
    # month-end board in place of the end-of-day panel on that same day.
    archive = []
    for h in [
        "28c61f8",
        "610a09a",
        "9e00bc0",
        "09c5c2d",
        "dc66010",
        "f28365e",
        "ab65d4d",
        "5b1cbe1",
    ]:
        a = pd.read_csv(
            io.BytesIO(
                subprocess.check_output(
                    ["git", "show", h + ":fit/ktc/current/ktc.csv"], cwd=LIVE
                )
            )
        )
        date = pd.Timestamp(a.scraped.iloc[0]).tz_convert(None)
        archive.append(current(lg, d[d.date == d.date[d.date <= date].max()], a))
    today = pd.concat(archive, ignore_index=True)
    assert today.date.max() == NOW
    return d, c[c.kind.eq("daily")], c[c.kind.eq("capture")], today


def player_book(d, year):
    q = d[
        ~d.pick
        & (d.price > 0)
        & d.pos.isin(POS)
        & (d.name != "Player Name")
        & (d.entry.isna() | (d.entry < year))
    ].copy()
    q["id"] = q.id.fillna("unlinked" + q.name + q.pos)
    q = q.sort_values(["price", "id"], ascending=[False, True]).drop_duplicates("id")
    return q.set_index("id")[["pos", "price"]]


def slots(d, year):
    a = d[d.pick & (d.price > 0)]
    quotes = rights(a)
    for n, v in zip(a.name, a.price):
        m = re.fullmatch(r"(\d{4}) Pick (\d+)", n)
        if m:
            y, s = map(int, m.groups())
            quotes[y, (s - 1) // 12 + 1, (s - 1) % 12 + 1] = v
    v = []
    for i in range(48):
        key = year, i // 12 + 1
        v.append(
            next(
                (
                    quotes[(*key, x)]
                    for x in (i % 12 + 1, ["Early", "Mid", "Late"][i % 12 // 4], "")
                    if (*key, x) in quotes
                ),
                np.nan,
            )
        )
    return pd.Series(v, index=PICKS, dtype=float)


def bridge(q, d):
    # Equal percentiles among the SAME shared names, without using later prices.
    ids = q.index.intersection(d.index)
    if len(ids) < 70:
        return None
    x = np.sort(d.loc[ids, "price"])
    y = np.sort(q.loc[ids, "price"])
    points = np.unique(x)
    dest = np.interp(
        (np.searchsorted(x, points) + np.searchsorted(x, points, "right") - 1) / 2,
        np.arange(len(y)),
        y,
    )
    return lambda v: np.interp(v, points, dest)


def basket(q, p, n, dp=None, ps=None):
    original = q.index
    direct = p.notna()
    if dp is not None:
        fn = bridge(q, dp)
        if fn is None:
            return None
        fill = dp[~dp.index.isin(q.index)].copy()
        fill["price"] = fn(fill.price)
        q = pd.concat([q, fill])
        p = p.fillna(pd.Series(fn(ps), index=ps.index))
    if len(q) < n or p.isna().any():
        return None
    q = q.sort_values("price", ascending=False, kind="stable").head(n).copy()
    q["direct"] = q.index.isin(original)
    return pd.concat([q, pd.DataFrame({"price": p, "pos": "PICK", "direct": direct})])


def shares(d, col="price", roles=ROLES):
    x = d.groupby("pos")[col].sum().reindex(roles, fill_value=0)
    assert np.isfinite(x).all() and x.sum() > 0
    return (100 * x / x.sum()).round(3).to_dict()


def ratio(q):
    def cost(k, r):
        z = q.loc[q.pos.eq(k), "price"].nlargest(r)
        return z.min() if len(z) == r else np.nan

    denom = cost("WR", 12)
    return {
        f"{p}{n}": round(float(cost(p, n) / denom), 3)
        for p, n in zip(POS, [12, 12, 24, 6])
        if np.isfinite(cost(p, n) / denom)
    }


def bookinfo(q):
    if q is None:
        return None
    p = q[q.pos != "PICK"]
    return {
        "share": shares(q),
        "players": shares(p, roles=POS),
        "ratio": ratio(p),
        "direct": int(p.direct.sum()),
        "pickDirect": int(q.loc[q.pos.eq("PICK"), "direct"].sum()),
        "priceCoverage": round(100 * q.loc[q.direct, "price"].sum() / q.price.sum(), 1),
    }


def audit(daily, dp, full, lg):
    errors = []
    for day, d in full.groupby("date"):
        # Only information available before this full board. Never feed captures
        # into the missing-player estimator that they validate.
        date = dp.date[dp.date <= day].max()
        a = dp[dp.date == date]
        k = daily[daily.date == day.normalize()]
        year = day.year + int(after_draft(day, day.year))
        truth = player_book(d, year)
        if len(truth) < SIZE[lg] or k.empty:
            continue
        raw = player_book(k, year)
        oth = player_book(a, year)
        fn = bridge(raw, oth)
        if fn is None:
            continue
        fill = oth[~oth.index.isin(raw.index)].copy()
        fill["price"] = fn(fill.price)
        check = basket(raw, slots(k, year), SIZE[lg], oth, slots(a, year))
        benchmark = basket(truth, slots(d, year), SIZE[lg])
        pick_error = (
            shares(check)["PICK"] - shares(benchmark)["PICK"]
            if check is not None and benchmark is not None
            else None
        )
        for method, q in [
            ("raw", raw),
            ("repaired", pd.concat([raw, fill])),
            ("dp", oth),
        ]:
            cmp = q.nlargest(SIZE[lg], "price")
            base = truth.nlargest(SIZE[lg], "price")
            dif = np.array(list(shares(cmp, roles=POS).values())) - list(
                shares(base, roles=POS).values()
            )
            errors.append([day, method, *dif, pick_error])
    return pd.DataFrame(errors, columns=["stamp", "source", *POS, "pickError"])


def panel(lg):
    dp, k, full, today = load(lg)
    dates = calendar()
    audit_df = audit(k, dp, full, lg)
    audit_df.to_csv(T / f"audit-{lg}.csv", index=False)
    audit(k, dp, today, lg).to_csv(T / f"recent-{lg}.csv", index=False)
    snaps = []
    for day, g in full.groupby("date"):
        yr = day.year + int(after_draft(day, day.year))
        truth = player_book(g, yr)
        p = slots(g, yr)
        info = bookinfo(basket(truth, p, SIZE[lg]))
        snaps.append(
            {
                "date": str(day.date()),
                "players": shares(truth.head(SIZE[lg]), roles=POS),
                "ratio": ratio(truth),
                "share": info["share"] if info else None,
            }
        )
    (T / f"captures-{lg}.json").write_text(json.dumps(snaps, allow_nan=False))
    rows = []
    books = []
    size = SIZE[lg]
    last_curve = {}
    for m in pd.period_range("2019-02", NOW, freq="M"):
        stamp = min(m.end_time, NOW)
        y = stamp.year
        year = y + int(after_draft(stamp, y))
        dt = dp.date[dp.date <= stamp].max()
        kd = k.date[k.date <= stamp].max()
        d = dp[dp.date == dt]
        q = k[k.date == kd]
        captured = stamp.normalize() in set(today.date.dt.normalize())
        if captured:
            q = today[today.date.dt.normalize() == stamp.normalize()]
            kd = q.date.iloc[0]
        if (stamp - dt).days > 90:
            d = d.iloc[:0]
        stale = (stamp - dt).days > 45
        a = player_book(d, year)
        b = player_book(q, year)
        ps, p = slots(d, year), slots(q, year)
        if y == 2019 and stamp < dates[0][2019]:
            start, t, w, offset = 2019, 2018, 16, 0
        else:
            start, t, w, offset = checkpoint(stamp, *dates)
        close = 16 if t <= 2020 else 17
        cut = min(w, 14) if t == 2026 else w
        assert not offset and cut <= (14 if t == 2026 else close) and start == t + 1
        native = lg == "1qb" or dt >= pd.Timestamp("2020-10-16")
        row = {
            "month": str(m),
            "dpDate": str(dt.date()) if not stale and native else None,
            "ktcDate": str(kd.date()) if not q.empty else None,
            "draft": year,
            "first": start,
            "base": t,
            "week": cut,
        }
        # DP periodically replaces a steep rookie ladder with a flat one.
        # Keep DP as quoted. Don't import this break into unobserved KTC picks.
        flat = bool(ps.iloc[36] > 0.05 * ps.iloc[0])
        if not flat and ps.notna().all():
            last_curve[year] = dt, ps
        row["flatDP"] = flat
        proxy_slots = ps
        if flat and p.isna().any() and year in last_curve:
            prior, candidate = last_curve[year]
            if pd.Timedelta(0) < stamp - prior <= pd.Timedelta(days=45):
                proxy_slots = candidate
                row["pickBridgeDate"] = str(prior.date())
                row["unadjustedKTC"] = shares(basket(b, p, size, a, ps))
        if len(b) and b.pos.nunique() == 4:
            row["panel"] = {
                "n": len(b),
                "players": shares(b.head(size), roles=POS),
                "ratio": ratio(b),
            }
        for count in [size, size + 24, size - 60] if stamp == NOW else [size]:
            for label in ["dp", "ktc"]:
                if label == "dp":
                    book = basket(a, ps, count) if native and not stale else None
                elif captured:
                    book = basket(b, p, count)
                elif b.pos.nunique() == 4:
                    book = basket(b, p, count, a, proxy_slots)
                else:
                    book = None
                if count == size:
                    row[label] = bookinfo(book)
                if book is None:
                    continue
                if label == "ktc":
                    row["proxy"] = not native
                    row["bridgeAge"] = (stamp - dt).days if not captured else 0
                books.append(
                    book.rename_axis("id")
                    .reset_index()
                    .assign(month=str(m), board=label, n=count)
                )
        rows.append(row)
    pd.concat(books).to_parquet(T / f"books-{lg}.parquet", index=False)
    (T / f"months-{lg}.json").write_text(json.dumps(rows, allow_nan=False))
    print(
        lg,
        len(rows),
        [
            r["month"]
            for r in rows
            if (r["dp"] is None and (lg != "sf" or r["month"] >= "2020-10"))
        ],
        [r["month"] for r in rows if r["ktc"] is None and r["month"] >= "2020-04"],
    )
    print(rows[-1])
    if len(audit_df):
        print(audit_df.groupby("source")[list(POS)].agg(lambda x: x.abs().mean()))


if __name__ == "__main__":
    for fmt in SIZE:
        panel(fmt)
