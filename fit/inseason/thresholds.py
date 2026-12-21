"""Thresholds outside Redux pricing. Conditional shocks, not season simulations."""

from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from fit.inseason.guard_report import K, transitions
from fit.ktc import compare_ktc as market
from fit.ktc import display
from fit.ktc.reprice import om
from maxpf import model, nextseason


def main():
    players = (
        pd.read_parquet(om.RAW + "/players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    games = om.weekly()
    hist = om.seasons(games[games.season <= 2025]).reset_index()
    pool = transitions(False)
    pool = pool[pool.w == 1]
    results = []
    for lg, rule in om.RULE.items():
        score = rule[0]
        changes = defaultdict(list)

        def note(test, who, a, b, changes=changes):
            changes[test].append((abs(b - a), who, a, b))

        by_year = {
            (r.player_id, r.season): (r.points / r.g, r.g)
            for r in hist.rename(columns={score: "points"}).itertuples()
        }
        grouped = hist.groupby(["season", "pos"])[[score, "g"]].sum()
        ref = (grouped[score] / grouped.g).to_dict()
        for r in pool[pool.lg == lg].itertuples():
            p = r.pos
            m = ref[r.t - 1, p]
            prior = [by_year.get((r.player_id, r.t - j), (0, 0)) for j in (1, 2, 3)]
            pid = players.loc[r.player_id]
            dob = pd.to_datetime(pid.birth_date)
            age = (
                (pd.Timestamp(r.t, 9, 1) - dob).days / 365.25
                if pd.notna(dob)
                else 23 + r.exp
            )
            pick = pid.draft_pick if pd.notna(pid.draft_pick) else 300
            level, sd = model.preseason_level(p, prior, age, m, r.exp, pick=pick)
            tier = model.tier_of(p, level, m)
            name = f"{r.name} {r.t}"
            note(
                "W2 no games PPG",
                name,
                *[
                    model.inseason_level(p, level, sd, [], started=s, tier=tier)[0]
                    for s in (False, True)
                ],
            )
            for key in ("w_next", "w_later"):
                note(
                    "first bank " + key + " PPG",
                    name,
                    *[
                        level * (1 + 0.25 * model.params()[k][p][key])
                        for k in ("sleeper_pre", "sleeper_next")
                    ],
                )
            for threshold in (25.5, 29.5, 32.5):
                for f in [model.season_out, model.next_season_out]:
                    if f is model.season_out and threshold == 32.5:
                        continue
                    note(
                        f"{f.__name__} {threshold} pct pts",
                        f"{p} tier {tier}",
                        *[
                            100 * f(p, tier, v)
                            for v in (np.nextafter(threshold, 0), threshold)
                        ],
                    )
        for t in range(2015, 2027):
            for p in om.POS:
                for b in model.params()["rookie_by_pick"][p]:
                    cut = b["to"]
                    vals = [
                        nextseason.rookie_level(p, x, ref[t - 1, p])
                        for x in [cut, cut + 1]
                    ]
                    for j, unit in enumerate(["PPG", "no games pct pts"]):
                        note(
                            f"pick {cut}/{cut + 1} {unit}",
                            f"{p} {t}",
                            *[v[j] * (100 if j else 1) for v in vals],
                        )
        # Toggle inclusion of all exactly-four-game veterans, holding their prices fixed.
        data = pd.read_csv(
            K
            / "current"
            / ("ktc_vs_dynasty_title" + ("" if lg == "sf" else "_1qb") + ".csv")
        )
        v = data[~data.rookie & data.title5.notna() & ((data.g + data.g_prev) >= 4)]
        reduced = v[v.g + v.g_prev > 4]
        print(lg, len(v) - len(reduced), "at boundary")
        for r, x, y in zip(
            v.itertuples(),
            *[market.at(market.pays(f.title5, f.ktc), v.title5) for f in (reduced, v)],
        ):
            note("four games KTC units", r.name, x, y)
        picks = market.load_ktc(lg)
        for (season, rnd), group in picks[picks.pos.eq("PICK")].groupby(
            ["season", "round"]
        ):
            val = group.set_index("tier").ktc
            for i, j in [("Early", "Mid"), ("Mid", "Late")]:
                if i in val and j in val:
                    note(
                        f"{i}-{j} KTC units", f"{season:.0f} R{rnd:.0f}", val[i], val[j]
                    )
        for t in range(2015, 2026):
            g = games[games.season.eq(t)]
            actual = display.rookie_games(g, 17)
            assert actual == display.rookie_games(g, 14)
            full = (
                g[g.position.eq("RB")].groupby("player_id")[score].agg(["size", "sum"])
            )
            for i, v in full.iterrows():
                if i not in players.index or players.at[i, "rookie_season"] != t:
                    continue
                rnd = players.at[i, "draft_round"]
                if pd.isna(rnd) and pd.notna(players.at[i, "draft_pick"]):
                    continue
                pair = [
                    display.caution(
                        t,
                        t,
                        None if pd.isna(rnd) else int(rnd),
                        u["size"],
                        u["sum"],
                        om.LV[score]["RB"],
                    )
                    for u in [actual.get(i, {"size": 0, "sum": 0}), v]
                ]
                note(
                    "RB frozen vs full flag",
                    f"{players.at[i, 'display_name']} {t}",
                    *[float(x == "high") for x in pair],
                )
        for test, rows in changes.items():
            a = np.array([r[0] for r in rows])
            worst, name, u, v = max(rows)
            results.append(
                {
                    "lg": lg,
                    "test": test,
                    "n": len(rows),
                    "changed": (a > 1e-8).sum(),
                    "p95": np.quantile(a, 0.95),
                    "maximum": worst,
                    "example": name,
                    "start": u,
                    "end": v,
                }
            )
    pd.DataFrame(results).to_csv(
        Path(__file__).with_name("thresholds.csv"), index=False, float_format="%.5f"
    )


if __name__ == "__main__":
    main()
