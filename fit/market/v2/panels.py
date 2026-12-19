"""v2 opening books. No payout or future linkage is used to match players."""

import itertools
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
FIT = HERE.parents[1]
ROLES = ["QB", "RB", "WR", "TE"]


def unique(ids, key):
    a = ids[[key, "gsis_id"]].dropna().drop_duplicates()
    return a[~a.duplicated(key, keep=False)].set_index(key).gsis_id


def alias(name):
    return re.sub(
        "[^a-z]",
        "",
        re.sub(
            r" (jr|ii|iii|sr|iv|v)$", "", str(name).lower().replace(".", "").strip()
        ),
    )


def last_board(run, ids, lg):
    # Last closing observation only, from the archived August release.
    a = pd.read_csv(run / "dp2026.csv")
    a = a[a.pos.isin(ROLES)].copy()
    assert set(a.scrape_date) == {"2026-08-28"}
    a["price"] = a["value_2qb" if lg == "sf" else "value_1qb"]
    a = a[a.price > 0].copy()
    fp = a.fp_id.map(unique(ids, "fantasypros_id"))
    alt = (a.player.map(alias) + a.pos).map(
        unique(ids.assign(n=ids.name.map(alias) + ids.position), "n")
    )
    a["id"] = fp.fillna(alt)
    a["ok"] = (
        a.id.notna()
        & (fp.isna() | alt.isna() | fp.eq(alt))
        & ~a.id.duplicated(keep=False)
    )
    return a.assign(date=pd.Timestamp("2026-08-28"))


def board(data, y, m):
    d = data[(data.date.dt.month == m) & (data.date.dt.year == y)]
    dt = d.date.max()
    assert dt.day >= 21
    a = d[d.date == dt].sort_values(["price", "id"], ascending=[False, True])
    linked = a.head(180).ok.sum()
    assert linked >= 171
    a = a.loc[a.ok].copy().set_index("id")
    assert a.index.is_unique and len(a) >= 180
    a["q"] = a.price / a.price.iloc[:180].sum()
    return a, {
        "year": y,
        "month": m,
        "date": str(dt.date()),
        "linked": int(linked),
        "quoted": len(a),
    }


def markets(run, ids, lg):
    d = pd.read_parquet(run / f"published-{lg}.parquet")
    d = d[(d.kind == "published") & d.use & ~d.pick & (d.price > 0)]
    aug, may, log = {}, {}, []
    for y in range(2019 if lg == "1qb" else 2021, 2026):
        for m, out in [(5, may), (8, aug)]:
            out[y], rec = board(d, y, m)
            log.append(rec)
    aug[2026], rec = board(last_board(run, ids, lg), 2026, 8)
    log.append(rec)
    return aug, may, d[d.ok], log


def signals(aug, may, model, y):
    a = aug.head(180).copy()
    assert (a.start == y).all()
    # Use exact September 1 age when available (leap years affect floor(days/365.25)).
    assert a.age.notna().all()
    a["agegap"] = a.age - a.groupby("pos").age.transform("median")
    h = a.loc[a.entry < y].join(
        model[model.t == y - 1].set_index("player_id")[["total", "first"]],
        how="inner",
        validate="1:1",
    )
    h["score"] = h.price.rank(ascending=False) - h.total.rank(ascending=False)
    h = h.sort_index().sort_values("score", kind="stable")
    h["bin"] = np.arange(len(h)) * 10 // len(h) + 1
    z = a.join(may.iloc[:180][["price"]].rename(columns={"price": "may"}), how="inner")
    delta = np.log(z.price / z.may)
    z["score"] = delta.median() - delta
    return {
        "H1": h,
        "H2": z,
        "H3": a.assign(score=a.agegap),
        "annual": h.assign(score=h["first"]),
    }


def orient(d, i, j):
    u, v = d.loc[i], d.loc[j]
    if u.score == v.score:
        return None
    if u.score < v.score:
        i, j, u, v = j, i, v, u
    return {
        "a": i,
        "b": j,
        "ma": u.q,
        "mb": v.q,
        "da": u.get("bin"),
        "db": v.get("bin"),
        "spread": u.score - v.score,
    }


def pairs(d, ratio):
    d = d.rename_axis("id").sort_values(["price", "id"], ascending=[False, True])
    j = 0
    while j + 1 < len(d):
        if d.price.iloc[j] > ratio * d.price.iloc[j + 1]:
            j += 1
            continue
        row = orient(d, *d.index[j : j + 2])
        if row:
            yield row
        j += 2


