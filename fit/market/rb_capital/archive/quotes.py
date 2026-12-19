"""Recover dated prices only. No replay outcomes or present-day eligibility filters."""

import io
import json
import os
import re
import subprocess
import unicodedata
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

B = Path(os.environ["B"])
RAW = Path(os.environ["RAW"])
ARCH = Path(os.environ.get("ARCH", B))
POS = ("QB", "RB", "WR", "TE")
LG = ("sf", "1qb")


def blob(h):
    return subprocess.check_output(["git", "-C", str(B / "dp"), "cat-file", "blob", h])


def manifest(name):
    return [line.split() for line in (B / name).read_text().splitlines()]


@lru_cache(None)
def norm(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(
        "[^a-z]", "", re.sub(r" (jr|sr|ii|iii|iv|v)$", "", s.replace(".", "").strip())
    )
    return {
        "hollywoodbrown": "marquisebrown",
        "gabedavis": "gabrieldavis",
        "kenwalker": "kennethwalker",
        "mitchelltrubisky": "mitchtrubisky",
        "gregorydulcich": "gregdulcich",
        "gabeaikens": "gabrielaikens",
        "chigokonkwo": "chigoziemokonkwo",
        "tankdell": "nathanieldell",
        "joshpalmer": "joshuapalmer",
        "joshdowns": "joshuadowns",
    }.get(s, s)


def unique(frame, key):
    d = frame[["gsis_id", key]].dropna().drop_duplicates()
    return d.loc[~d.duplicated(key, keep=False)].set_index(key).gsis_id.to_dict()


def read_ids():
    meta = pd.read_parquet(
        RAW / "players.parquet",
        columns=[
            "display_name",
            "position",
            "gsis_id",
            "rookie_season",
            "draft_year",
            "birth_date",
        ],
    ).dropna(subset="gsis_id")
    meta["entry"] = meta.draft_year.fillna(meta.rookie_season)
    meta["born"] = pd.to_datetime(meta.birth_date, errors="coerce")
    # A two-way draft entrant listed at DB by the NFL is quoted as a WR.
    meta.loc[meta.gsis_id.eq("00-0040718"), "position"] = "WR"
    meta = meta[meta.position.isin(POS) & meta.entry.notna()].drop_duplicates("gsis_id")
    wanted = ["mfl_id", "gsis_id", "ktc_id", "fantasypros_id", "name"]
    paths = [
        io.BytesIO(blob(h))
        for y, h in manifest("ids")
        if y.endswith(("-02", "-06", "-10", "-12"))
    ] + [ARCH / "dp/ids.csv"]
    ids = pd.concat(
        [
            pd.read_csv(
                f, usecols=lambda col: col in wanted, dtype=str, low_memory=False
            )
            for f in paths
        ],
        ignore_index=True,
    )
    ids = ids[ids.gsis_id.isin(meta.gsis_id)].drop_duplicates().copy()
    maps = {}
    for k in wanted:
        if k.endswith("_id") and k != "gsis_id":
            ids[k] = pd.to_numeric(ids[k], errors="coerce")
            maps[k] = unique(ids, k)
    aliases = (
        pd.concat(
            [
                ids[["name", "gsis_id"]],
                meta.rename(columns={"display_name": "name"})[["name", "gsis_id"]],
            ]
        )
        .dropna()
        .drop_duplicates()
    )
    aliases["alias"] = aliases.name.map(norm)
    aliases = aliases.merge(meta[["position", "gsis_id"]])
    maps["alias"] = unique(aliases, "alias")
    aliases["combo"] = aliases.alias + aliases.position
    maps["combo"] = unique(aliases, "combo")
    return meta.set_index("gsis_id"), maps


def ecr_value(x):
    return 10500 * np.exp(-0.0235 * pd.to_numeric(x, errors="coerce"))


def quote(d, dt, kind, key, idkey=None):
    q = pd.DataFrame(index=d.index)
    q["name"] = d.player
    q["role"] = d.pos
    q["price"] = pd.to_numeric(d[key], errors="coerce")
    q["date"] = dt
    q["kind"] = kind
    if idkey:
        q[idkey] = d.id
    return q


def dp():
    seen = set()
    for dt, h in manifest("val"):  # newest commit first
        if dt in seen:
            continue
        seen.add(dt)
        d = pd.read_csv(io.BytesIO(blob(h)), encoding="utf-8-sig", low_memory=False)
        d = d.rename(
            columns={
                "mergename": "player",
                "fp_id": "id",
                "1QBValue": "value_1qb",
                "2QB Value": "value_2qb",
                "2QBValue": "value_2qb",
            }
        )
        d = d[d.pos.isin((*POS, "PICK"))].copy()
        if "id" not in d:
            d["id"] = np.nan
        for lg, k in zip(LG, ("value_2qb", "value_1qb")):
            if k in d:
                yield lg, quote(d, dt, "published", k, "fantasypros_id")
    ranks = pd.read_parquet(
        ARCH / "dp/db_fpecr.parquet",
        columns=["scrape_date", "ecr_type", "player", "pos", "id", "ecr"],
    )
    ranks = ranks[
        ranks.scrape_date.between("2018", "2025-12-31")
        & ranks.pos.isin(POS)
        & ranks.ecr_type.isin(["do", "dsf"])
    ].copy()
    ranks["value"] = ecr_value(ranks.ecr)
    for key, g in ranks.groupby("ecr_type"):
        yield (
            ("sf" if key == "dsf" else "1qb"),
            quote(g, g.scrape_date, "ranks", "value", "fantasypros_id"),
        )
    for path, h in manifest("ranks"):
        dt = pd.to_datetime(path[-12:-4], format="%Y%m%d").date().isoformat()
        d = pd.read_csv(io.BytesIO(blob(h)), encoding="latin1")
        if "Avg" in d:
            d["pos"] = d.Pos.str[:2]
            d["player"] = d["Overall (Team)"].str.replace(
                r"[A-Z]\. [^.]*$", "", regex=True
            )
            d["value"] = ecr_value(d.Avg)
        else:
            if "doECR" not in d:
                continue
            d = d.rename(columns={"Player": "player", "Pos": "pos"})
            d["value"] = ecr_value(d.doECR)
        yield "1qb", quote(d[d.pos.isin(POS)], dt, "legacy", "value")


def ktc():
    for lg in LG:
        q = pd.read_csv(ARCH / f"ktc/{lg}.csv", index_col=0)
        q = q.loc[(q.index >= "2018") & (q.index < "2026")]
        a = (
            q.copy()
            .rename_axis("date")
            .reset_index()
            .melt(id_vars="date", var_name="name", value_name="price")
        )
        a["role"] = np.where(a.name.str.match("^20"), "PICK", "")
        yield lg, a.assign(kind="daily")
    for f in sorted((B / "ktc").glob("ktc_values_*.json")):
        d = json.loads(f.read_text())
        assert d["date"] == d["captured_at"][:10]
        v = pd.Series(d["sf"], name="price").rename_axis("ktc_id").reset_index()
        p = pd.Series(d["picks"], name="price").rename_axis("name").reset_index()
        yield (
            "sf",
            pd.concat(
                [v.assign(role="", name=""), p.assign(role="PICK")], ignore_index=True
            ).assign(kind="capture", date=d["date"]),
        )


def resolve(q, meta, maps):
    q = q.loc[q.price.gt(0)].copy().reset_index(drop=True)
    q = q.drop_duplicates().reset_index(drop=True)
    q["date"] = pd.to_datetime(q.date)
    q["start"] = q.date.dt.year + (q.date.dt.month >= 9).astype(int)
    pick = q.role.eq("PICK")
    a = q.name.fillna("").map(norm)
    fallback = (a + q.role).map(maps["combo"]).fillna(a.map(maps["alias"]))
    # Resolve ambiguous historical names by the dated dynasty cohort.
    era = {
        "michaelpittman": "00-0036252",
        "irvsmith": "00-0034970",
        "mikewilliams": "00-0033536",
        "robertwoods": "00-0030431",
        "tylerconklin": "00-0034270",
        "kennethwalker": "00-0038134",
        "cedrickwilson": "00-0034418",
        "jamesrobinson": "00-0035831",
        "justinwatson": "00-0034386",
        "cedrictillman": "00-0038979",
        "charliejones": "00-0038576",
        "chrisbrooks": "00-0038685",
        "marvinharrison": "00-0039849",
        "frankgorejr": "00-0039471",
        "antoniobrown": "00-0027793",
        "anthonymiller": "00-0034353",
    }
    fallback = fallback.fillna(a.map(era))
    fallback = fallback.mask(q.name.eq("Frank Gore Jr."), "00-0039471")
    keys = [k for k in ["ktc_id", "fantasypros_id", "mfl_id"] if k in q]
    primary = pd.Series(index=q.index, dtype="str")
    for k in keys:
        primary = primary.fillna(pd.to_numeric(q[k], errors="coerce").map(maps[k]))
    q["id"] = primary.fillna(fallback)
    q["pos"] = q.id.map(meta.position)
    # Contemporaneous position takes precedence for players who change roles.
    q["pos"] = q.pos.where(~q.role.isin(POS), q.role)
    q.loc[
        q.role.eq("")
        & q.name.isin(["N'Keal Harry", "Cordarrelle Patterson"])
        & (q.date.dt.year < 2021),
        "pos",
    ] = "WR"
    q["entry"] = q.id.map(meta.entry)
    q["born"] = q.id.map(meta.born)
    q["age"] = np.floor(
        (pd.to_datetime(q.start.astype(str) + "-09-01") - q.born).dt.days / 365.25
    )
    q["id_ok"] = (
        q.id.notna()
        & (primary.isna() | fallback.isna() | primary.eq(fallback))
        & (q.role.eq("") | q.pos.eq(q.role))
    )
    q["ok"] = (
        q.id_ok
        & q.entry.le(q.start)
        & ~q.duplicated(["date", "kind", "id"], keep=False)
    )
    q["pick"] = pick
    return q


def main():
    meta, maps = read_ids()
    reports = []
    for market, gen in [("DP", dp), ("KTC", ktc)]:
        data = defaultdict(list)
        for lg, g in gen():
            data[lg].append(g)
        for lg, groups in data.items():
            q = resolve(pd.concat(groups, ignore_index=True), meta, maps)
            q["priority"] = q.kind.map(
                {
                    "capture": 0,
                    "daily": 1,
                    "published": 0,
                    "ranks": 1,
                    "legacy": 2,
                }
            )
            q["use"] = q.priority.eq(q.groupby("date").priority.transform("min"))
            assert q.date.dt.year.between(2018, 2025).all()
            for kind, z in q.groupby("kind"):
                t = z[z.use]
                r = t[~t.pick]
                report = {
                    "market": market,
                    "lg": lg,
                    "kind": kind,
                    "first": z.date.min().date(),
                    "last": z.date.max().date(),
                    "dates": z.date.nunique(),
                    "used": t.date.nunique(),
                    "quotes": len(r),
                    "ids": int(r.id_ok.sum()),
                    "eligible": int(r.ok.sum()),
                    "picks": t.pick.sum(),
                }
                reports.append(report)
                print(report, flush=True)
            q["market"] = market
            q["lg"] = lg
            q[
                [
                    "date",
                    "start",
                    "kind",
                    "id",
                    "pos",
                    "entry",
                    "age",
                    "price",
                    "pick",
                    "name",
                    "use",
                    "ok",
                    "market",
                    "lg",
                ]
            ].to_parquet(B / f"{market}-{lg}.parquet", index=False)
    pd.DataFrame(reports).to_csv(B / "coverage.csv", index=False)


if __name__ == "__main__":
    main()
