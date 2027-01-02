"""Next season: rosters as they stand now (no trades), a year older, minus whoever doesn't play, plus the rookies
each team's picks become; then the whole season, playoffs included, for the draft after it.

- Veterans (nextmodel): next-season level half MaxPF's form (this season and the two before, games-weighted, pulled
  toward average, age, with touchdowns at usage), half a boosted model that also sees usage, team scoring, draft slot and
  contract; both fitted for the point of the season it runs at. Gone next season (retired, cut or hurt all year) and his
  games otherwise from his own availability over three seasons, draft slot and NFL years, each mixed with a boosted
  model; the weekly chain's miss rate is set so his expected games match. Players nflverse doesn't have: the form alone,
  and the chance of no games by position, tier and age (fitted on 2015-2025).
- Rookies: in each simulated season this year's finish sets next year's rookie-draft order; picks go down a consensus
  of published dynasty rookie rankings and mocks for this league's format (superflex or 1QB; see
  tools/consensus_board.py), with random variation across managers.
  A rookie's year-one level comes from his projected NFL draft slot. Given a manager's
  own board (build's me and own), his picks go down that board instead; rookie_adds says what each top rookie would add
  to his next season.
- Cut down after the draft. Taxi can score in MaxPF. Promotions and waivers need space.
  Managers update next week's lineup using earlier active games. Adjusted opponent rankings remain experimental.
- Next season's schedule and byes aren't out: each batch of simulations gets a random schedule and random byes.
"""
import numpy as np
import pandas as pd

from . import model
from . import nextmodel
from .draft_order import opponent_ranks
from .sim import Player, Team, Season, Result, simulate

CORE = ('QB', 'RB', 'WR', 'TE')


def next_inputs(L):
    """nextmodel's next season for the rostered players and the waiver pool: ({Sleeper id: {...}}, notes). Empty if its
    data can't be had (then the preseason form alone, as before)."""
    try:
        D = nextmodel.load(L.season, L.last_scored, fetch=getattr(L, 'fetch', None), fetch_csv=getattr(L, 'fetch_csv', None))
        st = D['stats']
        cur = st[(st.season == L.season) & (st.season_type == 'REG')]
        have = int(cur.week.max()) if len(cur) else 0
        week = min(L.last_scored, 18, have)
        notes = []
        if 0 < have < min(L.last_scored, 18):
            notes.append(f"nflverse's stats run through week {have}; next season's levels use those.")
        entries = list(L.raw) + list(getattr(L, 'fa_raw', []) or [])
        pos_of = {x['gsis']: x['pos'] for x in entries if x.get('gsis')}
        M = {p: L.M_now.get(p, L.M[p]) for p in CORE}
        out, n2 = nextmodel.project(entries, L.season, week, L.scoring, M, D, pos_of=pos_of)
        return out, notes + n2
    except Exception as e:
        return {}, [f"Next season's model unavailable ({type(e).__name__}); levels use MaxPF's preseason form alone."]


def rookie_level(pos, pick, M):
    bins = model.params()['rookie_by_pick'][pos]
    for b in bins:
        if b['from'] <= pick <= b['to']:
            return b['ratio'] * M, b['no_games']
    b = bins[-1]
    return b['ratio'] * M, b['no_games']


def is_consensus(board):
    return board is not None and {'rank_sf', 'rank_1qb'} <= set(board.columns)


def board_label(board):
    """What the rookie board is, for captions."""
    if board is None or not len(board):
        return ''
    if is_consensus(board):
        return str(board['source'].iloc[0])
    return 'NFL prospect model (' + ', '.join(sorted(set(board.source))) + ')' if 'source' in board else 'NFL prospect model'


def board_values(board, fmt):
    """Higher goes earlier. A consensus board gives the order by format (superflex leagues use the superflex order,
    TE premium or not); the prospect model's board gives values by format."""
    if is_consensus(board):
        return -board['rank_sf' if fmt.get('superflex') else 'rank_1qb'].astype(float)
    v = board['value'].copy()
    qb, te = board.pos == 'QB', board.pos == 'TE'
    v[qb] = board.loc[qb, 'value_sf' if fmt.get('superflex') else 'value_1qb']
    if fmt.get('tep'):
        v[te] = board.loc[te, 'value_tep']
    return v


