"""Research only. Play five linked fantasy seasons with today's rosters and pick rights.

Run from MaxPF using the CLI below. See five_seasons.md for assumptions and checks.
"""
import argparse
from dataclasses import dataclass, replace
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from maxpf import model, nextseason as ns, sim
from maxpf.lineup import best_and_started, count_vectors

KTC = ROOT / "fit" / "ktc"
POS = ("QB", "RB", "WR", "TE", "K", "DEF")
YEARS = 5


class Careers:
    """One row per historical player and anchor year. Sample whole careers, not independent years."""

    def __init__(self, fmt, draft):
        stats = pd.read_csv(KTC / f"replay_title_odds_{fmt}.csv")
        if stats.season.max() != 2025:
            raise ValueError("Revisit coverage and cutoff when the replay sample changes")
        draft = draft[draft.position.isin(POS[:4])].copy()
        # Keep the missing-ID selections too. They have no recorded fantasy output.
        draft["gsis_id"] = draft.gsis_id.fillna("missing-" + draft.index.to_series().astype(str))
        draft = draft.drop_duplicates("gsis_id").set_index("gsis_id")
        hist = stats.set_index(["pid", "season"])[["pts", "g"]]
        # Include a missed year following a recorded season, so a missed season
        # in 2027 need not force permanent retirement. No right-censored careers.
        anchors = stats[["pid", "season", "pos"]].copy()
        missed = anchors.assign(season=anchors.season + 1)
        rookies = draft.reset_index().rename(columns={"gsis_id": "pid", "position": "pos"})
        rows = pd.concat([anchors, missed, rookies[["pid", "season", "pos"]]])
        rows = rows[rows.season.between(2015, 2021)].drop_duplicates(["pid", "season"]).reset_index(drop=True)
        def at(h):
            key = pd.MultiIndex.from_arrays([rows.pid, rows.season + h])
            return hist.reindex(key).fillna(0).to_numpy(float)
        path = np.stack([at(h) for h in range(YEARS)], axis=1)
        self.games = path[:, :, 1].astype(int)
        self.ppg = np.maximum(0., path[:, :, 0]) / np.maximum(1, self.games)
        self.pos = rows.pos.map(POS.index).to_numpy()
        self.pick = rows.pid.map(draft.pick).fillna(300).to_numpy()
        self.age = (rows.pid.map(draft.age) + rows.season - rows.pid.map(draft.season)).to_numpy()
        self.rookie = (rows.season == rows.pid.map(draft.season)).to_numpy()
        prev = at(-1)
        self.form = np.where(self.games[:, 0] > 0, self.ppg[:, 0], prev[:, 0] / np.maximum(prev[:, 1], 1))
        self.classes = class_templates(fmt)
        self.trees = {}

    def match(self, pos, source, level, games, attribute, random):
        """Match veterans on age, rookies on draft slot. No future stats in distance."""
        idx = np.flatnonzero(self.pos == pos)
        if source == "vet":
            idx = idx[np.isfinite(self.age[idx]) & ~self.rookie[idx]]
            x, y = self.age[idx] / 2, attribute / 2
        else:
            idx = idx[self.rookie[idx]]
            x, y = np.log1p(self.pick[idx]), np.log1p(attribute)
        targets, pool = [y], [x]
        if source != "new":
            scale = 3.5 if pos == 0 else 2.5
            targets += [level / scale, games / 5]
            pool += [self.form[idx] / scale, self.games[idx, 0] / 5]
        key = pos, source
        if key not in self.trees:
            self.trees[key] = cKDTree(np.column_stack(pool))
        k = min(len(idx), 10)
        _, nearest = self.trees[key].query(np.column_stack(targets), k=k)
        return idx[nearest.reshape(len(random), k)[np.arange(len(random)), (random*k).astype(int)]]


def class_templates(fmt):
    data = pd.read_csv(KTC / "rookie_ranks_2021-2025.csv")
    ranked = data[(data.league == fmt) & data["rank"].notna()].sort_values("rank")
    groups = list(ranked.groupby("season"))
    size = min(len(d) for _, d in groups)
    for _, d in groups:
        if not np.array_equal(d["rank"], np.arange(1, len(d)+1)):
            raise ValueError("A rookie board has duplicate or missing ranks")
    pos = np.stack([d.pos.map(POS.index).values[:size] for _, d in groups])
    pick = np.stack([d.pick.fillna(300).values[:size] for _, d in groups])
    return pos, pick


