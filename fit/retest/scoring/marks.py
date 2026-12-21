"""External quotes and dated rule inputs on the pre-2026 NFL vintage."""

import io, sys, os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "market/v2"))
from trade_lifetime import quotes, terminal, FORMATS, pd, W
from panels import last_board, alias, unique, pairs
from archetype_panel import RUN
from releases import blob
import numpy as np


def historical(rev, asof, lg):
    raw = pd.read_csv(io.BytesIO(blob(rev + ":files/values.csv")))
    assert set(raw.scrape_date) == {asof}
    a = raw[raw.pos.isin(["QB", "RB", "WR", "TE"])].copy()
    a["price"] = a["value_2qb" if lg == "sf" else "value_1qb"]
    a = a[a.price > 0].copy()
    fp = a.fp_id.map(unique(ids, "fantasypros_id"))
    alt = (a.player.map(alias) + a.pos).map(
        unique(ids.assign(n=ids.name.map(alias) + ids.position), "n")
    )
    a["id"] = fp.fillna(alt)
    a = a[
        a.id.notna()
        & ~a.id.duplicated(keep=False)
        & (fp.isna() | alt.isna() | fp.eq(alt))
    ]
    return a.sort_values(["price", "id"], ascending=[False, True]).set_index("id").price


if __name__ == "__main__":
    ids = pd.read_csv(RUN / "ids.csv", low_memory=False)
    meta = (
        pd.read_parquet(Path(os.environ["RAW"]) / "players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    for lg in FORMATS:
        q = quotes()
        mark, labels, _ = terminal(lg, q)
        a = []
        board = last_board(RUN, ids, lg)
        ambiguous = set(
            ids.loc[
                ids.name.map(alias).isin(board[~board.ok].player.map(alias)), "gsis_id"
            ]
        )
        assert not ambiguous.intersection(q.values[lg, 2025, 17])
        for k in sorted(
            (set(labels) | set(q.values[lg, 2025, 17])) - ambiguous, key=str
        ):
            dp, inc, *_ = mark(k)
            a.append((k, dp, inc))
        m = pd.DataFrame(a, columns=["pid", "market", "inc"]).set_index("pid")
        may = historical("1d3126b2b4ff567717ebaf2eef77206e206acae9", "2026-05-29", lg)
        m["prev"] = historical(
            "40b8c897ef1343d03f6a5931a73e6341acabdb03", "2026-07-31", lg
        )
        aug = (
            board[board.ok]
            .sort_values(["price", "id"], ascending=[False, True])
            .set_index("id")
            .head(180)
        )
        aug["q"] = aug.price / aug.price.sum()
        m["rank"] = aug.price.rank(ascending=False)
        m["prank"] = aug.groupby("pos").price.rank(method="first", ascending=False)
        d = pd.to_datetime(aug.index.to_series().map(meta.birth_date))
        age = (
            2026
            - d.dt.year
            - ((d.dt.month > 9) | ((d.dt.month == 9) & (d.dt.day > 1))).astype(int)
        )
        m["age"] = age
        agegap = age - age.groupby(aug.pos).transform("median")
        delta = np.log(aug.price / may.head(180)).dropna()
        for col, score in [("older", agegap), ("lag", delta.median() - delta)]:
            picks = [
                p["a"]
                for p in pairs(aug.assign(score=score).dropna(subset=["score"]), 1.05)
            ]
            m[col] = m.index.isin(picks)
        m.reset_index().to_pickle(Path(os.environ["O"]) / f"mark-{lg}.pkl")
