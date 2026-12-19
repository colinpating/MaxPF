"""Matched team-week and opportunity checks. Local intermediates only."""

import os
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "active"))
from pre import RAW
from sf_direct import convert, exposure, future, initial
from sf_gap import MONEY, deal, replay

D = Path(os.environ["AUDIT"])


@lru_cache(None)
def status(y):
    r = pd.read_parquet(RAW / f"roster_weekly_{y}.parquet")
    s = pd.read_parquet(RAW / "sched.parquet")
    s = s[(s.season == y) & (s.game_type == "REG")]
    bye = set()
    hurt = set()
    for w, g in r[r.position.eq("QB")].groupby("week"):
        games = s[s.week.eq(w)]
        play = set(games.home_team) | set(games.away_team)
        # Weekly roster files omit teams on bye. Recover their prior roster.
        prev = r[(r.position == "QB") & (r.week == w - 1)]
        bye.update(
            (w, pid)
            for pid in prev.loc[~prev.team.isin(play), "gsis_id"]
            if pid not in set(g.gsis_id)
        )
        for row in g.itertuples():
            if row.team not in play:
                bye.add((w, row.gsis_id))
            elif row.status in ["IR", "RES", "PUP", "INA"]:
                hurt.add((w, row.gsis_id))
    f = RAW / f"injuries_{y}.parquet"
    if f.exists():
        a = pd.read_parquet(f)
        hurt.update(
            zip(
                a.week[a.report_status.isin(["Out", "Doubtful"])],
                a.gsis_id[a.report_status.isin(["Out", "Doubtful"])],
            )
        )
    return bye, hurt


def metrics(p, own, starters, fresh, rules=None):
    bye, hurt = status(p.y)
    qb = p.p == 0
    tabs = []
    # Remove the lower-projected starting QB. On human lineups the alternative
    # is still selected on forecast, to isolate the player's marginal contribution.
    for w in range(1, p.reg):
        x = p.exp[w]
        pts = p.pts[w]
        s = starters[w]
        rank = np.argsort(-np.where(qb, x, -1), kind="stable").argsort()
        disp = (s >= 0) & qb[s]
        n = disp.sum(1)
        h = n < 2
        b = (s >= 0) & ~qb[s]
        marginal = np.where(b, x[s], np.inf).min(1)
        t = n == 2
        qbs = s[np.arange(12), np.where(disp, x[s], np.inf).argmin(1)]
        avail = own[w][None, :] == np.arange(12)[:, None]
        rr, cc = np.where(s >= 0)
        avail[rr, s[rr, cc]] = False
        repl = np.where(avail & (x > 0), x, -np.inf)
        backup = np.where(repl.max(1) > 0, pts[repl.argmax(1)], 0)
        weak = h & ((marginal < 8) | (s < 0).any(1))
        # Weak legal flex alternative, excluding mandatory RB/WR/TE starts.
        flex = np.zeros_like(b)
        for pos, required in enumerate((rules or p.rules)[:3], 1):
            in_role = b & (p.p[s] == pos)
            flex |= in_role & (in_role.sum(1)[:, None] > required)
        weakflex = h & ((np.where(flex, x[s], np.inf).min(1) < 8) | (s < 0).any(1))
        out = [
            {
                own[w, idx]
                for idx in np.where(
                    qb & (own[w] >= 0) & (p.exp[max(0, w - 5) : w].max(0) >= 10)
                )[0]
                if (w + 1, p.pid[idx]) in flag
            }
            for flag in (bye, hurt)
        ]
        reserve = disp & (p.exp[0, s] < 10)
        tabs.append(
            [
                disp.sum(),
                t.sum(),
                weak.sum(),
                weakflex.sum(),
                (disp & fresh[w, s]).sum(),
                reserve.sum(),
                (disp & (rank[s] >= 12) & (rank[s] < 24)).sum() / 12,
                h[list(out[0])].sum(),
                h[list(out[1])].sum(),
                ((pts[qbs] - backup) * t).sum(),
                (x[qbs] * t).sum(),
                (backup * t).sum(),
                ((own[w] < 0) & qb & (x >= 10)).sum(),
                ((n >= 1) & h).sum(),
                (n == 0).sum(),
                (disp & (rank[s] >= 24)).sum(),
                (disp & (own[w - 1, s] < 0)).sum(),
                (h & ((avail & qb & (x >= 10)).sum(1) == 0)).sum(),
            ]
        )
    a = np.mean(tabs, 0)
    a[9:12] /= a[1]
    return dict(
        zip(
            [
                "qb",
                "double",
                "weak",
                "weakflex",
                "new",
                "depth",
                "mid",
                "bye",
                "hurt",
                "cost",
                "forecast",
                "backup",
                "free",
                "single",
                "zero",
                "qb3",
                "add",
                "noalt",
            ],
            a,
        )
    )


def bands(q, own):
    # Rank teams before outcomes by projected Week 1 lineup.
    base, s, _, _ = q.play(own)
    rank = np.where(s[0] >= 0, q.exp[0, s[0]], 0).sum(1).argsort().argsort()
    t = np.tile(np.arange(12, dtype="i"), q.W)
    b = np.repeat(base[None], len(t), 0)
    z = b.copy()
    z[np.arange(len(t)), np.arange(len(t)) // 12, t] += 5
    a = (replay.impact(b.round(4), z.round(4), t, q.fx, q.div) @ MONEY / 5).reshape(
        -1, 12
    )
    return {
        k: a[:, rank // 4 == i].mean() for i, k in enumerate(["low", "middle", "high"])
    }


def run():
    families = {}
    rows = []
    effects = []
    for group in [initial, future]:
        for _, h, hold, p in group():
            q = convert(p)
            meta = {
                "family": families.setdefault(h, len(families)),
                "year": p.y,
                "hold": hold,
                "extra": group == future,
            }
            _, line, _, _ = q.play(q.own)
            for label, s in [("human", p.human), ("projected", line)]:
                rows.append(
                    dict(
                        **meta,
                        arm=label,
                        **metrics(
                            q,
                            q.own,
                            s,
                            (q.own >= 0) & (q.own[0] < 0),
                            p.rules if label == "human" else q.rules,
                        ),
                        **bands(q, q.own),
                    )
                )
            effects.append(
                pd.DataFrame(dict(**meta, pid=q.pid[q.test], cash=exposure(q)))
            )
            for j in range(12):
                own = deal(q, 81017 + p.y * 200 + j, "move:0.2:0.4")
                _, s, _, _ = q.play(own)
                fresh = (own >= 0) & (own[0] < 0)
                rows.append(
                    dict(
                        **meta,
                        arm="clean",
                        **metrics(q, own, s, fresh),
                        **bands(q, own),
                    )
                )
            if len(effects) % 5 == 0:
                print(len(effects), flush=True)
    g = pd.DataFrame(rows).groupby(list(meta) + ["arm"], as_index=False).mean()
    g.to_csv(D / "weeks.csv", index=False)
    pd.concat(effects).to_parquet(D / "effect.parquet")
    print(g.groupby(["hold", "arm"]).mean().round(3).to_string())


if __name__ == "__main__":
    run()
