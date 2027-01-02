"""Season simulator: player levels and availability -> weekly scores -> each team's MaxPF and started score ->
head-to-head results, standings, playoff bracket -> rookie-draft order.

Draft order (Colin's leagues): teams that miss the playoffs pick first by regular-season MaxPF, lowest first; playoff
teams pick after them by playoff finish, champion last, except that the 5th-place game's winner picks before its loser
(Season.fifth_winner_first; the leagues decide it each year).
"""
from dataclasses import dataclass, field

import numpy as np

from . import model
from .roster import Limits, roster_masks
from .lineup import Slots, count_vectors, best_and_started


@dataclass
class Player:
    pid: str
    name: str
    pos: str
    nfl_team: str            # '' if not on an NFL team (he scores nothing)
    owner: int               # team index
    level: float             # expected league points per game when he plays
    rel_sd: float            # relative sd of his true level
    tier: int                # scatter tier (level vs the position average)
    p_first: float = 0.95    # chance he plays his next game
    run0: int = 0            # games already missed before the next one
    p_lost: float = 0.0      # chance he plays no games at all from here (used for preseason projections)
    draws: object = None     # optional per-simulation level (n_sims,), e.g. which rookie a draft pick becomes
    week_mult: dict = None   # optional {week: multiplier on the level}, e.g. from Sleeper's projection for the next game
    miss: float = None       # optional chance of missing a game after playing one (else the tier's), e.g. next season's
                             # from his own availability (nextmodel)
    fixed: dict = None       # optional {week: points}: what he already scored in a week under way (his game is final)
    avail_tier: int = None   # optional tier for the availability chain (else tier), e.g. a QB Sleeper projects to start
    miss_n: float = None     # games' worth behind his miss rate: each simulated season draws his own rate around it
                             # (model.miss_spread; None: the fitted prior's worth, e.g. own_miss's with his record
                             # added; 0: a fixed rate, e.g. next season's, which nextmodel fits to a share of games)
    taxi_eligible: bool = False
    draft_level: object = None  # selected rookie's preseason level before the no-games draw
    rookie_round: int = 0


@dataclass
class Team:
    rid: int
    name: str
    banked_maxpf: float = 0.0
    wins: float = 0.0
    losses: float = 0.0
    ties: float = 0.0
    pf: float = 0.0


@dataclass
class Season:
    weeks: list                       # weeks to simulate, in order
    reg_weeks: list                   # the regular-season weeks among them
    schedule: dict                    # regular-season week -> [(team index, team index), ...]
    byes: dict                        # NFL team -> set of weeks without a game
    playoff_teams: int
    playoff_rounds: list              # [[weeks of round 1], [weeks of round 2], ...]
    median_win: bool = False
    fixed_points: dict = field(default_factory=dict)   # week -> started points per team, for weeks already played
    division: list = None             # division of each team (Sleeper's roster setting); None if no divisions
    live: dict = field(default_factory=dict)   # week under way -> (points its starters have already scored, per team;
                                               # [player indices of its starters still to play], per team)
    final_week: int = None            # the NFL's final regular-season week (starters rest): its own availability
    fifth_winner_first: bool = True   # the 5th-place game's winner picks before its loser (Colin's leagues have usually
                                      # done this, but decide it each year; False: strictly by finish, 6th place first)
    pool: dict = None                 # position averages (the league's M): each QB, RB, WR and TE's game scatter is read
                                      # at his level / average (model.scatter_table); None: by tier
    swing_sd: float = 0.0             # season-wide swing in scoring: each simulated season multiplies every QB, RB, WR
                                      # and TE's level by one lognormal factor with this sd (model.season_swing)
    roster_limits: Limits = None
    learn_starters: bool = False     # enabled by simulate_next, never for banked or live weeks


