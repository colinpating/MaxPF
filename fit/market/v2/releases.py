"""Recreate only the published DP boards, using v1's identity rules (a8fcc0f)."""

import io
import os
import re
import subprocess
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

B = Path(os.environ["MARKETS"]).resolve()
ARCH = (Path(os.environ["D"]) / "run").resolve()
RAW = Path(os.environ["RAW"])
POS = ("QB", "RB", "WR", "TE")
LG = ("sf", "1qb")
REV = "ef55ad9e0b600f51be1846cbe7e98ac5d287aca3"
CLOSE = "a9346c686f286a2d1a30710e5ce68034d8a10a11"


def git(*args):
    return subprocess.check_output(["git", "-C", str(B / "dp"), *args])


def blob(h):
    return git("cat-file", "blob", h)


def manifest(name):
    filename = "values.csv" if name == "val" else "db_playerids.csv"
    log = git(
        "log",
        REV,
        "--before=2026-01-01",
        "--no-renames",
        "--raw",
        "--no-abbrev",
        "--format=%cs",
        "--",
        "files/" + filename,
    ).decode()
    days = {}
    for line in log.splitlines():
        if line.startswith("20"):
            date = line if name == "val" else line[:7]
        elif line.startswith(":"):
            days.setdefault(date, line.split()[3])
    return list(days.items())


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
    ] + [ARCH / "ids.csv"]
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
    for dt, h in manifest("val"):  # newest commit first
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
    for folder in [ARCH, B]:
        if any(
            (p / ".git" / "HEAD").exists() or (p / ".git").is_file()
            for p in (folder, *folder.parents)
        ):
            raise ValueError("Use an external cache")
    ARCH.mkdir(exist_ok=True, parents=True)
    (ARCH / "ids.csv").write_bytes(blob(REV + ":files/db_playerids.csv"))
    (ARCH / "dp2026.csv").write_bytes(blob(CLOSE + ":files/values.csv"))
    meta, maps = read_ids()
    panels = {lg: [] for lg in LG}
    for lg, d in dp():
        panels[lg].append(d)
    for lg, frames in panels.items():
        q = resolve(pd.concat(frames, ignore_index=True), meta, maps)
        assert q.date.dt.year.max() == 2025 and q.date.nunique() == 312
        q["use"] = True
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
            ]
        ].to_parquet(ARCH / f"published-{lg}.parquet", index=False)


if __name__ == "__main__":
    main()
