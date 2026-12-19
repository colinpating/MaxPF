"""Build point-in-time player and draft-right panels. Write only aggregate coverage."""

import io
import os
from pathlib import Path

import pandas as pd

from panels import FIT, ROLES, alias, last_board, unique
from releases import blob

RUN = Path(os.environ["D"]) / "run"
RAW = Path(os.environ["RAW"])
APRIL = "62eae34de5d68948db55bc40dcf802049148adf4"


def april(ids, lg):
    a = pd.read_csv(io.BytesIO(blob(APRIL + ":files/values.csv")))
    assert set(a.scrape_date) == {"2026-04-30"}
    a = a[a.pos.isin(ROLES)].copy()
    a["price"] = a["value_2qb" if lg == "sf" else "value_1qb"]
    fp = a.fp_id.map(unique(ids, "fantasypros_id"))
    names = (a.player.map(alias) + a.pos).map(
        unique(ids.assign(n=ids.name.map(alias) + ids.position), "n")
    )
    a["id"] = fp.fillna(names)
    a["ok"] = (
        a.id.notna()
        & (fp.isna() | names.isna() | fp.eq(names))
        & ~a.id.duplicated(keep=False)
    )
    return a.assign(date=pd.Timestamp("2026-04-30"))


def select(raw, y, m):
    d = raw[
        (raw.date.dt.year == y) & (raw.date.dt.month == m) & (raw.date.dt.day >= 21)
    ]
    return d[d.date == d.date.max()]


def prices(raw, year, month, meta):
    a = raw[(raw.price > 0) & ~raw.pick].copy()
    a["entry"] = a.entry.fillna(a.id.map(meta.entry_year))
    a = a[a.entry.isna() | (a.entry < year + (month != 4))]
    a = a.sort_values(["price", "id"], ascending=[False, True])
    linked = a.head(180).ok.sum()
    assert linked >= 171, (year, month, linked)
    a = a[a.ok & a.entry.notna()].copy().set_index("id")
    assert a.index.is_unique and len(a) >= 180
    a["q"] = a.price / a.price.head(180).sum()
    a["rank0"] = a.price.rank(ascending=False)
    return a, linked


