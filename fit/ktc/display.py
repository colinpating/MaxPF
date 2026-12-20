"""Display metadata for Desk and the public prospect dashboard. No price changes.

Run after the NFL fits. The saved sidecar allows offline Desk rebuilds without
the NFL cache. A blend is joined by actual NFL draft year and overall pick.
"""

import json
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from one_method import LV, RULE, NOW, RAW
from recal import discount


def caution(entry, season, rnd, games, points, level):
    """PR 38, retention study 4. The measured outcome covers NFL years 2–3."""
    if entry not in (season, season - 1):
        return None
    if rnd in (1, 2, 3):
        return "low"
    if (rnd is None or rnd >= 4) and games >= 8 and points > games * level:
        return "high"
    return None


# A display guard, not a price correction. gap = KTC - the usual quote
# for veterans with this projected value. Compare to the market denominator.
def above_market(ktc, gap):
    return ktc is not None and ktc > 0 and gap is not None and -gap * 5 >= ktc


def rookie_games(weekly, cutoff):
    rows = weekly.loc[
        (weekly.position == "RB") & (weekly.season_type == "REG") & weekly.week.between(1, min(14, cutoff))
    ].copy()
    if rows.duplicated(["player_id", "week"]).any():
        raise ValueError("Duplicate RB player week")
    rows["points"] = (rows.fantasy_points_ppr.fillna(0) - 0.5 * rows.receptions.fillna(0)).clip(lower=0)
    return rows.groupby("player_id").points.agg(["size", "sum"]).to_dict("index")


def generate(directory):
    snapshot = json.loads((directory / "roster_titles.json").read_text())
    week = snapshot["week"]
    stats = {}
    for y in (NOW - 1, NOW):
        weekly = pd.read_parquet(Path(RAW, f"stats_player_week_{y}.parquet"))
        stats[y] = rookie_games(weekly, week if y == NOW else 14)
    info = pd.read_parquet(Path(RAW, "players.parquet")).drop_duplicates("gsis_id")
    backs = info[info.position.eq("RB") & info.rookie_season.isin(stats)]
    recent = pd.read_csv(directory / "prospect_recent.csv").set_index("player_id")
    if not recent.index.is_unique:
        raise ValueError("Duplicate NFL identity in prospect prices")
    result = {"season": NOW, "week": week, "built": snapshot["built"]}
    for lg, suffix in (("sf", ""), ("1qb", "_1qb")):
        levels = LV[RULE[lg][0]]
        flags, blends = {}, {}
        for r in backs.itertuples():
            entry = int(r.rookie_season)
            score = stats[entry].get(r.gsis_id, {"size": 0, "sum": 0})
            if pd.isna(r.draft_round) and pd.notna(r.draft_pick):
                continue  # missing round is not evidence of going undrafted
            rnd = None if pd.isna(r.draft_round) else int(r.draft_round)
            flag = caution(entry, NOW, rnd, score["size"], score["sum"], levels["RB"])
            if flag:
                flags[r.gsis_id] = flag
        values = pd.read_csv(directory / f"dynasty_title{suffix}.csv")
        # The fit stores *undiscounted* annual payouts. As in roster_titles,
        # one_method rows bypass legacy recalibration, then get the time discount.
        active = values[values.prior_weight.notna()]
        if not active.method.eq("one").all():
            raise ValueError("Unexpected blend pricing method")
        for player in discount(active).itertuples():
            prior = recent.loc[player.player_id]
            key = f"{int(prior.draft_class)}-{int(prior.pick)}"
            if key in blends or prior.pick != player.pick:
                raise ValueError("Check draft identity for the current price")
            blends[key] = round(sum(round(float(getattr(player, f"t{y}")), 2)
                                    for y in range(NOW + 1, NOW + 6)), 2)
        (league,) = [x for x in snapshot["leagues"] if x["key"] == lg]
        for p in league["players"]:
            if p.get("src") == "blend" and blends[f"{p['cls']}-{p['pick']}"] != round(sum(p["t"]), 2):
                raise ValueError("Current quote differs from Redux")
        # Use the same rounded KTC gaps as Redux. Keep the small-sample
        # warning about later picks independent of the early-back screen.
        hidden = []
        for p in league["players"]:
            if p["p"] != "RB" or p.get("src") != "blend" or not above_market(p.get("k"), p.get("gap")):
                continue
            ids = recent.index[(recent.draft_class == p["cls"]) & (recent.pick == p["pick"])]
            pid, = ids
            if flags.get(pid) == "low":
                del flags[pid]
                hidden.append(f"{p['cls']}-{p['pick']}")
        result[lg] = {"levels": levels, "blends": blends, "flags": flags, "hiddenRB": sorted(hidden)}
    (directory / "display.json").write_text(json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]))