def future_draft(L, slot, classes, rng):
    """Assign picks to ORIGINAL team columns in each round. Ownership is applied separately."""
    n, teams = slot.shape
    pos, pick = classes
    size = pos.shape[1]
    if teams * L.draft_rounds > size or getattr(L, "draft_type", "linear") != "linear":
        raise ValueError("Requires linear draft covered by the historical boards")
    if not np.all(np.sort(slot, axis=1) == np.arange(1, teams + 1)):
        raise ValueError("Invalid draft order")
    year = rng.integers(len(pos), size=(n, 1))
    ranks = np.arange(1, size+1)
    board = np.argsort(ranks + rng.standard_normal((n, size)) * (1.5 + .2*ranks), axis=1)
    index = np.hstack([slot - 1 + r*teams for r in range(L.draft_rounds)])
    chosen = np.take_along_axis(board, index, axis=1)
    return pos[year, chosen], pick[year, chosen]


def rights(L, season):
    return np.array([L.picks.get((season, r, orig), orig)
                     for r in range(1, L.draft_rounds+1) for orig in range(len(L.teams))])


@dataclass
class Assets:
    owner: np.ndarray  # fixed over paths, even when a traded pick lands in different slots
    pos: np.ndarray
    career: np.ndarray
    anchor: int
    prior: np.ndarray
    floor: np.ndarray  # positive only for waiver placeholders and K/DEF

    def levels(self, history, h):
        offset = h - self.anchor
        rate = history.ppg[self.career, offset]
        games = history.games[self.career, offset]
        fixed = self.floor > 0
        return np.where(fixed, self.floor, rate), np.where(fixed, 16, games)


def sample(history, source, owner, pos, attr, prior, games, rng, anchor=0, floor=None):
    ids = np.zeros(pos.shape, int)
    draws = rng.random(pos.shape)
    floor = np.zeros_like(prior) if floor is None else floor
    for p in range(4):
        mask = (pos == p) & (floor == 0)
        if mask.any():
            ids[mask] = history.match(p, source, prior[mask], games[mask], attr[mask], draws[mask])
    return Assets(owner, pos, ids, anchor, prior, floor)


def first_assets(L, players, log, slot, board, own, me, seed, history, rng):
    points, played = (np.vstack(x) for x in zip(*log))
    n, teams = slot.shape
    ages = {r["pid"]: r["age"] for r in L.raw}
    keep = [i for i, p in enumerate(players) if p.draws is None]
    vets = [players[i] for i in keep]
    def tile(values):
        return np.tile(values, (n, 1))
    pos = tile([POS.index(p.pos) for p in vets])
    owner = np.array([p.owner for p in vets])
    age = tile([(ages.get(p.pid) or 26)+1 for p in vets]).astype(float)
    age[~np.isfinite(age)] = 27
    floor = tile([max(.01, p.level) if p.nfl_team == "WAIVER" or p.pos in POS[4:] else 0. for p in vets])
    games = played[:, keep]
    prior = (points[:, keep] + 5*tile([p.level for p in vets])) / (games + 5)
    old = sample(history, "vet", owner, pos, age, prior, games, rng, floor=floor)
    # Recover each draft pick even when a rookie had zero games (no nonzero Player column).
    draft = ns.RookieDraft(L, slot, board, own, me, np.random.default_rng(seed))
    if draft.rounds != L.draft_rounds:
        raise ValueError("The prospect board must cover the full draft")
    picks = np.empty((n, teams*L.draft_rounds), int)
    for r, orig, _, who, _ in draft.picks():
        picks[np.arange(n), teams*(r-1) + orig] = who
    pos = draft.board.pos.map(POS.index).values[picks]
    attr = draft.board.proj_pick.fillna(300).values[picks]
    games = np.zeros_like(picks)
    pts = np.zeros_like(picks, float)
    for i, p in enumerate(players):
        if p.draws is None:
            continue
        _, rd, orig = p.nfl_team.split(".")
        j = teams*(int(rd)-1) + int(orig)
        games[:, j] += played[:, i]
        pts[:, j] += points[:, i]
    pre = rookie_prior(L, pos, attr)
    new = sample(history, "rookie", rights(L, L.season+1), pos, attr,
                 (pts + 4*pre)/(games+4), games, rng)
    return [old, new]


