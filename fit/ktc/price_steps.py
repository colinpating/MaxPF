"""What builds each NFL player's price: a typical player at his position who scores what he does, then his own age, draft
pick, catches, games and this season against last, one at a time. The Desk draws it on his page.

Every step is the live forecast (one_method.py) asked about a player with some inputs swapped, so each one shows what the
model gives him for being unlike the typical player. Typical is the middle value among the 60 player-seasons at his position
since 2015 that scored closest to him. Then come the parts one_method.py adds after the forecast: a young quarterback's
starting job, a young back's rushing profile, the draft estimate, the cut when his own team has moved on from him (team_signs.py)
and the one for a quarterback who won't start next season (next_starters.py). The last step has to be the published price.

Changes no price. Runs after one_method.py has written both files.

usage: python3 price_steps.py <work dir>      reads dynasty_title*.csv and prospect_recent.csv, writes price_steps.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

K = Path(__file__).resolve().parent
sys.path[:0] = [str(K), str(K.parents[1])]
import nflweek
import one_method as om

SWAPS = (("age", "exp"), ("pick",), ("rec",), ("g", "prev", "n", "avail"), ("now", "last"))
NEAR, SINCE = 60, 2015
W = 1.08 ** -np.arange(5)


def typical(pool, players):
    """The same players with the middle inputs of those who scored about as much, and no change from one season to the next."""
    out = players.copy()
    for pos, mine in players.groupby("pos"):
        peers = pool[pool.pos == pos]
        near = np.argsort(np.abs(mine.ppg.to_numpy()[:, None] - peers.ppg.to_numpy()), axis=1, kind="stable")[:, :NEAR]
        for c in ("age", "exp", "pick", "rec", "g", "prev", "n", "avail"):
            if (pos, c) == ("QB", "rec"):       # a trick-play catch says nothing about him
                continue
            out.loc[mine.index, c] = np.median(peers[c].to_numpy(float)[near], axis=1)
    return out.assign(now=players.ppg, last=players.ppg)


def swapped(players, usual):
    """The typical player, then the same with each group of his own inputs put back."""
    steps = [usual]
    for group in SWAPS:
        steps.append(steps[-1].assign(**{c: players[c] for c in group}))
    return steps


def build(league, folder, raw, week, jobs, moves):
    from fit.ev.runtime import apply

    csv = pd.read_csv(folder / ("dynasty_title" + ("_1qb" if league == "1qb" else "") + ".csv"))
    board = pd.read_csv(folder / "prospect_recent.csv")
    # The panel reads only player metadata. Use the published years below as the final check.
    B, whole = om.panel(week, csv, expanded=True, prospects=board)
    B = om.pricing_panel(B, board)
    r = om.RULE[league][0]
    names = {r: "ppg", "now" + r: "now", "last" + r: "last"}
    one = B[B.h == 1].rename(columns=names)
    players = one[(one.t == om.NOW) & (one.g + one.prev >= om.MIN_GAMES)].reset_index(drop=True)
    steps = swapped(players, typical(one[one.t.between(SINCE, om.NOW) & (one.g + one.prev >= 8)], players))
    asked = pd.concat([s.assign(player_id=s.player_id + f"|{j}", h=h) for j, s in enumerate(steps) for h in range(1, 6)],
                      ignore_index=True).rename(columns={v: k for k, v in names.items()})
    P, fifth = om.project(pd.concat([B, asked], ignore_index=True), league, with_fifth=True, jobs=jobs)
    k, small = om.rate(whole, league), om.SMALL[league]
    # The typical player's age sets his career step as well. |j is a swapped row, no suffix the player himself.
    own = B[(B.t == om.NOW) & (B.h == 1)][["player_id", "pos", "age"]]
    ages = pd.concat([own, *[s.assign(player_id=s.player_id + f"|{j}")[["player_id", "pos", "age"]] for j, s in enumerate(steps)]])
    ages = ages.set_index("player_id").loc[P.index]
    beta = ages.pos.map(small).to_numpy()
    V = P.to_numpy() * k
    V = V * (1 + beta[:, None] * np.clip(1 - V / 2, 0, None))
    rows = fifth.loc[P.index].reset_index().assign(age=ages.age.to_numpy() + 1, pos=ages.pos.to_numpy(), par=P.iloc[:, -1].to_numpy(),
                                                   k=k, beta=beta, live=V @ W)
    rows["player_id"] = rows.player_id.str.split("|").str[0]
    scale, _ = om.extend_prices(league, rows)
    V = pd.DataFrame(om.nfl_price(league, V, scale), index=P.index, columns=om.YEARS)
    ids = players.player_id
    path = np.column_stack([37 * (V.loc[ids + f"|{j}"].to_numpy() @ W) for j in range(len(steps))])
    himself = V.loc[ids].reset_index().assign(pos=players.pos, method="one")
    job = 37 * (himself[om.YEARS].to_numpy() @ W)
    apply(himself, om.YEARS, league, k, pd.Series(np.asarray(scale), index=P.index).loc[ids].to_numpy(), moves)
    role = 37 * (himself[om.YEARS].to_numpy() @ W)
    final = csv.set_index("player_id").loc[ids]
    price = 37 * (final[om.YEARS].to_numpy() @ W)
    listed = "before_" + om.YEARS[0] in final                  # what he was worth before the starters list
    before = final[["before_" + y if listed else y for y in om.YEARS]].to_numpy()
    team = 37 * (before @ W)
    draft = 37 * (before / final[["keep_next"] + ["keep_later"] * 4].to_numpy() @ W)          # and before his team moved on
    settled = final.prior_weight.isna().to_numpy()
    if not np.allclose(role[settled], draft[settled], atol=0.5):
        raise ValueError(f"{league}: the last step isn't the published price")
    usual, out = steps[0], {}
    for i, p in players.iterrows():
        row = dict(s=[round(float(v)) for v in path[i]], i=[round(float(p[c]), 1) for c in ("ppg", "age", "pick", "rec", "g", "prev", "now", "last")],
                   u=[round(float(usual[c][i]), 1) for c in ("age", "pick", "rec")])
        at = path[i, -1]
        for name, value in (("job", job[i]), ("role", role[i]), ("draft", draft[i]), ("team", team[i]), ("out", price[i])):
            if abs(value - at) >= 0.5 or (name == "draft" and not settled[i]):
                row[name] = round(float(value))
            at = value
        if "team" in row:
            him = final.loc[p.player_id]
            row["why"] = [him.first_team if him.moved else None, him.team if isinstance(him.rival, str) else None,
                          him.rival if isinstance(him.rival, str) else None]
        out[p.player_id] = row
    return out


def main():
    from fit.ev.runtime import adjustments

    folder, raw = Path(sys.argv[1]), om.RAW
    week = nflweek.evidence_week(raw, om.NOW)
    jobs, moves = om.starters(week), adjustments(raw, om.NOW, week)
    out = dict(week=week, **{lg: build(lg, folder, raw, week, jobs, moves) for lg in om.RULE})
    (folder / "price_steps.json").write_text(json.dumps(out, separators=(",", ":"), allow_nan=False) + "\n")
    print("price steps for", ", ".join(f"{len(out[lg])} players ({lg})" for lg in om.RULE))


if __name__ == "__main__":
    main()