@dataclass
class Result:
    teams: list
    n_sims: int
    slot: np.ndarray          # (n_sims, n_teams) draft pick, 1 = first
    maxpf: np.ndarray         # (n_sims, n_teams) regular-season MaxPF (banked + simulated)
    pf: np.ndarray            # (n_sims, n_teams) regular-season points for
    wins: np.ndarray          # (n_sims, n_teams)
    playoffs: np.ndarray      # (n_sims, n_teams) bool
    place: np.ndarray         # (n_sims, n_teams) playoff finish (0 if missed)
    week_maxpf: np.ndarray    # (n_teams, n_weeks) mean simulated MaxPF by week
    games: list = field(default_factory=list)   # regular-season games simulated, in week order: (week, team a, team b,
                                                # (n_sims,) bool a won, (n_sims,) bool tied), for playoff scenarios

    # Fractional wins split tied weekly prizes. Already banked weeks cancel
    # between scenarios. Playoff scores never count toward this award.
    high_wins: np.ndarray | None = None

    def slot_probs(self):
        n = len(self.teams)
        return np.stack([(self.slot == k + 1).mean(0) for k in range(n)], 1)    # (team, pick)


def bracket_order(B):
    order = [1]
    while len(order) < B:
        m = 2 * len(order)
        order = [x for s in order for x in (s, m + 1 - s)]
    return order


def _base_levels(players, s0, n):
    lvl = np.tile(np.array([p.level for p in players], np.float32), (n, 1))
    for i, p in enumerate(players):
        if p.draws is not None:
            lvl[:, i] = p.draws[s0:s0 + n]
    return lvl


def _true_levels(players, base, rng):
    sd = np.array([p.rel_sd for p in players])
    sig = np.sqrt(np.log1p(sd ** 2))
    z = rng.standard_normal(base.shape)
    return base * np.exp(sig[None, :] * z - sig[None, :] ** 2 / 2)


def _availability(players, season, rng, n, *, return_lost=False):
    """(n, n_weeks, n_players) bool: plays that week."""
    nw, npl = len(season.weeks), len(players)
    act = np.zeros((n, nw, npl), bool)
    run = np.tile(np.array([p.run0 for p in players]), (n, 1))
    first = np.ones((n, npl), bool)
    at = [p.tier if p.avail_tier is None else p.avail_tier for p in players]
    h = np.array([p.miss if p.miss is not None else model.availability(p.pos, t)['miss_after_play'] for p, t in zip(players, at)])
    h = _miss_draws(players, h, rng, n)                                                              # (n, npl)
    stay = np.array([model.availability(p.pos, t)['stay_out'] for p, t in zip(players, at)])        # (npl, 5)
    pf = np.array([p.p_first for p in players])
    lost = rng.random((n, npl)) < np.array([p.p_lost for p in players])[None, :]
    fin = model.final_week() if season.final_week in season.weeks else None
    if fin:
        mult = np.array([fin['miss_mult'][min(t, 2)] if p.pos in model.CORE else 1.0 for p, t in zip(players, at)])
        h_fin = np.clip(h * mult[None, :], 0.0, 0.95)
        stay_fin = np.array([fin['stay_out'] if p.pos in model.CORE else model.availability(p.pos, t)['stay_out']
                             for p, t in zip(players, at)])
    for t, w in enumerate(season.weeks):
        game = np.array([bool(p.nfl_team) and w not in season.byes.get(p.nfl_team, ()) for p in players])
        if not game.any():
            continue
        h_w, stay_w = (h_fin, stay_fin) if fin and w == season.final_week else (h, stay)
        p_miss_next = np.where(run == 0, h_w, stay_w[np.arange(npl)[None, :], np.clip(run - 1, 0, 4)])
        p_play = np.where(first, pf[None, :], 1 - p_miss_next)
        plays = (rng.random((n, npl)) < p_play) & game[None, :] & ~lost
        act[:, t, :] = plays
        run = np.where(game[None, :], np.where(plays, 0, run + 1), run)
        first = first & ~game[None, :]
    return (act, lost) if return_lost else act


