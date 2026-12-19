"""Strictly prior market prices and pre-trade model vintages for the registered trade census."""

import bisect
import os
import re
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from panels import publication_times
from releases import ARCH, RAW, REV, B, git, quote, read_ids, resolve
from trade_cache import T

# First full day after the last round of the NFL draft, UTC.
DRAFT_END = {
    2020: "04-26",
    2021: "05-02",
    2022: "05-01",
    2023: "04-30",
    2024: "04-28",
    2025: "04-27",
    2026: "04-26",
}


def after_draft(stamp, year):
    return stamp >= pd.Timestamp(f"{year}-{DRAFT_END[year]}") + pd.Timedelta(hours=5)


def calendar():
    d = pd.read_parquet(RAW / "sched.parquet")
    d = d[d.season.between(2019, 2026) & d.game_type.eq("REG")].copy()
    d["kick"] = (
        pd.to_datetime(d.gameday + " " + d.gametime)
        .dt.tz_localize("America/New_York")
        .dt.tz_convert(None)
    )
    starts = d.groupby("season").kick.min().to_dict()
    closes = d.groupby(["season", "week"]).kick.max() + pd.Timedelta(hours=12)
    return starts, closes.to_dict()


def checkpoint(stamp, starts, closes):
    t = max(y for y, k in starts.items() if k <= stamp)
    w = max([n for (y, n), k in closes.items() if t == y and k <= stamp] + [0])
    if not w:
        return t + 1, t - 1, 16 if t <= 2021 else 17, 1
    return t + 1, t, min(w, 16 if t <= 2020 else 17), 0


def latest():
    # Cache the 2026 release blobs by publication second, only for additional owner quotes.
    for line in (
        git(
            "log",
            REV,
            "--since=2026-01-01",
            "--format=%H %ct",
            "--",
            "files/values.csv",
        )
        .decode()
        .splitlines()
    ):
        h, stamp = line.split()
        dest = T / ("dp-" + stamp + ".csv")
        if not dest.exists():
            response = requests.get(
                "https://raw.githubusercontent.com/dynastyprocess/data/"
                + h
                + "/files/values.csv",
                timeout=30,
            )
            response.raise_for_status()
            assert "value_2qb" in response.text[:500]
            dest.write_bytes(response.content)
            time.sleep(0.5)
        yield (
            pd.Timestamp(int(stamp), unit="s"),
            pd.read_csv(dest).rename(columns={"fp_id": "id"}),
        )


def extra():
    meta, maps = read_ids()
    a = list(latest())
    for lg in ["sf", "1qb"]:
        frames = [
            quote(
                d,
                dt,
                "published",
                "value_2qb" if lg == "sf" else "value_1qb",
                "fantasypros_id",
            )
            for dt, d in a
        ]
        out = resolve(pd.concat(frames, ignore_index=True), meta, maps)
        out.to_parquet(T / f"current-{lg}.parquet")
        sheet = pd.read_csv(Path(os.environ["D"]) / f"sheet_{lg}", index_col=0)
        q = (
            sheet[(sheet.index >= "2026") & (sheet.index < "2027")]
            .copy()
            .rename_axis("date")
            .reset_index()
            .melt(id_vars="date", var_name="name", value_name="price")
            .dropna()
        )
        q["role"] = np.where(q.name.str.match("^20"), "PICK", "")
        q["price"] = pd.to_numeric(q.price, errors="coerce")
        resolve(q.assign(kind="daily"), meta, maps).to_parquet(T / f"ktc-{lg}.parquet")


def before(times, stamp):
    i = bisect.bisect_left(times, stamp)
    return times[i - 1] if i else None


def rights(d):
    out = {}
    for n, v in zip(d.name, d.price):
        m = re.fullmatch(
            r"(\d{4}) (?:(?:Pick (\d+)\.(\d+))|(?:(Early |Mid |Late )?(\d+)(?:st|nd|rd|th)))",
            str(n),
        )
        if not m:
            continue
        y, rd, slot, band, other = m.groups()
        code = int(slot) if slot else (band or "").strip()
        out[int(y), int(rd or other), code] = v
    for y, rd in {(y, r) for y, r, _ in out}:
        if (y, rd, "") in out:
            continue
        if (y, rd, "Mid") in out:
            out[y, rd, ""] = out[y, rd, "Mid"]
        else:
            prices = [
                v
                for (yy, rr, c), v in out.items()
                if yy == y and rr == rd and isinstance(c, int)
            ]
            if len(prices) == 12:
                out[y, rd, ""] = np.mean(prices)
    return out