def rookie_prior(L, position, picks):
    picks = np.clip(np.rint(picks), 1, 299)
    level = np.zeros_like(picks, float)
    for j, pos in enumerate(POS[:4]):
        m = L.M_now.get(pos, L.M[pos])
        for b in model.params()["rookie_by_pick"][pos]:
            mask = (position == j) & (picks >= b["from"]) & (picks <= b["to"])
            level[mask] = m*b["ratio"]
    if not (level > 0).all():
        raise ValueError("Unmapped NFL draft slot")
    return level

def weekly(pos, rates, games, prior, pool, rng, weeks):
    """Use the sampled year's games and rate to generate outcomes. Managers only see earlier weeks."""
    shape = (*rates.shape, weeks)
    order = rng.random(shape, dtype=np.float32).argsort(axis=2).argsort(axis=2)
    active = order < np.minimum(games, weeks-1)[:, :, None]
    u = rng.random(shape, dtype=np.float32)
    scores = np.zeros_like(u)
    for j, p in enumerate(POS):
        # Four groups keep weekly scatter appropriate to the realized scoring level.
        scale = pool.get(p, 1.)
        groups = np.clip(np.floor(rates/scale*2), 0, 3) if j < 4 else np.zeros_like(rates)
        for band in range(4 if j < 4 else 1):
            mask = (pos == j) & (groups == band)
            if not mask.any():
                continue
            table = model.scatter_table(p, (band+.5)/2) if j < 4 else model.noise_table(p, 1)
            scores[mask] = (rates[mask, None] * np.interp(u[mask], np.linspace(0, 1, len(table)), table)
                            / max(.01, (table[1:] + table[:-1]).mean() / 2))
    scores *= active
    total = scores.cumsum(axis=2)
    played = active.cumsum(axis=2)
    estimate = ((prior[:, :, None]*5 + total - scores) / (5 + played - active)) * active
    new_prior = (5*prior + total[:, :, -1]) / (5+played[:, :, -1])
    return scores, estimate.astype(np.float32), new_prior


def lineups(slots, owner, pos, scores, estimate, teams):
    """Pack by position per path. A pick column can contain a different position in each draft."""
    n, _, weeks = scores.shape
    best = np.zeros((n, weeks, teams), np.float32)
    started = np.zeros_like(best)
    for t in range(teams):
        cols = np.flatnonzero(owner == t)
        mask = pos[:, cols]
        pieces, expected, indices, offset = [], [], {}, 0
        for j, p in enumerate(POS):
            rows, player = np.where(mask == j)
            count = np.bincount(rows, minlength=n)
            width = int(count.max())
            if not width:
                continue
            index = np.arange(len(rows)) - np.repeat(count.cumsum() - count, count)
            actual = np.zeros((n, weeks, width), np.float32)
            forecast = np.zeros_like(actual)
            actual[rows, :, index] = scores[rows, cols[player]]
            forecast[rows, :, index] = estimate[rows, cols[player]]
            pieces.append(actual)
            expected.append(forecast)
            indices[p] = np.arange(offset, offset+width)
            offset += width
        have = {p: len(ix) for p, ix in indices.items()}
        combos = count_vectors(slots, have)
        best[:, :, t], started[:, :, t] = best_and_started(
            np.concatenate(pieces, axis=2), np.concatenate(expected, axis=2), indices, slots, combos)
    return best, started


def later_year(L, assets, h, n, seed, batches):
    team_count = len(L.teams)
    reg = list(range(1, L.reg_end+1))
    po = L.sim.playoff_rounds
    weeks = reg + [w for r in po for w in r]
    if len(set(weeks)) != 17 or len(weeks) != 17:
        raise ValueError("This research runner requires a 17-week fantasy season")
    owner = np.concatenate([a.owner for a in assets])
    pool = {p: L.M_now.get(p, L.M[p]) for p in POS[:4]}
    teams = [sim.Team(t.rid, t.name) for t in L.teams]
    edges = np.linspace(0, n, batches+1).astype(int)
    parts = []
    for b, (start, stop) in enumerate(zip(edges, edges[1:])):
        rng = np.random.default_rng([seed, h, b, 1])
        section = slice(start, stop)
        positions = np.hstack([a.pos[section] for a in assets])
        prior = np.hstack([a.prior[section] for a in assets])
        rate, games = [np.hstack([v[section] for v in vs]) for vs in zip(*(a.current for a in assets))]
        pts, exp, updated = weekly(positions, rate, games, prior, pool, rng, len(weeks))
        k = 0
        for a in assets:
            a.prior[section] = updated[:, k:k+len(a.owner)]
            k += len(a.owner)
        mx, act = lineups(L.slots, owner, positions, pts, exp, team_count)
        calendar = sim.Season(weeks, reg, ns.round_robin(team_count, reg, rng), {}, L.playoff_teams, po,
                              median_win=L.sim.median_win, division=L.sim.division,
                              fifth_winner_first=L.sim.fifth_winner_first)
        parts.append(sim._finish(teams, calendar, mx, act, {w:i for i, w in enumerate(weeks)}, stop-start))
    return tuple(np.vstack([getattr(r, field) for r in parts]) for field in ("slot", "place", "playoffs", "maxpf"))