def _miss_draws(players, h, rng, n):
    """(n, npl) each player's own miss rate after a game played in each simulated season: a Beta around his rate h with
    miss_n games' worth behind it (None: model.miss_spread(); 0, K, DEF, or no fitted spread: h itself). Each player
    column draws from a stream of its own (a Beta draw uses a varying count of uniforms), so runs that differ only in
    some players' rates keep everyone else's draws the same (common random numbers, as tank.gone relies on)."""
    A = model.miss_spread()
    c = np.array([0.0 if (p.pos not in model.CORE or not A) else (A if p.miss_n is None else p.miss_n) for p in players])
    out = np.tile(h, (n, 1))
    seeds = rng.integers(2 ** 63, size=len(players))
    for j in np.where((c > 0) & (h > 0) & (h < 1))[0]:
        out[:, j] = np.random.default_rng(seeds[j]).beta(h[j] * c[j], (1 - h[j]) * c[j], size=n)
    return out


def _scatter(players, rng, shape, pool=None):
    """Points / level for each game, drawn from quantile tables: at the player's level / his position's average
    (pool, the league's M) for QBs, RBs, WRs and TEs, else by position and tier. Each player column gets its own uniform
    draws, so adding or swapping one player leaves everyone else's games unchanged (common random numbers)."""
    out = np.empty(shape, np.float32)
    u_all = rng.random(shape, np.float32)
    groups = {}
    by_r = pool and 'scatter' in model.params()
    for i, p in enumerate(players):
        m = pool.get(p.pos) if by_r and p.pos in model.CORE else None
        key = (p.pos, 'r', int(round(max(p.level / m, 0.0) * 100))) if m and m > 0 else (p.pos, 't', p.tier)
        groups.setdefault(key, []).append(i)
    for (pos, kind, v), cols in groups.items():
        q = model.scatter_table(pos, v / 100) if kind == 'r' else model.noise_table(pos, v)
        u = u_all[..., cols] * np.float32(len(q) - 1)
        lo = np.floor(u).astype(int)
        fr = u - lo
        out[..., cols] = q[lo] + fr * (q[np.minimum(lo + 1, len(q) - 1)] - q[lo])
    return out


def _play_bracket(entries, rounds, pts, wk_index):
    """entries: (n, m) team indices in bracket order (-1 = bye). Returns (n, k) finishing order."""
    n, m = entries.shape
    if m == 1:
        return entries
    weeks = rounds[0] if rounds else []
    rest = rounds[1:] if len(rounds) > 1 else rounds
    a, b = entries[:, 0::2], entries[:, 1::2]

    def score(t):
        s = np.zeros(t.shape)
        for w in weeks:
            s += np.take_along_axis(pts[:, wk_index[w], :], np.maximum(t, 0), 1)
        return np.where(t >= 0, s, -np.inf)
    sa, sb = score(a), score(b)
    win = np.where(b < 0, a, np.where(a < 0, b, np.where(sa >= sb, a, b)))
    lose = np.where((a < 0) | (b < 0), -1, np.where(sa >= sb, b, a))
    keep = ~(lose < 0).all(0)
    top = _play_bracket(win, rest, pts, wk_index)
    if keep.any():
        return np.concatenate([top, _play_bracket(lose[:, keep], rest, pts, wk_index)], 1)
    return top


def weekly_expectations(players, base, scores, active):
    """Update lineup decisions using only earlier games of the simulated season.

    A waiver column represents interchangeable pickups. Do not credit the next
    pickup with a previous one's performance. Retain the K and DEF priors.
    """
    prior = model.params()['inseason_no_x']
    k = np.array([prior[p.pos]['Kr' if p.draws is not None or p.nfl_team == 'ROOKIE' else 'K1']
                  if p.pos in model.CORE and p.nfl_team != 'WAIVER' else 0.
                  for p in players], dtype=np.float32)
    result = np.empty_like(scores)
    points = base * k
    games = np.broadcast_to(k, base.shape).copy()
    for week in range(scores.shape[1]):
        result[:, week] = np.where(k > 0, points / np.maximum(1., games), base) * active[:, week]
        played = active[:, week] & (k > 0)
        points += scores[:, week] * played
        games += played
    return result