def picks(raw, month, yr, rookies, players):
    q = raw.loc[raw.pick & raw.name.str.startswith(str(yr))].set_index("name").price
    assert q.index.is_unique
    for slot, pid in enumerate(rookies, 1):
        r = 1 + (slot - 1) // 12
        if month == 4:
            name = (
                f"{yr} Pick {slot}"
                if yr == 2019
                else f"{yr} Pick {r}.{(slot - 1) % 12 + 1:02d}"
            )
        else:
            band = ["Early", "Mid", "Late"][((slot - 1) % 12) // 4]
            name = f"{yr} {band} " + ("1st" if r == 1 else "2nd")
        val = q[name]
        yield {
            "id": pid,
            "pos": "PICK",
            "rnd": r,
            "weight": 0.25 if month == 11 else 1.0,
            "price": val,
            "q": val / players.price.head(180).sum(),
            "rank0": 1
            + (players.price > val).sum()
            + 0.5 * (players.price == val).sum(),
        }


def nfl_outcomes(lg, yr):
    def cash(f):
        d = pd.read_csv(f)
        d = d[d.season == yr]
        assert d.pid.is_unique
        return d.set_index("pid").cash

    side = "correct" if lg == "sf" else "clean"
    a = cash(FIT / f"ktc/replay_payout_{lg}.csv")
    b = cash(Path(os.environ["REDRAW"]) / side / f"{lg}_54000.csv")
    g = pd.read_parquet(
        RAW / f"stats_player_week_{yr}.parquet",
        columns=["player_id", "season_type", "week"],
    )
    active = g[(g.season_type == "REG") & g.week.le(17 if yr >= 2021 else 16)]
    return a, b, set(active.player_id)


def panel(lg):
    ids = pd.read_csv(RUN / "ids.csv", low_memory=False)
    meta = (
        pd.read_parquet(RAW / "players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    meta["entry_year"] = meta.draft_year.fillna(meta.rookie_season)
    raw = pd.read_parquet(RUN / f"published-{lg}.parquet")
    final = pd.concat([last_board(RUN, ids, lg), april(ids, lg)]).assign(pick=False)
    raw = pd.concat([raw, final], ignore_index=True)
    ml = []
    for pos in ROLES:
        z = pd.read_parquet(RUN / f"model-{pos}.parquet")
        # Keep the archived v2 snapshot intact when both builds are available.
        if "second" not in z:
            old = z
            z = pd.read_parquet(RUN.parent / f"arch/run/model-{pos}.parquet")
            pd.testing.assert_frame_equal(
                z.drop(columns="second"), old, check_exact=False
            )
        ml.append(z)
    model = pd.concat(ml)
    model = model[model.lg == lg]
    rec = []
    panels = []
    for yr in range(2021 if lg == "sf" else 2019, 2026):
        a, b, active = nfl_outcomes(lg, yr)
        first = raw[
            (raw.date.dt.year == yr)
            & raw.date.dt.month.between(6, 8)
            & raw.entry.eq(yr)
            & raw.ok
            & ~raw.pick
        ]
        day = first.groupby("date").size().loc[lambda x: x >= 24].index.min()
        rookies = (
            first[first.date == day]
            .sort_values(["price", "id"], ascending=[False, True])
            .head(24)
            .id
        )
        assert len(rookies) == 24 and rookies.is_unique
        for m in [4, 8, 11]:
            year = yr - int(m == 11)
            t = year - 1
            op = select(raw, year, m)
            if op.empty:
                continue
            end = select(raw, year + 1, m)
            p, n = prices(op, year, m, meta)
            q, n1 = prices(end, year + 1, m, meta)
            cohort = p.head(180)
            ck = "second" if m == 11 else "first"
            assert yr == t + (2 if m == 11 else 1)
            shared = cohort.join(
                model[model.t == t].set_index("player_id")[[ck]], how="inner"
            )
            assert len(shared) > 100
            rate = 37 * shared[ck].sum() / shared.price.sum()
            d = (
                cohort[["pos", "entry", "price", "q", "rank0"]]
                .reset_index()
                .assign(rnd=0, weight=1.0)
            )
            d["exp"] = year - d.entry
            birthday = pd.to_datetime(d.id.map(meta.birth_date))
            d["age"] = (
                year
                - birthday.dt.year
                - (
                    (birthday.dt.month > 9)
                    | ((birthday.dt.month == 9) & (birthday.dt.day > 1))
                ).astype(int)
            )
            d["slot"] = d.id.map(meta.draft_pick)
            d["round"] = d.id.map(meta.draft_round).fillna(8)
            assert d.age.notna().all() and d.exp.min() >= 0
            if m != 8:
                rights = pd.DataFrame(picks(op, m, yr, rookies, p))
                d = pd.concat([d, rights], ignore_index=True)
            assert d.id.is_unique
            d["mark"] = d.id.map(q.q)
            d["ceiling"] = q.q.max()
            d["cost"] = d.price * rate
            for col, source in [("pay", a), ("redraw", b)]:
                d[col] = d.id.map(source)
                d.loc[~d.id.isin(active) & d[col].isna(), col] = 0.0
            d["year"] = yr
            d["month"] = m
            rec.append(
                {
                    "lg": lg,
                    "year": yr,
                    "month": m,
                    "opening": str(op.date.max().date()),
                    "closing": str(end.date.max().date()),
                    "linked": n,
                    "endlinked": n1,
                    "order": str(day.date()) if m != 8 else "",
                    "checkpoint": t,
                    "common": len(shared),
                    "rate": rate,
                    "npicks": d.loc[d.rnd > 0, "weight"].sum(),
                    "missing_marks": d.mark.isna().sum(),
                    "missing_cash": d.pay.isna().sum(),
                }
            )
            panels.append(d)
    return pd.concat(panels, ignore_index=True), rec