def panel(g):
    a = g[g.ok & ~g.pick].sort_values("price", ascending=False)
    assert a.id.is_unique
    return dict(zip(a.id, a.price)) | rights(g[g.pick]), set(a.head(180).id)


class Market:
    def __init__(self, lg):
        dp = pd.read_parquet(ARCH / f"published-{lg}.parquet")
        dp["date"] = dp.date.map(publication_times(B))
        dp = pd.concat([dp, pd.read_parquet(T / f"current-{lg}.parquet")])
        self.dp = {dt: panel(g) for dt, g in dp.groupby("date")}
        self.stamps = sorted(self.dp)
        ktc = pd.read_parquet(B / f"KTC-{lg}.parquet")
        ktc = pd.concat(
            [ktc[ktc.use], pd.read_parquet(T / f"ktc-{lg}.parquet")], ignore_index=True
        )
        ktc["date"] = ktc.date + pd.Timedelta(days=1)
        self.ktc = ktc.groupby("date")
        self.ktimes = sorted(self.ktc.groups)

        self.alternate = lru_cache(maxsize=256)(self.alternate)

    def alternate(self, dt, prior):
        k = self.ktc.get_group(prior)
        if (k.kind == "capture").any():
            k = k[k.kind == "capture"]
        src, _ = panel(k)
        dest = self.dp[dt][0]
        overlap = [p for p in src if isinstance(p, str) and p in dest]
        if len(overlap) < 50:
            return {}, None
        # Re-express KTC in DP points on that date by the common players' price quantiles.
        x = sorted(src[i] for i in overlap)
        y = sorted(dest[i] for i in overlap)
        prices = np.interp(list(src.values()), [0, *x], [0, *y])
        return dict(zip(src, prices)), str(k.kind.iloc[0])

    def observe(self, stamp, asset):
        dt = before(self.stamps, stamp)
        if dt is None:
            return np.nan, "none", None
        board = self.dp[dt][0]
        keys = [asset]
        if isinstance(asset, tuple) and asset[-1] != "":
            keys.append((*asset[:2], ""))
        for k in keys:
            if k in board:
                return board[k], "dp", dt
        prev = before(self.ktimes, stamp)
        if prev is not None:
            alt, kind = self.alternate(dt, prev)
            for k in keys:
                if k in alt:
                    return alt[k], kind, prev
        return np.nan, "none", None

    def drop(self, stamp, asset):
        now = before(self.stamps, stamp)
        then = stamp - pd.Timedelta(days=30)
        old = before(self.stamps, then)
        if (
            not old
            or stamp - now > pd.Timedelta(days=21)
            or then - old > pd.Timedelta(days=21)
        ):
            return None
        a, top = self.dp[old]
        b, _ = self.dp[now]
        if asset not in a or asset not in b:
            return None
        return bool(asset in top and b[asset] <= 0.8 * a[asset])


class Prices:
    def __init__(self):
        cols = [f"v{j}" for j in range(5)]
        self.pick = {}
        for f in T.glob("pick-*.parquet"):
            _, lg, cut = f.stem.split("-")
            a = pd.read_parquet(f).set_index("slot")[cols]
            self.pick[lg, int(cut)] = a.to_numpy()
        self.values = {}
        self.entrants = set()
        for w in range(1, 18):
            d = pd.read_parquet(T / f"week-{w}.parquet")
            for (lg, t), g in d.groupby(["lg", "t"]):
                assert not g.player_id.duplicated().any() and g.w.eq(w).all()
                self.values[lg, t, w] = dict(zip(g.player_id, g[cols].to_numpy()))
                if "entrant" in g:
                    self.entrants.update(
                        (t, x) for x in g[g.entrant.eq(True)].player_id
                    )

    def quote(self, lg, stamp, when, asset):
        y, t, w, offset = when
        if isinstance(asset, tuple):
            entry, rd, slot = asset
            if entry < y or rd > 5 or rd < 1:
                return None
            cutoff = t + int(w == (16 if t <= 2020 else 17))
            a = self.pick[lg, cutoff][(rd - 1) * 12 : rd * 12]
            values = a[int(slot) - 1] if slot else a.mean(axis=0)
            return 37 * np.r_[np.zeros(entry - y), values][:5]
        v = self.values[lg, t, w].get(asset)
        if v is None or ((t, asset) in self.entrants and not after_draft(stamp, t + 1)):
            return None
        return 37 * np.r_[v[offset:], np.full(offset, np.nan)]


if __name__ == "__main__":
    extra()