def simulate(players, teams, slots: Slots, season: Season, n_sims=5000, seed=None, chunk=500, *, capture=None, participation=None):
    rng = np.random.default_rng(seed)
    T, W = len(teams), len(season.weeks)
    wk_index = {w: i for i, w in enumerate(season.weeks)}
    owner = np.array([p.owner for p in players])
    team_cols, team_pos, team_combos = [], [], []
    for t in range(T):
        cols = np.where(owner == t)[0]
        pos_idx = {}
        for j, c in enumerate(cols):
            pos_idx.setdefault(players[c].pos, []).append(j)
        pos_idx = {k: np.array(v, int) for k, v in pos_idx.items()}
        have = {k: len(v) for k, v in pos_idx.items()}
        team_cols.append(cols); team_pos.append(pos_idx); team_combos.append(count_vectors(slots, have))
    MAX = np.zeros((n_sims, W, T), np.float32)
    ACT = np.zeros((n_sims, W, T), np.float32)
    WM = np.ones((W, len(players)), np.float32)
    for i, p in enumerate(players):
        for w, m in (p.week_mult or {}).items():
            if w in wk_index:
                WM[wk_index[w], i] = m
    FX = [(wk_index[w], i, np.float32(v)) for i, p in enumerate(players) for w, v in (p.fixed or {}).items() if w in wk_index]
    live = {wk_index[w]: v for w, v in season.live.items() if w in wk_index}
    CORE_COLS = np.array([p.pos in model.CORE for p in players], bool)
    for s0 in range(0, n_sims, chunk):
        n = min(chunk, n_sims - s0)
        base = _base_levels(players, s0, n)
        true = _true_levels(players, base, rng).astype(np.float32)
        if season.swing_sd:                      # some seasons score more than others across the whole NFL
            sw = season.swing_sd
            f = np.exp(sw * rng.standard_normal(n) - sw * sw / 2).astype(np.float32)
            true[:, CORE_COLS] *= f[:, None]
        if season.roster_limits:
            act, lost = _availability(players, season, rng, n, return_lost=True)
        else:
            act = _availability(players, season, rng, n)
        scores = true[:, None, :] * WM[None] * _scatter(players, rng, (n, W, len(players)), season.pool) * act
        for k, i, v in FX:                       # games already final in a week under way: what they scored
            scores[:, k, i] = v
        if season.learn_starters or season.roster_limits:
            learned = weekly_expectations(players, base, scores, act) * WM[None]
        expected = learned if season.learn_starters else base[:, None, :] * WM[None] * act
        for t in range(T):
            c = team_cols[t]
            if not len(c):
                continue
            sc, ex = scores[..., c], expected[..., c]
            starts = None
            if season.roster_limits:
                held, taxi, claims = roster_masks([players[j] for j in c], slots, season,
                                                  base[:, c], lost[:, c], act[..., c],
                                                  expected=learned[..., c], offset=s0)
                sc *= held | claims
                ex *= (held & ~taxi) | claims
                starts = sc * ~taxi
            mx, st = best_and_started(sc, ex, team_pos[t], slots, team_combos[t], starter_scores=starts)
            MAX[s0:s0 + n, :, t] = mx
            ACT[s0:s0 + n, :, t] = st
        for k, (done, todo) in live.items():     # a week under way: the lineups as set, final games as scored
            for t in range(T):
                ACT[s0:s0 + n, k, t] = done[t] + (scores[:, k, todo[t]].sum(1) if len(todo[t]) else 0)
        if participation is not None:
            participation.append(act)  # a zero score alone cannot distinguish an absence
        if capture is not None:
            # Read-only display consumer after the run. ACT is a view so completed
            # playoff scores below are included. No extra draws or forecast inputs.
            capture.append((scores, expected, ACT[s0:s0 + n]))
    for w, pts in season.fixed_points.items():
        if w in wk_index:
            ACT[:, wk_index[w], :] = np.asarray(pts, np.float32)[None, :]
    return _finish(teams, season, MAX, ACT, wk_index, n_sims)