def trades(ids):
    """Read fully cached regular seasons only. Never return manager or league keys."""
    sys.path.insert(0, str(FIT / "active"))
    from collect import cached, fmt, regular, root
    from discover import candidate, recall

    lookup = unique(ids, "sleeper_id")
    d = recall("discovery")
    counts = Counter()
    seen = set()
    rows = []
    clusters = {}
    for i, a in d.items():
        y = int(a["season"])
        if not 2020 <= y <= 2025 or not candidate(a):
            continue
        tx = [cached(f"league/{i}/transactions/{w}") for w in range(1, regular(y) + 1)]
        if not all(isinstance(t, list) for t in tx):
            continue
        lg = fmt(a)
        prefix = (lg, y)
        counts[*prefix, "complete"] += 1
        sc = a["scoring_settings"]
        te = sum(sc.get(k, 0) or 0 for k in ["rec", "bonus_rec_te", "rec_te"])
        r = root(i, d)
        cid = clusters.setdefault(r, len(clusters))
        for week in tx:
            for t in week:
                if (
                    t.get("type") != "trade"
                    or t.get("status") != "complete"
                    or not t.get("created")
                    or t["transaction_id"] in seen
                ):
                    continue
                seen.add(t["transaction_id"])
                counts[*prefix, "all"] += 1
                adds = t.get("adds") or {}
                if (
                    t.get("draft_picks")
                    or t.get("waiver_budget")
                    or len(t["roster_ids"]) != 2
                    or sorted(Counter(adds.values()).values()) != [1, 1]
                ):
                    continue
                counts[*prefix, "pure"] += 1
                stamp = pd.to_datetime(
                    int(t.get("status_updated") or t["created"]), unit="ms"
                )
                if stamp.year != y or not 9 <= stamp.month <= 11:
                    continue
                counts[*prefix, "dated"] += 1
                p, q = [lookup.get(int(k)) if k.isdigit() else None for k in adds]
                if not p or not q or p == q:
                    continue
                counts[*prefix, "linked"] += 1
                rows.append(
                    {
                        "year": y,
                        "lg": lg,
                        "root": cid,
                        "date": stamp,
                        "p": p,
                        "q": q,
                        "te": te,
                    }
                )
    return pd.DataFrame(rows), pd.Series(counts).unstack().fillna(0).astype(
        int
    ).rename_axis(index=["lg", "year"]).reset_index()


def publication_times(cache):
    # Match the first blob retained for each day by the historical DP archive.
    lines = subprocess.check_output(
        [
            "git",
            "-C",
            str(cache / "dp"),
            "log",
            "ef55ad9e0b600f51be1846cbe7e98ac5d287aca3",
            "--before=2026-01-01",
            "--no-renames",
            "--format=%cs %ct",
            "--",
            "files/values.csv",
        ],
        text=True,
    )
    times = {}
    for line in lines.splitlines():
        day, stamp = line.split()
        times.setdefault(pd.Timestamp(day), pd.to_datetime(int(stamp), unit="s"))
    return times


def dated_trades(exchanges, dp, lg, times):
    by_date = {times[k]: v.set_index("id") for k, v in dp.groupby("date")}
    records = []
    for tx in exchanges[exchanges.lg == lg].itertuples():
        ts = max((k for k in by_date if k < tx.date), default=None)
        if ts is None or tx.date - ts > pd.Timedelta(days=21):
            continue
        b = by_date[ts]
        if tx.p not in b.index or tx.q not in b.index:
            continue
        z = b.loc[[tx.p, tx.q]]
        if z.pos.eq("TE").any() and not np.isclose(tx.te, 1 if lg == "sf" else 0.5):
            continue
        q = z.price / b.price.nlargest(180).sum()
        records.append(
            {
                "year": tx.year,
                "root": tx.root,
                "date": tx.date,
                "p": tx.p,
                "q": tx.q,
                "ratio": q.max() / q.min(),
                "for_p": q.iloc[1],
                "for_q": q.iloc[0],
            }
        )
    return pd.DataFrame(records).sort_values("date")


def actual(d, ex, y):
    later = ex[ex.year == y + 1]
    for tx in ex[ex.year == y].itertuples():
        if tx.p not in d.index or tx.q not in d.index:
            continue
        row = orient(d, tx.p, tx.q)
        if not row:
            continue
        # Earliest pair of distinct repeat exchanges. Do not count the same swap twice.
        repeat = np.nan
        u, v = row["a"], row["b"]
        xs = later[(later.p == u) | (later.q == u)]
        ys = later[(later.p == v) | (later.q == v)]
        for x in xs.itertuples():
            other = ys[ys.index != x.Index]
            if not other.empty:
                z = next(other.itertuples())
                repeat = (
                    100
                    * (
                        (x.for_p if x.p == u else x.for_q)
                        - (z.for_p if z.p == v else z.for_q)
                    )
                    / row["mb"]
                    - 3
                )
                break
        yield dict(**row, ratio=tx.ratio, root=tx.root, repeat=repeat)