def own_titles(board, own, fmt):
    """The manager's board values (board_titles), lined up with `board`'s players; NaN where it has none."""
    v = pd.Series(board_titles(own, fmt).values, index=own.player.values)
    v = v[~v.index.duplicated()]
    return board.player.map(v).astype(float).values


def payout_board(own, fmt):
    """Only the two published scoring columns carry career payout prices."""
    return (own is not None and len(own) > 0 and 'price_unit' in own
            and own.price_unit.eq('payout37').all()
            and bool(fmt.get('superflex')) == bool(fmt.get('tep'))
            and np.isfinite(board_titles(own, fmt)).any())


def board_titles(board, fmt):
    """Discounted board price, including the career adjustment on new exports. With price_unit=payout37, the two league fields are in units of $3,700.
    Other TE settings and legacy exports use title probabilities. Missing prices remain NaN."""
    sf, tep = bool(fmt.get('superflex')), bool(fmt.get('tep'))
    col = f"title{'_tep' if tep else ''}_{'sf' if sf else '1qb'}"
    return board[col].astype(float) if col in board else pd.Series(np.nan, index=board.index)


def round_robin(T, weeks, rng):
    teams = list(rng.permutation(T))
    rounds = []
    for _ in range(T - 1):
        rounds.append([(teams[i], teams[T - 1 - i]) for i in range(T // 2)])
        teams = [teams[0]] + [teams[-1]] + teams[1:-1]
    return {w: rounds[(w - 1) % (T - 1)] for w in weeks}


def own_values(board, own, fmt):
    """A manager's own board (the prospect model's, data/prospect_model_<year>.csv) for this league's format, lined up
    with the consensus board's rows by name: higher goes earlier; players his board doesn't have go after the rest."""
    v = pd.Series(board_values(own, fmt).values, index=own.player.values)
    v = v[~v.index.duplicated()]
    return board.player.map(v).astype(float).fillna(-1e9).values


class RookieDraft:
    """One draft per row of slots. Both the pick report and next season use these same draws."""

    def __init__(self, L, slot, board, own, me, rng):
        self.league, self.me = L, me
        n, T = slot.shape
        self.team_at = np.argsort(slot, axis=1)
        order = board_values(board, L.format)
        if not is_consensus(board) and 'title_points_sf_1' in board:
            order = board_titles(board, L.format)
        self.board = (board.assign(v=order)
                      .sort_values('v', ascending=False, kind='stable').reset_index(drop=True))
        K = len(self.board)
        self.rounds = max(0, min(L.draft_rounds, K // T))
        rank = (opponent_ranks(self.board, L.format) if getattr(L, 'adjust_opponents', False)
                else np.arange(1, K + 1))
        self.nfl_adjusted = not np.array_equal(rank, np.arange(1, K + 1))
        self.noisy = rank + rng.standard_normal((n, K)) * (1.5 + 0.2 * rank)
        self.titles = None
        if me is not None and own is not None and len(own):
            titles = own_titles(self.board, own, L.format)
            if np.isfinite(titles).any():
                self.titles = titles
                # Stable ties follow published consensus. The unscored come last, but remain draftable.
                self.preference = np.argsort(-np.where(np.isfinite(titles), titles, -np.inf), kind='stable')
                self.priority = np.argsort(self.preference)

    def picks(self):
        """Yield round, original team, current owner, player, and the live mask BEFORE each pick.
        Consume the mask before advancing. In an all-consensus draft no mask is needed.
        """
        L = self.league
        n, T = self.team_at.shape
        rows = np.arange(n)
        snake = getattr(L, 'draft_type', 'linear') == 'snake'
        taken = None
        if self.titles is None:
            order = np.argsort(self.noisy, axis=1)
        else:
            taken = np.zeros(self.noisy.shape, bool)
        for rd in range(1, self.rounds + 1):
            owners = np.array([L.picks.get((L.season + 1, rd, o), o) for o in range(T)])
            for k in range(T):
                o = self.team_at[:, T - 1 - k if snake and rd % 2 == 0 else k]
                owner = owners[o]
                if taken is None:
                    who = order[:, (rd - 1) * T + k]
                else:
                    ranks = np.where((owner == self.me)[:, None], self.priority, self.noisy)
                    who = np.where(taken, np.inf, ranks).argmin(axis=1)
                yield rd, o, owner, who, taken
                if taken is not None:
                    taken[rows, who] = True


def build(L, slot_now, board, seed=1, me=None, own=None, *, inputs=None):
    """Players for next season. slot_now: (n_sims, T) this season's draft slots from the in-season simulation. With me (a
    team index) and own (that manager's board), team me drafts by its own board and the others by shuffled
    consensus. Each takes the best left at its pick."""
    rng = np.random.default_rng(seed)
    n, T = slot_now.shape
    S1 = L.season + 1
    players, info = [], []
    proj, proj_notes = next_inputs(L) if inputs is None else inputs
    limits = getattr(L, 'roster_limits', None)
    for r in L.raw:
        pos = r['pos']
        age = r['age'] + 1 if r['age'] is not None and np.isfinite(r['age']) else np.nan
        M = L.M_now.get(pos, L.M[pos])
        hist = [(r['c'], r['n'])] + list(r['hist'][:2])
        lvl, sd = model.preseason_level(pos, hist, age, M, (r['yexp'] or 0) + 1)
        q = proj.get(r['pid'])
        if q and q['level'] is not None and np.isfinite(q['level']):
            lvl = q['level']
        tier = model.tier_of(pos, lvl, M)
        lost, miss, share = model.next_season_out(pos, tier, age), None, None
        if q and q['matched']:
            lost, share = q['p_lost'], q['share']
            miss = model.miss_rate_for(pos, tier, share)
        if not r['team']:
            lost = max(lost, 0.5)                       # no NFL team now: more likely gone (assumption)
        if share is None and pos in CORE:
            share = model.season_share(pos, tier, model.availability(pos, tier)['miss_after_play'])
        players.append(Player(r['pid'], r['name'], pos, r['team'] or 'FA', r['owner'], float(lvl), float(sd), tier,
                              model.first_game(None, pos, tier)[0], 0, float(lost), miss=miss,
                              taxi_eligible=bool(limits and limits.carry(r))))
        info.append({'Team': L.teams[r['owner']].name, 'Player': r['name'], 'Pos': pos, 'Age next': round(age, 1) if np.isfinite(age) else None,
                     'Level now': round(next((p.level for p in L.players if p.pid == r['pid']), lvl), 1),
                     'Level next': round(lvl, 1), 'Gone next season': round(lost, 2),
                     'Games next': round((1 - lost) * share * 17, 1) if share is not None else None})
    # rookies
    picks_note = None
    if board is not None and len(board):
        draft = RookieDraft(L, slot_now, board, own, me, rng)
        b, rounds = draft.board, draft.rounds
        K = len(b)
        lvl_r = np.zeros(K); nog = np.zeros(K)
        for i, x in b.iterrows():
            lvl_r[i], nog[i] = rookie_level(x.pos, x.proj_pick, L.M_now.get(x.pos, L.M[x.pos]))
        plays = rng.random((n, K)) >= nog[None, :]
        rows = np.arange(n)
        picked = np.empty((rounds, n, T), int)
        for rd, original, _, who, _ in draft.picks():
            picked[rd - 1, rows, original] = who
        for rd in range(1, rounds + 1):
            for o in range(T):
                owner = L.picks.get((S1, rd, o), o)
                who = picked[rd - 1, :, o]
                lv = lvl_r[who] * plays[rows, who]
                for pos in CORE:
                    selected = b.pos.values[who] == pos
                    if not selected.any():
                        continue
                    d = np.where(selected, lv, 0.0).astype(np.float32)
                    # One column per possible position. A stash who plays no games
                    # still consumes a spot, unlike an unselected alternative.
                    prior = np.where(selected, lvl_r[who], 0.).astype(np.float32)
                    typical = float(d[d > 0].mean()) if d.any() else float(prior[selected].mean())
                    tier = model.tier_of(pos, typical, L.M_now.get(pos, L.M[pos]))
                    players.append(Player(f'pick{S1}.{rd}.{o}.{pos}', f"{S1} round {rd} pick ({L.teams[o].name}) as {pos}",
                                          pos, f'ROOKIE.{rd}.{o}', owner, typical, float(model.params()['rookie'][pos]['rel_sd']), tier,
                                          model.first_game(None, pos, tier)[0], 0, 0.0, draws=d, taxi_eligible=True,
                                          draft_level=prior, rookie_round=rd))
        picks_note = (f'{rounds} rookie rounds from consensus dynasty rookie rankings and mocks ({K} prospects).'
                      if is_consensus(board) else f'{rounds} rookie rounds from the prospect model board ({K} prospects).')
        if draft.nfl_adjusted:
            picks_note += ' Opponent rankings blend consensus with NFL draft position, then shuffle.'
        if draft.titles is not None:
            basis = "career-adjusted payout" if payout_board(own, L.format) else "five-year title"
            picks_note += f' {L.teams[me].name} takes the highest remaining {basis} value for this league.'
            if not draft.nfl_adjusted:
                picks_note += ' Other teams follow shuffled consensus.'
        L._rookie_board = b                                           # for rookie_adds
    # waiver candidates: the best twelve unrostered players a position, on the same next-season levels as the rostered ones
    waiver = dict(L.waiver_next)
    fa = getattr(L, 'fa_raw', None) or []
    for pos in CORE:
        v = sorted((proj[x['pid']]['level'] for x in fa if x['pos'] == pos and x['pid'] in proj
                    and proj[x['pid']]['level'] is not None and np.isfinite(proj[x['pid']]['level'])), reverse=True)
        if len(v) >= 12:
            waiver[pos] = float(np.mean(v[:12]))
    for t in range(T):
        for pos in CORE:
            lv = waiver.get(pos, 0.0)
            tier = model.tier_of(pos, lv, L.M_now.get(pos, L.M[pos]))
            players.append(Player(f'waiver.{t}.{pos}', f'Waiver {pos}', pos, 'WAIVER', t, float(lv), 0.3, tier,
                                  model.first_game(None, pos, tier)[0], 0, 0.0))
    if limits:
        # A streaming option, only for a missing dedicated K or DEF.
        for t in range(T):
            for pos in model.SOLO:
                if L.slots.dedicated.get(pos):
                    level = L.M_now.get(pos, L.M[pos])
                    players.append(Player(f'waiver.{t}.{pos}', f'Waiver {pos}', pos, 'WAIVER', t,
                                          level, 0., 0, 1., miss=0.))
        picks_note = (picks_note or f'No {S1} rookie board, so rookies are left out.') + (
            f' Each team keeps up to {limits.active} starters and bench players plus {limits.taxi} eligible taxi players.'
            ' Taxi players count for MaxPF and must be promoted to start. Waivers require space or a cut.'
            + (f' Up to {limits.reserve} IR spots open after consecutive non-bye absences.' if limits.reserve else ''))
    if proj_notes:
        picks_note = ' '.join([picks_note or f'No {S1} rookie board, so rookies are left out.'] + proj_notes)
    return players, pd.DataFrame(info), picks_note


def simulate_next(L, players, n_sims, seed=1, batches=5, without_rookies=False, *, learn_starters=True):
    """Simulate next season. Paired runs zero only the incoming class, preserving
    player columns, schedules and random draws. Both update starters by default.
    """
    T = len(L.teams)
    weeks_reg = list(range(1, L.reg_end + 1))
    po = [list(r) for r in L.sim.playoff_rounds]
    weeks = weeks_reg + [w for r in po for w in r]
    nfl = sorted({p.nfl_team for p in players if p.nfl_team not in ('FA', 'WAIVER')})
    parts = []
    edges = np.linspace(0, n_sims, batches + 1).astype(int)
    for b in range(batches):
        b0, b1 = edges[b], edges[b + 1]
        rng = np.random.default_rng(seed * 1000 + b)
        sched = round_robin(T, weeks_reg, rng)
        # NFL destinations are unknown. Draw once per original pick, shared by its possible
        # positions. Keep veteran bye draws stable if the number of picks changes.
        rookies = [t for t in nfl if t.startswith('ROOKIE.')]
        byes = {t: {int(rng.integers(5, min(15, L.reg_end + 1)))} for t in nfl if not t.startswith('ROOKIE.')}
        for t in rookies:
            byes[t] = {int(rng.integers(5, min(15, L.reg_end + 1)))}
        ps = []
        for p in players:
            q = Player(**{**p.__dict__, 'miss_n': 0})   # fixed miss rates next season: nextmodel's share of games and
                                                        # the tier rates behind it are fitted to the plain chain
            if p.draws is not None:
                q.draws = np.zeros(b1 - b0, np.float32) if without_rookies else p.draws[b0:b1]
            if p.draft_level is not None:
                q.draft_level = None if without_rookies else p.draft_level[b0:b1]
            ps.append(q)
        season = Season(weeks=weeks, reg_weeks=weeks_reg, schedule=sched, byes=byes, playoff_teams=L.playoff_teams,
                        playoff_rounds=po, median_win=getattr(L.sim, 'median_win', False),
                        division=getattr(L.sim, 'division', None),          # same divisions next season
                        fifth_winner_first=getattr(L.sim, 'fifth_winner_first', True),
                        pool={**L.M, **L.M_now},          # next season's levels are on M_now
                        roster_limits=getattr(L, 'roster_limits', None),
                        learn_starters=learn_starters,
                        swing_sd=model.season_swing(0))                          # a whole season's swing in scoring
        parts.append(simulate(ps, [Team(t.rid, t.name) for t in L.teams], L.slots, season, n_sims=b1 - b0, seed=seed * 7919 + b))
    cat = lambda f: np.concatenate([getattr(r, f) for r in parts], 0)
    wk = np.average(np.stack([r.week_maxpf for r in parts]), axis=0, weights=np.diff(edges))
    return Result(teams=parts[0].teams, n_sims=n_sims, slot=cat('slot'), maxpf=cat('maxpf'), pf=cat('pf'), wins=cat('wins'),
                  playoffs=cat('playoffs'), place=cat('place'), week_maxpf=wk, high_wins=cat('high_wins'))


def scoring_split(result, without, i):
    """Pair each displayed total with the no-draft baseline and net gain.

    Round the endpoints once so the visible components add up at either sign.
    Either gain can be negative when a rookie displaces a better scorer.
    """
    def parts(field):
        total = round(float(getattr(result, field)[:, i].mean()), 1)
        if without is None:
            return total, None, None
        base = round(float(getattr(without, field)[:, i].mean()), 1)
        return total, base, round(total - base, 1)

    pf, pf0, gain = parts('pf')
    mx, mx0, lift = parts('maxpf')
    return dict(proj=mx, maxpf_no_rookies=mx0, rookies=lift,
                starter_pf=pf, starter_pf_no_rookies=pf0, rookie_starter_pf=gain)


def summary_next(L, res_next, res_now, res_norook=None):
    sp = res_next.slot_probs()
    league_change = float(res_next.maxpf.mean() - res_now.maxpf.mean())
    rows = []
    for i, t in enumerate(L.teams):
        mp = res_next.maxpf[:, i]
        points = scoring_split(res_next, res_norook, i)
        owner = L.picks.get((L.season + 2, 1, i))
        r = {'Team': t.name,
             'Exp pick': round(float(res_next.slot[:, i].mean()), 2),
             'Pick 1': round(float(sp[i, 0]), 3),
             'Top 3': round(float(sp[i, :3].sum()), 3),
             'Playoffs': round(float(res_next.playoffs[:, i].mean()), 3),
             'Starter PF': points['starter_pf'],
             'Proj MaxPF': points['proj'],
             'Range (10-90%)': f"{np.percentile(mp, 10):,.0f}-{np.percentile(mp, 90):,.0f}",
             'Change vs league': round(float((mp.mean() - res_now.maxpf[:, i].mean()) - league_change), 1)}
        if res_norook is not None:
            r['Starter PF without picks'] = points['starter_pf_no_rookies']
            r['Starter PF from rookies'] = points['rookie_starter_pf']
            r['MaxPF without picks'] = points['maxpf_no_rookies']
            r['From rookies'] = points['rookies']
        r['1st owned by'] = L.teams[owner].name if owner is not None else ''
        rows.append(r)
    return pd.DataFrame(rows).sort_values('Exp pick').reset_index(drop=True)


def rookie_adds(L, players, me, n_sims=1500, seed=1, top=30, own=None):
    """What each top rookie would add to team me next season, given its roster: its title odds and MaxPF with him on the
    roster against without him, no other rookies drafted (so it isolates him), on the same simulated seasons. Candidates:
    the consensus board's top `top` for this league, plus the prospect model's top 12 if not among them. Returns the
    team's title odds and MaxPF without a rookie, and one row per candidate with what he adds, best first, beside the
    prospect model's value for him (model) and the title odds it adds to an average team over five seasons, each after the
    first counting 8% less (model_title)."""
    b = getattr(L, '_rookie_board', None)
    if b is None or me is None:
        return {}
    cand = list(b.index[:top])
    ov = own_values(b, own, L.format) if own is not None and len(own) else np.full(len(b), -1e9)
    ot = own_titles(b, own, L.format) if own is not None and len(own) else np.full(len(b), np.nan)
    priority = ot if np.isfinite(ot).any() else ov
    cand += [i for i in np.argsort(-priority, kind='stable')[:12] if i not in cand and priority[i] > -1e8]
    # rookies drafted by anyone score nothing here
    base = [Player(**{**p.__dict__, 'draws': None, 'draft_level': None, 'level': 0.0, 'p_lost': 1.0})
            if p.draws is not None else p for p in players]
    spot = Player('cand', 'candidate', 'WR', 'ROOKIE', me, 0.0, 0.3, 2, model.first_game(None, 'WR', 2)[0], 0, 1.0)
    r0 = simulate_next(L, base + [spot], n_sims, seed=seed)
    t0, m0 = (r0.place[:, me] == 1).mean(), r0.maxpf[:, me].mean()
    out = []
    for i in cand:
        x = b.loc[i]
        M = L.M_now.get(x.pos, L.M[x.pos])
        lvl, nog = rookie_level(x.pos, x.proj_pick, M)
        tier = model.tier_of(x.pos, lvl, M)
        c = Player('cand', x.player, x.pos, 'ROOKIE', me, float(lvl), float(model.params()['rookie'][x.pos]['rel_sd']), tier,
                   model.first_game(None, x.pos, tier)[0], 0, float(nog), taxi_eligible=True,
                   rookie_round=i // len(L.teams) + 1, draft_level=np.full(n_sims, lvl, np.float32))
        r = simulate_next(L, base + [c], n_sims, seed=seed)
        out.append({'player': x.player, 'pos': x.pos, 'board': int(i) + 1, 'nfl_pick': float(x.proj_pick),
                    'title': round(float((r.place[:, me] == 1).mean() - t0), 4), 'maxpf': round(float(r.maxpf[:, me].mean() - m0), 1),
                    'model': round(float(ov[i]), 1) if ov[i] > -1e8 else None,
                    'model_title': round(float(ot[i]), 4) if np.isfinite(ot[i]) else None})
    return {'title0': round(float(t0), 4), 'maxpf0': round(float(m0), 1),
            'rows': sorted(out, key=lambda d: (-d['title'], -d['maxpf'], d['board']))}