@dataclass
class Paths:
    slot: np.ndarray
    place: np.ndarray
    playoffs: np.ndarray
    maxpf: np.ndarray

    def outcomes(self, team):
        won = self.place[:, :, team] == 1
        return np.column_stack([won, won.any(axis=1), won.sum(axis=1), self.playoffs[:, :, team].sum(axis=1)])

    def summary(self, team):
        x = self.outcomes(team).mean(axis=0)
        return dict(title_by_year=x[:5].tolist(), at_least_one=float(x[5]), expected_titles=float(x[6]),
                    expected_playoffs=float(x[7]), playoff_by_year=self.playoffs[:, :, team].mean(axis=0).tolist(),
                    maxpf_by_year=self.maxpf[:, :, team].mean(axis=0).tolist())


def roll(L, slot, board, own, me, history, seed=1, batches=10, players=None, draft_league=None):
    """Rows stay paired. slot is the 2027 draft order from the current-season simulation."""
    n = len(slot)
    if L.season != 2026 or not 1 <= batches <= n:
        raise ValueError("Expected a 2026 starting roster and 1..n batches")
    if players is None:
        players = ns.build(L, slot, board, seed=seed, me=me, own=own)[0]
    log = []
    first = ns.simulate_next(L, players, n_sims=n, seed=seed, batches=batches, season_log=log)
    years = [(first.slot, first.place, first.playoffs, first.maxpf)]
    # A Redux swap transfers the 2027 selection drawn under the original policy.
    assets = first_assets(draft_league if draft_league is not None else L, players, log, slot, board, own, me, seed, history,
                          np.random.default_rng([seed, 0, 7]))
    if draft_league is not None:
        assets[1].owner = rights(L, L.season+1)
    for h in range(1, YEARS):
        rng = np.random.default_rng([seed, h, 7])
        pos, pick = future_draft(L, years[-1][0], history.classes, rng)
        assets.append(sample(history, "new", rights(L, L.season+1+h), pos, pick, rookie_prior(L, pos, pick),
                             np.zeros_like(pos), rng, anchor=h))
        for a in assets:
            a.current = a.levels(history, h)
        years.append(later_year(L, assets, h, n, seed, batches))
    result = Paths(*(np.stack(x, axis=1) for x in zip(*years)))
    if not np.all((result.place == 1).sum(axis=2) == 1):
        raise ValueError("Each league season must have exactly one champion")
    if not np.all(np.sort(result.slot, axis=2) == np.arange(1, len(L.teams)+1)):
        raise ValueError("A draft slot was lost or duplicated")
    return result


def offer(L, players, me, player_id, year, rd, original):
    """Sell one currently held future pick for a veteran after the current season."""
    if not (2028 <= year <= 2031 and 1 <= rd <= L.draft_rounds and 0 <= original < len(L.teams)):
        raise ValueError("Select an original team's pick in 2028–31")
    key = year, rd, original
    if L.picks.get(key, original) != me:
        raise ValueError("You do not own this pick")
    matches = [p for p in players if p.pid == player_id and p.draws is None and p.nfl_team != "WAIVER"]
    if len(matches) != 1 or matches[0].owner == me:
        raise ValueError("Select one rostered veteran on another team")
    import copy
    alt = copy.copy(L)
    alt.picks = dict(L.picks)
    alt.picks[key] = matches[0].owner
    return alt, [replace(p, owner=me) if p is matches[0] else p for p in players]


