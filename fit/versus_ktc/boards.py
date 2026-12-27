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


def tight_end_plus(score, pos, board):
    """KTC's TE+ setting, which the Desk uses for Super Dynasty (compare_ktc.tep_value), on an old board.

    board holds every score that day, picks included, because the bonus grows with a tight end's place on the whole list."""
    order = np.sort(np.asarray(board, float))
    rank = len(order) - np.searchsorted(order, score, side="right") + 1
    lifted = np.minimum(9998, np.round(1.1 * score + .5 * rank + 50))
    return score.where(~((score > 0) & pos.eq("TE")), lifted)


def latest(days, date):
    """The last board on or before the date, or None when it is more than ten days old."""
    i = days.searchsorted(pd.Timestamp(date), side="right") - 1
    return i if i >= 0 and (pd.Timestamp(date) - days[i]).days <= 10 else None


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
        """KTC's players by name, and every score on its list. The archive has no picks before 2023."""
        d = self.ktc[lg]
        i = latest(d.index, date)
        if i is None:
            return None
        row = pd.to_numeric(d.iloc[i], errors="coerce").dropna()
        row = row[row > 0]
        players = row[~row.index.str.match(r"^\d{4} ")]
        return pd.Series(players.to_numpy(float), index=[canon(n) for n in players.index]).groupby(level=0).first(), row.to_numpy(float)

    def rankings(self, lg, date):
        e = self.ranks[self.ranks.page_type == PAGE[lg]]
        days = pd.DatetimeIndex(sorted(e.date.unique()))
        i = latest(days, date)
        if i is None:
            return None
        e = e[e.date == days[i]].sort_values("ecr").drop_duplicates("id")
        return e.assign(gid=e.id.astype(str).map(self.ids), key=e.player.map(canon), rank=range(1, len(e) + 1))

    def add(self, players, lg, date):
        """players: gid, pos, ours. Adds score (KTC's, or filled in) and ranked (the same curve read at the FantasyPros rank).

        Only boards out by that date count. None when either source has none from the ten days before it. The superflex rankings
        start on October 16, 2020."""
        found, e = self.scores(lg, date), self.rankings(lg, date)
        if found is None or e is None:
            return None
        scores, listed = found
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
            board = np.concatenate([listed, p.score[p.filled]])
            for c in ("score", "ranked"):
                p[c] = tight_end_plus(p[c], p.pos, board)
        return p
