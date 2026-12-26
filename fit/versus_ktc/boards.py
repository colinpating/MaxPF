"""KTC's price for every player on a past date, with nobody left out.

The community archive of KTC's daily scores drops players KTC no longer lists, so older boards miss the ones who washed out:
36 of the top 150 in December 2020, one or none since 2023. FantasyPros' weekly dynasty rankings (dynastyprocess/data,
db_fpecr) kept everyone. A missing player gets the score KTC gave to players ranked beside him that week.

Sources, kept outside Git: the archive's two sheets (docs.google.com/spreadsheets/d/1n5aqip8iFCpltO8deiS7q9m3u_dFvKTZpwzfZXVTpgs,
gid 991742784 superflex and 699541356 1QB) as ktc_sf.csv and ktc_1qb.csv, and files/db_fpecr.parquet and files/db_playerids.csv
from github.com/dynastyprocess/data.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import isotonic_regression

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fit/ktc"))
from market_names import canon

PAGE = {"sf": "dynasty-op", "1qb": "dynasty-overall"}


def tight_end_plus(score, pos):
    """KTC's TE+ setting, which the Desk uses for Super Dynasty (compare_ktc.tep_value), on an old board."""
    listed = score > 0
    rank = score.where(listed).rank(ascending=False, method="first")
    lifted = np.minimum(9998, np.round(1.1 * score + .5 * rank + 50))
    return score.where(~(listed & pos.eq("TE")), lifted)


class Boards:
    def __init__(self, folder, raw):
        folder = Path(folder)
        self.ktc = {}
        for lg in PAGE:
            d = pd.read_csv(folder / f"ktc_{lg}.csv", low_memory=False)
            d["Date"] = pd.to_datetime(d.Date, errors="coerce")
            self.ktc[lg] = d.dropna(subset=["Date"]).drop_duplicates("Date").set_index("Date").sort_index()
        e = pd.read_parquet(folder / "db_fpecr.parquet", columns=["page_type", "player", "id", "pos", "ecr", "scrape_date"])
        self.ranks = e[e.page_type.isin(PAGE.values()) & e.pos.isin(["QB", "RB", "WR", "TE"])].assign(date=lambda x: pd.to_datetime(x.scrape_date))
        ids = pd.read_csv(folder / "db_playerids.csv", low_memory=False).dropna(subset=["fantasypros_id", "gsis_id"])
        self.ids = dict(zip(ids.fantasypros_id.astype(float).astype(int).astype(str), ids.gsis_id))
        info = pd.read_parquet(Path(raw) / "players.parquet").dropna(subset=["gsis_id"]).drop_duplicates("gsis_id")
        self.names = info.set_index("gsis_id").display_name

    def scores(self, lg, date):
        """KTC's scores on the nearest day, by name."""
        d = self.ktc[lg]
        i = d.index.get_indexer([pd.Timestamp(date)], method="nearest")[0]
        row = pd.to_numeric(d.iloc[i], errors="coerce").dropna()
        row = row[(row > 0) & ~row.index.str.match(r"^\d{4} ")]
        return d.index[i], pd.Series(row.to_numpy(float), index=[canon(n) for n in row.index]).groupby(level=0).first()

    def rankings(self, lg, date):
        e = self.ranks[self.ranks.page_type == PAGE[lg]]
        days = pd.DatetimeIndex(sorted(e.date.unique()))
        day = days[days.get_indexer([pd.Timestamp(date)], method="nearest")[0]]
        e = e[e.date == day].sort_values("ecr").drop_duplicates("id")
        return day, e.assign(gid=e.id.astype(str).map(self.ids), key=e.player.map(canon), rank=range(1, len(e) + 1))

    def add(self, players, lg, date):
        """players: gid, pos, ours. Adds score (KTC's, or filled in) and ranked (the same curve read at the FantasyPros rank).

        None when either source has no board within ten days. The superflex rankings start on October 16, 2020."""
        day, scores = self.scores(lg, date)
        seen, e = self.rankings(lg, date)
        for d in (day, seen):
            if abs((d - pd.Timestamp(date)).days) > 10:
                return None
        p = players.copy()
        p["name"] = p.gid.map(self.names)
        key = p.name.map(canon)
        p["rank"] = p.gid.map(e.dropna(subset=["gid"]).drop_duplicates("gid").set_index("gid")["rank"])
        by_name = e.drop_duplicates(["key", "pos"]).set_index(["key", "pos"])["rank"]
        gone = p["rank"].isna()
        p.loc[gone, "rank"] = [by_name.get(k, np.nan) for k in zip(key[gone], p.pos[gone])]
        # Two players can share a name. KTC's score goes to the one we price higher.
        first = p.assign(key=key).sort_values("ours", ascending=False).drop_duplicates("key").index
        p.loc[first, "real"] = key[first].map(scores)
        both = p.dropna(subset=["real", "rank"]).sort_values("rank")
        curve = isotonic_regression(both.real, increasing=False).x
        read = pd.Series(np.where(p["rank"].notna(), np.interp(p["rank"].fillna(1), both["rank"], curve), 0.), p.index)
        p["filled"] = p.real.isna() & p["rank"].notna()
        p["score"] = p.real.fillna(read)
        p["ranked"] = read.where(p["rank"].notna(), p.real.fillna(0))
        if lg == "sf":
            for c in ("score", "ranked"):
                p[c] = tight_end_plus(p[c], p.pos)
        return p