def check_current(suffix):
    loc = FIT / "ktc/current"
    cur = pd.read_csv(loc / f"ktc_vs_dynasty_title{suffix}.csv")
    f = pd.read_csv(loc / f"dynasty_title{suffix}.csv")
    t = [f"t{i}" for i in range(2027, 2032)]
    f = f[f.method == "one"].set_index("player_id")
    a = cur[cur.method == "one"].set_index("player_id")
    assert a.index.is_unique
    np.testing.assert_allclose(
        a[t], f.loc[a.index, t] * 1.08 ** -np.arange(5), atol=1e-8
    )
    np.testing.assert_allclose(a[t].sum(axis=1), a.title5, atol=1e-8)
    # Published KTC raw minus fair is the opposite buy direction.
    np.testing.assert_allclose(a.ktc - a.fair, a.gap, atol=1e-8)
    key = "1qb" if suffix else "sf"
    desk = json.loads((loc / f"desk/trades-{key}.json").read_text())
    assert (desk["week"], desk["haircut"], desk["discount"]) == (14, 0.03, 0.08)
    offers = desk["comparisons"]
    for r in offers:
        assert r["floor"] == np.floor(0.97 * r["give"] + 0.5)
    assert all(v["gaps"][0] >= w["gaps"][0] for v, w in itertools.pairwise(offers))
    return len(a), len(offers)


def cohort():
    cache = Path(os.environ["MARKETS"])
    run = Path(os.environ["D"]) / "run"
    ids = pd.read_csv(run / "ids.csv", low_memory=False)
    model = pd.concat([pd.read_parquet(run / f"model-{p}.parquet") for p in ROLES])
    dates = pd.to_datetime(
        pd.read_parquet(
            Path(os.environ["RAW"]) / "players.parquet",
            columns=["gsis_id", "birth_date"],
        )
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
        .birth_date,
        errors="coerce",
    )
    dates_ktc = [
        pd.Timestamp(x.stem.split("_")[-1])
        for x in (cache / "ktc").glob("ktc_values_*.json")
    ]
    years_ktc = {t.year for t in dates_ktc if t.month == 8 and t.day >= 21}
    if any(y + 1 in years_ktc for y in years_ktc):
        raise RuntimeError("Paired KTC coverage changed. Re-evaluate the venue check.")
    print("Full SF captures, eligible August years", len(dates_ktc), len(years_ktc))
    times = publication_times(cache)
    tx, census = trades(ids)
    for lg in ["sf", "1qb"]:
        print(lg, "archive check", check_current("" if lg == "sf" else "_1qb"))
        aug, may, d, log = markets(run, ids, lg)
        for r in log:
            if r["year"] != 2026:
                assert times[pd.Timestamp(r["date"])].date().isoformat() == r["date"]
            if r["month"] == 8 and r["year"] < 2026:
                a = aug[r["year"]].iloc[:180]
                r["nonrookies"] = int(sum(a.entry < r["year"]))
        c = census[census.lg == lg].copy()
        ex = dated_trades(tx, d, lg, times)
        c["prior_board_and_te"] = (
            c.year.map(ex.groupby("year").size()).fillna(0).astype(int)
        )
        for y in may:
            dob = dates.reindex(aug[y].index)
            aug[y]["age"] = (
                y
                - dob.dt.year
                - (
                    (dob.dt.month > 9) | ((dob.dt.month == 9) & (dob.dt.day > 1))
                ).astype(int)
            )
        rows = []
        for y in may:
            for h, panel in signals(aug[y], may[y], model[model.lg == lg], y).items():
                enroll = {"year": y, "h": h, "eligible": len(panel)}
                for kind, cap in [("main", 1.05), ("tight", 1.025)]:
                    rows.extend(
                        dict(**enroll, book=kind, **r) for r in pairs(panel, cap)
                    )
                if h != "annual":
                    for trade in actual(panel, ex, y):
                        rows.append(dict(**enroll, book="wide", **trade))
                        if trade["ratio"] <= 1.05:
                            rows.append(dict(**enroll, book="execution", **trade))
                            if trade["ratio"] <= 1.025:
                                rows.append(dict(**enroll, book="strict", **trade))
        yield (
            lg,
            aug,
            pd.DataFrame(rows),
            pd.DataFrame(log),
            c,
        )


if __name__ == "__main__":
    for lg, aug, df, log, c in cohort():
        print(c.to_string(index=False), log.linked.min())
        print(df.groupby(["book", "h"]).size())