def _finish(teams, season, MAX, ACT, wk_index, n_sims):
    T = len(teams)
    wins = np.tile([t.wins for t in teams], (n_sims, 1)).astype(float)
    ties = np.tile([t.ties for t in teams], (n_sims, 1)).astype(float)
    pf = np.tile([t.pf for t in teams], (n_sims, 1)).astype(float)
    maxpf = np.tile([t.banked_maxpf for t in teams], (n_sims, 1)).astype(float)
    games = []
    highs = np.zeros_like(pf)
    for w in season.reg_weeks:
        i = wk_index[w]
        a = ACT[:, i, :]
        best = a == a.max(axis=1, keepdims=True)
        highs += best / best.sum(axis=1, keepdims=True)
        pf += a
        maxpf += MAX[:, i, :]
        for x, y in season.schedule.get(w, []):
            games.append((w, x, y, a[:, x] > a[:, y], a[:, x] == a[:, y]))
            wins[:, x] += a[:, x] > a[:, y]
            wins[:, y] += a[:, y] > a[:, x]
            ties[:, x] += a[:, x] == a[:, y]
            ties[:, y] += a[:, x] == a[:, y]
        if season.median_win:
            rank = (-a).argsort(1).argsort(1)
            wins += rank < T // 2
    seeds = _seeds(wins, ties, pf, season)
    P = min(season.playoff_teams, T)
    playoffs = np.zeros((n_sims, T), bool)
    place = np.zeros((n_sims, T), int)
    slot = np.zeros((n_sims, T), int)
    rows = np.arange(n_sims)[:, None]
    if P > 0:
        top = seeds[:, :P]
        playoffs[rows, top] = True
        B = 1 << (P - 1).bit_length()
        order = bracket_order(B)
        entries = np.stack([top[:, s - 1] if s <= P else np.full(n_sims, -1) for s in order], 1)
        finish = _play_bracket(entries, list(season.playoff_rounds), ACT, wk_index)
        place[rows, finish] = np.arange(1, finish.shape[1] + 1)[None, :]
        slot[rows, finish] = T - np.arange(finish.shape[1])[None, :]          # champion picks last
        if season.fifth_winner_first and finish.shape[1] >= 6:                # 5th place picks before 6th
            r1 = np.arange(n_sims)
            s5 = slot[r1, finish[:, 4]].copy()
            slot[r1, finish[:, 4]] = slot[r1, finish[:, 5]]
            slot[r1, finish[:, 5]] = s5
    out = np.where(playoffs, np.inf, maxpf)
    order_np = np.argsort(out, 1)[:, :T - P]
    slot[rows, order_np] = np.arange(1, T - P + 1)[None, :]
    week_maxpf = MAX.mean(0).T if len(season.weeks) else np.zeros((T, 0))
    return Result(teams=teams, n_sims=n_sims, slot=slot, maxpf=maxpf, pf=pf, wins=wins + 0.5 * ties,
                  playoffs=playoffs, place=place, week_maxpf=week_maxpf, games=games, high_wins=highs)


def _seeds(wins, ties, pf, season):
    n_sims, T = wins.shape
    key = wins + 0.5 * ties
    seeds = np.lexsort((-pf, -key), axis=1)                                 # wins first, then points for
    P = min(season.playoff_teams, T)
    div = np.asarray(season.division) if season.division is not None else None
    if div is not None and len(set(div.tolist())) > 1 and P >= len(set(div.tolist())):
        # Sleeper: each division winner makes the playoffs and they take the top seeds (by record, then points
        # for); the remaining spots go to the best of the rest
        rank = np.argsort(seeds, axis=1)                                    # 0 = best overall
        big = T + 1
        winners = np.stack([np.argmin(np.where(div[None, :] == d, rank, big), axis=1) for d in sorted(set(div.tolist()))], 1)
        rows_ = np.arange(n_sims)[:, None]
        winners = np.take_along_axis(winners, np.argsort(rank[rows_, winners], axis=1), 1)
        rest_rank = rank.copy()
        rest_rank[rows_, winners] = big + rest_rank[rows_, winners]
        rest = np.argsort(rest_rank, axis=1)[:, :T - winners.shape[1]]
        seeds = np.concatenate([winners, rest], 1)
    return seeds
