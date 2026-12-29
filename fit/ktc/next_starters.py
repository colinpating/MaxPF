"""Mark down quarterbacks who won't start next season. Nothing changes until qb_starters.csv is here.

Our price can't see a job change until he plays again. The list can: one row a quarterback, with season, player_id, name,
week1 and note. week1 is yes, open or no. Only a no moves his price. He keeps KEEP of it, the first number for next season and
the second for the four after it, whatever his age or draft pick (fit/versus_ktc/fixes.py has the test). An open competition is
open for everyone in it, and a starter who is only hurt or suspended is a yes. The list ends by itself once next season's games are in.

usage: python3 next_starters.py WORK_DIR             after one_method.py, on both dynasty_title files
       python3 next_starters.py WORK_DIR --sheet     print every quarterback at $20 or more, ready to fill in
       python3 next_starters.py WORK_DIR --try LIST  print who a list would move, and change nothing
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

K = Path(__file__).resolve().parent
sys.path.insert(0, str(K))
from one_method import NOW, YEARS

LIST = K / "qb_starters.csv"
KEEP = {"sf": (.31, .41), "1qb": (.30, .38)}      # fit/versus_ktc/fixes.json, end_of_season, cut
FILES = {"sf": "dynasty_title.csv", "1qb": "dynasty_title_1qb.csv"}
BEFORE = ["before_" + y for y in YEARS]           # his prices without the list, kept beside the ones that use it
COLUMNS, ANSWERS = ["season", "player_id", "name", "week1", "note"], ("yes", "open", "no", "")
FLOOR = 20


def dollars(d, columns=YEARS):
    return 37 * d[columns].to_numpy(float) @ 1.08 ** -np.arange(len(columns))


def priced(d):
    """The quarterbacks the site prices. The rest have too few games."""
    return (d.pos == "QB") & (d.method == "one")


def read(path=LIST, season=NOW + 1):
    """Next season's list, or None when there isn't one or its season has started."""
    if not path.exists():
        return None
    d = pd.read_csv(path, dtype=str, keep_default_na=False)
    if list(d.columns) != COLUMNS or d.empty:
        raise ValueError(f"{path.name} needs the columns {', '.join(COLUMNS)}")
    d["week1"] = d.week1.str.strip().str.lower()
    bad = d[~d.week1.isin(ANSWERS) | d.player_id.duplicated(keep=False)]
    if len(bad) or d.season.nunique() != 1:
        raise ValueError(f"{path.name}: one season, one row a player, and yes, open or no: {bad.name.tolist()}")
    if int(d.season[0]) < season:
        print(f"starters list: {d.season[0]} is under way, so it no longer counts")
        return None
    if int(d.season[0]) > season:
        raise ValueError(f"{path.name} is for {d.season[0]}, not {season}")
    return d


def check(frame, jobs):
    """Every no has to be a quarterback in the price file. A wrong id would leave his price alone without a word."""
    known, plain = frame.set_index("player_id"), lambda s: re.sub(r"[^a-z]", "", str(s).lower())
    for r in jobs[jobs.week1 == "no"].itertuples():
        if r.player_id not in known.index or known.pos[r.player_id] != "QB" or plain(known.name[r.player_id]) != plain(r.name):
            raise ValueError(f"Not a quarterback we price: {r.name}, {r.player_id}")


def cut(frame, league, jobs):
    """frame's season values with the list applied. reprice.py uses it too, on a frame without names."""
    out = frame[YEARS].copy()
    if jobs is not None:
        first, later = KEEP[league]
        off = frame.player_id.isin(jobs.player_id[jobs.week1 == "no"]).to_numpy()
        out.loc[off] = out.loc[off].to_numpy() * ([first] + [later] * (len(YEARS) - 1))
    return out


def restored(d):
    """The file as one_method.py left it, so a second run starts from the same place."""
    if BEFORE[0] not in d:
        return d
    full = d.assign(**{y: d[b] for y, b in zip(YEARS, BEFORE)})
    rest = d.pos != "QB"
    # one_method.py run again since then rewrites everyone. Then the saved prices are the old ones.
    fresh = np.array_equal(d.loc[rest, YEARS].to_numpy(float), full.loc[rest, YEARS].to_numpy(float), equal_nan=True)
    return (full if fresh else d).drop(columns=BEFORE)


def moves(d, league, jobs):
    """Who the list marks down, from before to now, and who still needs an answer."""
    old, now = dollars(d, BEFORE), dollars(d)
    moved = d.assign(old=old, now=now)[old - now >= 1].sort_values("old", ascending=False)
    quiet = d[priced(d) & (old >= FLOOR) & ~d.player_id.isin(jobs.player_id[jobs.week1 != ""])]
    return (f"{'Super Dynasty' if league == 'sf' else 'Die Nasty'}: "
            + (", ".join(f"{r.name} ${r.old:.0f} → ${r.now:.0f}" for r in moved.itertuples(index=False)) or "nobody moves")
            + (f". No answer yet, so no change: {', '.join(quiet.name)}" if len(quiet) else ""))


def apply(folder, jobs, write=True):
    """Rewrite both files. Returns a few lines for the summary, or nothing without a list."""
    lines = []
    for league, name in FILES.items():
        raw = pd.read_csv(folder / name, float_precision="round_trip")
        d = restored(raw)
        if jobs is None:
            if d is not raw and write:
                save(d, folder / name)
            continue
        check(d, jobs)
        new = cut(d, league, jobs)
        d = d.join(d[YEARS].set_axis(BEFORE, axis=1)).assign(**{y: new[y] for y in YEARS})
        if write:
            save(d, folder / name)
        lines.append(moves(d, league, jobs))
    return "\n".join([f"## Not starting in {NOW + 1}", *lines]) + "\n" if lines else ""


def save(d, path):
    d["title3"], d["title5"] = d[YEARS[:3]].sum(axis=1, min_count=3).round(1), d[YEARS].sum(axis=1, min_count=5).round(1)
    d.sort_values("title5", ascending=False, kind="stable").to_csv(path, index=False)


def sheet(folder):
    """Every quarterback at $20 or more in either league, most expensive first."""
    price = {}
    for league, name in FILES.items():
        d = restored(pd.read_csv(folder / name))
        d = d[priced(d)].set_index("player_id")
        price[league] = pd.Series(dollars(d), d.index)
        price["name"] = d.name
    d = pd.DataFrame(price).fillna({"sf": 0, "1qb": 0})
    d = d[d[list(FILES)].max(axis=1) >= FLOOR].sort_values("sf", ascending=False).reset_index()
    note = [f"${a:.0f} Super Dynasty and ${b:.0f} Die Nasty" for a, b in zip(d.sf, d["1qb"])]
    return d.assign(season=NOW + 1, week1="", note=note)[COLUMNS]


def main():
    folder = Path(sys.argv[1])
    if "--sheet" in sys.argv:
        sheet(folder).to_csv(sys.stdout, index=False)
        return
    if "--try" in sys.argv:
        print(apply(folder, read(Path(sys.argv[sys.argv.index("--try") + 1])), write=False))
        return
    text = apply(folder, read())
    (folder / "next_starters.txt").write_text(text)
    print(text or "starters list: none, so no price changes")


if __name__ == "__main__":
    main()
