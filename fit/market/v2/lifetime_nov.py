"""Insert only for complete weeks after November's published board."""

import os
import sys
from pathlib import Path

import pandas as pd

FIT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FIT / "active"))
from colin import Format, ancillary, calendar, solve
from sf_gap import deal


class Remaining(Format):
    def claims(self, own, seed, bids):
        if self.sf:
            return deal(self.pool, seed, "move:0.2:0.4")
        return super().claims(own, seed, bids)

    def play(self, *args, **kwargs):
        base, started, a, b = super().play(*args, **kwargs)
        b[:, : self.cut] = a[:, : self.cut]
        return base, started, a, b


def run():
    out = Path(os.environ["L"])
    if any(
        (p / ".git").is_file() or (p / ".git/HEAD").is_file()
        for p in (out.resolve(), *out.resolve().parents)
    ):
        raise ValueError("Use private scratch outside repositories")
    sched = pd.read_parquet(Path(os.environ["RAW"]) / "sched.parquet")
    for lg in ["sf", "1qb"]:
        d = pd.read_parquet(Path(os.environ["D"]) / "run" / f"published-{lg}.parquet")
        for y in range(2021, 2026):
            stamp = d.loc[d.date.dt.month.eq(11) & d.date.dt.year.eq(y), "date"].max()
            if pd.isna(stamp):
                continue
            s = sched[(sched.season == y) & (sched.game_type == "REG")]
            p = Remaining(lg, y)
            p.cut = int(s[pd.to_datetime(s.gameday) <= stamp].week.max())
            assert 11 <= p.cut <= 13
            if p.sf:
                p.pool = Format(lg, y)
                p.pool.prep()
            else:
                calendar(p)
                p.kd = ancillary(y, p.W)
            print(lg, y, stamp, p.cut, flush=True)
            solve(
                p,
                out / f"nov-{lg}-{y}.csv",
                50173 + 251 * y,
                0.1,
                0.2 if p.sf else 0.3,
                150,
            )


if __name__ == "__main__":
    run()
