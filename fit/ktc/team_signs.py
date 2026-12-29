"""Mark a player down when his own team has moved on from him. All year, with no list to keep.

Two signs our forecast can't see, both read from NFL rosters and the draft:
  moved   he isn't with the team he started with.
  rival   for backs and quarterbacks, his team drafted another one early after he came into the league, and still has him. It did
          nothing at tight end, and at receiver it hung on where the line between picks was drawn. Full for a first-rounder, then
          less with every pick, down to nothing at pick 96. It holds for two seasons, since the players it hits kept returning less
          than our price even once they had a season together in their stats, and is gone by the end of the fourth.
          With two such picks the bigger cut counts, and an extension from his own team since the pick cancels it.
He keeps KEEP of his price for each sign, the first number for next season and the second for the four after it. The numbers and
their test are in fit/versus_ktc/own_team.py. NFL_SCALE in one_method.py gives every player back what the signs take out in total,
fixed, so one player's trade never moves another's price.

one_method.py and reprice.py call this. After a refresh, usage: python3 team_signs.py WORK_DIR PUBLISHED_DIR
Writes WORK_DIR/team_signs.txt, who gained or lost a sign since the published prices.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

KEEP = {"sf": dict(moved=(.86, .63), rival=(.69, .41)), "1qb": dict(moved=(.85, .61), rival=(.58, .38))}      # own_team.json, factors
FULL, GONE = 32, 96                       # the last pick with the whole cut and the first with none
HOLD, FADE = 2, 4                         # seasons it holds and seasons it lasts
HORIZON, FLOOR = 5, 20                    # seasons in a price, dollars to list
POS = ("QB", "RB")                        # where a rival counts
CODES = {"OAK": "LV", "SD": "LAC", "STL": "LA", "SL": "LA", "LAR": "LA", "JAC": "JAX", "WSH": "WAS", "ARZ": "ARI", "BLT": "BAL", "CLV": "CLE",
         "HST": "HOU"}
NAMES = dict(zip("Cardinals Falcons Ravens Bills Panthers Bears Bengals Browns Cowboys Broncos Lions Packers Texans Colts Jaguars Chiefs Raiders Chargers "
                 "Rams Dolphins Vikings Patriots Saints Giants Jets Eagles Steelers 49ers Seahawks Buccaneers Titans Commanders Redskins Washington".split(),
                 "ARI ATL BAL BUF CAR CHI CIN CLE DAL DEN DET GB HOU IND JAX KC LV LAC LA MIA MIN NE NO NYG NYJ PHI PIT SF SEA TB TEN WAS WAS WAS".split()))


def rosters(raw, last):
    """Every weekly regular-season roster since 2008, oldest first, with one code a team."""
    files = [Path(raw) / f"roster_weekly_{t}.parquet" for t in range(2008, last + 1)]
    if not files[-1].exists():               # nflverse starts a season's file in September
        files.pop()
    d = pd.concat([pd.read_parquet(f, columns=["season", "week", "game_type", "gsis_id", "team", "status"]) for f in files])
    d = d[(d.game_type == "REG") & d.gsis_id.notna()].sort_values(["season", "week"], kind="stable")
    return d.assign(team=d.team.replace(CODES))


def people(raw):
    p = pd.read_parquet(Path(raw) / "players.parquet").dropna(subset=["gsis_id"]).drop_duplicates("gsis_id").set_index("gsis_id")
    return p.assign(position=p.position.replace("FB", "RB"))


def extensions(raw):
    """The team and year of every contract extension, by player id. OverTheCap gives the year, not the date."""
    c = pd.read_parquet(Path(raw) / "contracts.parquet", columns=["gsis_id", "contract_history"]).dropna().drop_duplicates("gsis_id")
    out = {}
    for i, deals in zip(c.gsis_id, c.contract_history):
        seen = set()
        for x in deals:
            deal = x["year_signed"], x["total"]
            if x["contract_type"] == "Extension" and pd.notna(x["year_signed"]) and deal not in seen:       # a trade repeats the deal under the new team
                out.setdefault(i, []).append((NAMES[x["team"]], int(x["year_signed"])))
            seen.add(deal)
    return out


def left(drafted, pick, season, week):
    """How much of the second sign a pick is worth: 1 for a first-rounder in his first HOLD seasons, 0 from pick GONE on or once he
    has been in the league for FADE."""
    time = np.clip((FADE - (season - np.asarray(drafted, float) + min(week, 17) / 17)) / (FADE - HOLD), 0, 1)
    return np.nan_to_num(time * np.clip((GONE - np.asarray(pick, float)) / (GONE - FULL), 0, 1))


def rivals(ids, positions, entered, now, first, players, season, clock, deals):
    """The early pick at each player's position who counts most against him: drafted by his team after he arrived, and still there.

    entered is each player's first season. now and first are everyone's team today and the first one he was with, by id. season is the
    last draft and contract year to count, clock the (season, week) for left(), and deals comes from extensions().
    Returns his id and draft year, how much of the sign is left, and whether an extension has cancelled one."""
    p = players[(players.draft_pick < GONE) & (players.draft_year <= season) & players.position.isin(POS)]
    p = p[p.index.map(now).to_numpy() == p.index.map(first).to_numpy()]
    theirs = {}
    for i, year, pos, size in zip(p.index, p.draft_year, p.position, left(p.draft_year, p.draft_pick, *clock)):
        if size > 0:
            theirs.setdefault((now[i], pos), []).append((size, int(year), i))
    out = []
    for i, pos, came in zip(ids, positions, entered):
        team = now.get(i)
        newer = [x for x in theirs.get((team, pos), []) if x[2] != i and pd.notna(came) and x[1] > came]
        still = [x for x in newer if not any(t == team and x[1] <= year <= season for t, year in deals.get(i, ()))]
        size, year, who = max(still, default=(0., np.nan, None))
        out.append((who, year, size, len(still) < len(newer)))
    return pd.DataFrame(out, columns=["rival", "drafted", "left", "extended"], index=pd.Index(ids))


def read(raw, ids, positions, season, week):
    """Both signs for these players today. A player nobody has on a roster keeps his last team."""
    p, r = people(raw), rosters(raw, season)
    # A rookie is on no weekly roster until September. His draft team stands in.
    first = {**p.draft_team.replace(CODES).dropna().to_dict(), **r.groupby("gsis_id").team.first().to_dict()}
    last = {**r.groupby("gsis_id").team.last().to_dict(), **p.latest_team.replace(CODES).dropna().to_dict()}
    gone = p.status.isin(["CUT", "RET"]) | (p.last_season < season - (week == 0))          # released, retired or out of the league
    d = rivals(ids, positions, p.rookie_season.reindex(ids), last, first, p[~gone], season + 1, (season, week), extensions(raw))
    d.insert(0, "first_team", [first.get(i) for i in ids])
    d.insert(1, "team", [last.get(i) for i in ids])
    d["moved"] = d.first_team.notna() & d.team.notna() & (d.first_team != d.team)
    d["rival"] = d.rival.map(p.display_name)
    return d


def keep(signs, league):
    """What each player keeps of every season in his price, one row a player."""
    out = np.ones((len(signs), HORIZON))
    for name, size in (("moved", signs.moved.to_numpy(float)), ("rival", signs.left.to_numpy(float))):
        one, later = KEEP[league][name]
        out *= 1 - size[:, None] * (1 - np.array([one] + [later] * (HORIZON - 1)))
    return out


def why(row):
    """His signs in words."""
    return ", ".join([f"{row.first_team} → {row.team}"] * bool(row.moved) + [f"{row.team} drafted {row.rival}"] * isinstance(row.rival, str))


def changes(new, old, dollars):
    """Everyone worth FLOOR or more who has a new team, a new rival or an extension that cancels one since the published prices."""
    was, now = old.set_index("player_id").reindex(new.player_id), new.set_index("player_id")
    team, rival = ((now[c].fillna("") != was[c].fillna("")).to_numpy() for c in ("team", "rival"))
    paid = (now.extended & ~was.extended.eq(True)).to_numpy()
    known = new.player_id.isin(old.player_id).to_numpy()
    rows = new.rename(columns={"name": "who"}).assign(paid=paid)[(team | paid | rival & now.rival.notna().to_numpy()) & known & (dollars(new) >= FLOOR)]
    return [f"{r.who} ({why(r) or (f'{r.team} extended him' if r.paid else f'back with {r.team}')})" for r in rows.itertuples()]


def main():
    from one_method import YEARS
    work, published = Path(sys.argv[1]), Path(sys.argv[2])
    new, old = (pd.read_csv(folder / "dynasty_title.csv") for folder in (work, published))
    lines = changes(new, old, lambda d: 37 * d[YEARS].fillna(0).to_numpy() @ 1.08 ** -np.arange(HORIZON)) if "rival" in old else []
    text = f"## New teams and rivals\n{', '.join(lines)}\n" if lines else ""
    (work / "team_signs.txt").write_text(text)
    print(text or "team signs: nobody new")


if __name__ == "__main__":
    main()