def compare(base, alt, team, batches):
    """Equal-size batches are the units for Monte Carlo errors, not individual seasons."""
    change = alt.outcomes(team) - base.outcomes(team)
    n = len(change)
    if batches < 2 or n % batches:
        raise ValueError("Use at least two equal batches for paired comparisons")
    means = change.reshape(batches, n//batches, -1).mean(axis=1)
    return dict(change=means.mean(axis=0).tolist(), mc_se=(means.std(axis=0, ddof=1)/np.sqrt(batches)).tolist())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", help="Path to hub maxpf/data/latest.json")
    parser.add_argument("draft", help="Path to nflverse draft_picks.csv")
    parser.add_argument("--league", choices=["sf", "1qb"], required=True)
    parser.add_argument("--sims", type=int, default=2000)
    parser.add_argument("--batches", type=int, default=20)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--buy", help="Sleeper veteran ID to acquire for a future pick")
    parser.add_argument("--sell", type=int, nargs=3, metavar=("YEAR", "ROUND", "ORIGINAL_TEAM_INDEX"))
    parser.add_argument("--trade", type=Path, help="Two-team Redux matchup JSON")
    parser.add_argument("--result", type=Path, help="Destination for a new paired result JSON")
    args = parser.parse_args()
    if bool(args.trade) != bool(args.result) or (args.trade and (args.buy or args.sell)):
        parser.error("Use --trade and --result together, separately from --buy and --sell")
    if args.trade and (args.batches < 2 or args.sims < args.batches or args.sims % args.batches):
        parser.error("Use two or more equal batches")
    if args.result and args.result.exists():
        parser.error("Choose a new result filename")
    if bool(args.buy) != bool(args.sell):
        parser.error("Provide both --buy and --sell, or neither")
    from maxpf.league import load
    from maxpf.sleeper import Sleeper
    snap = json.loads(Path(args.snapshot).read_text())
    d, = [x for x in snap["leagues"] if ("superflex" in x["slots"].lower()) == (args.league == "sf")]
    L = load(Sleeper(), d["id"])
    me = d["me"]
    if d["teams"] != [t.name for t in L.teams] or d["season"] != L.season:
        raise ValueError("Refresh the snapshot to match the current league")
    if bool(L.format.get("tep")) != (args.league == "sf"):
        raise ValueError("Use the two calibrated formats only")
    for pick in d["pick_owners"]:
        k = pick["season"], pick["round"], pick["from"]
        if L.picks.get(k, k[2]) != pick["owner"]:
            raise ValueError("Draft ownership changed since this snapshot")
    L.sim.fifth_winner_first = d["fifth_winner_first"]
    n, seed, batches = args.sims, args.seed, args.batches
    slot = sim.simulate(L.players, L.teams, L.slots, L.sim, n_sims=n, seed=seed).slot
    board = pd.read_csv(ROOT / "data/rookies_2027.csv")
    own = pd.read_csv(ROOT / "data/prospect_model_2027.csv")
    history = Careers(args.league, pd.read_csv(args.draft))
    players, _, notes = ns.build(L, slot, board, seed=seed, me=me, own=own)
    if "unavailable" in notes:
        raise RuntimeError(notes)
    print("Inputs", args.league, L.season, L.last_scored, seed, n, batches, notes, flush=True)
    if args.trade:
        from fit import redux_trade
        request = json.loads(args.trade.read_text(encoding="utf-8"))
        alternative, changed = redux_trade.apply(request, args.league, L, players)
    def run(league, roster):
        return roll(league, slot, board, own, me, history, seed, batches, roster)
    base = run(L, players)
    check = ns.simulate_next(L, players, n, seed=seed, batches=batches)
    for field in ("place", "playoffs", "slot", "maxpf"):
        np.testing.assert_array_equal(getattr(base, field)[:, 0], getattr(check, field))
    # Keep the league's drafting policy fixed, but report the team chosen in Redux.
    subject = request["team"] if args.trade else me
    print("Baseline", json.dumps(base.summary(subject)), flush=True)
    print("League mean MaxPF", base.maxpf.mean(axis=(0, 2)).round(1).tolist(), flush=True)
    if args.trade:
        traded = roll(alternative, slot, board, own, me, history, seed, batches, changed, draft_league=L)
        result = redux_trade.report(request, base, traded, batches, seed)
        with args.result.open("x", encoding="utf-8") as out:
            json.dump(result, out, allow_nan=False)
        print("Saved paired result", args.result)
    if args.buy:
        league, roster = offer(L, players, me, args.buy, *args.sell)
        traded = run(league, roster)
        print("Alternative", json.dumps(traded.summary(me)))
        print("Paired", json.dumps(compare(base, traded, me, batches)))


if __name__ == "__main__":
    main()

