"""Deletions on both sides (including eventual players behind pick slots)."""

import json
import pandas as pd
from trial import RULE, RAW, LG, panel, prices, book, decisions, means


def main():
    lock = json.loads(RULE.read_text())
    meta = (
        pd.read_parquet(RAW / "players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    for lg in LG:
        v = panel("later", lg)
        d, p = prices(v, "starter", [lock["cameo"]["rule"]])
        gain, n, flips, b, z, y = book.combine(decisions(d, v, p))
        df = d.assign(
            gain=gain[:, 0],
            flips=flips[:, 0],
            before=b,
            after=z[:, 0],
            actual=y,
            name=d.player_id.map(meta.display_name),
        )
        print(
            lg,
            df.query("flips>0")
            .sort_values("gain", ascending=False)[
                ["t", "name", "before", "after", "actual", "gain", "flips"]
            ]
            .round(1)
            .head(8),
        )
        for pid in df.nlargest(3, "gain").player_id.unique():
            keep = d.player_id.ne(pid)
            r = decisions(d[keep].reset_index(drop=True), v[v.pid != pid], p[:, keep])
            print(
                "omit",
                meta.at[pid, "display_name"],
                means(d[keep].reset_index(drop=True), book.combine(r)[0]),
            )


if __name__ == "__main__":
    main()
