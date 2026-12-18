"""Baseline retained for comparison. Since December 17, one_method.py supplies veteran
value points and the low-value adjustment. Rows marked method=one bypass the old
calibration. The annual time discount in recal.py still applies.

The boosted half of the trade check's projection (Nov 30, 2026, evening; Colin: "Yes put the mix in").

Each player's title odds 1-5 seasons ahead from a gradient-boosted tree model (LightGBM, tweedie loss, one model for
every position and season ahead), mixed with the Marcel-style projection in dynasty_title.py: half and half through week
12, then less of it as the season completes, a quarter by week 17 (share_at; Dec 2, 2026). Held out
(fair_test.py, base seasons 2014-2020, players in ten groups, every method with its own recalibration), the mix beat
the Marcel-style projection with comparables for RBs (the page before): trade accuracy 85.8% to 86.7% in Super Dynasty
and 85.9% to 86.7% in Die Nasty, squared error -3.9% and -4.3% (with backs' own age multiplier, recal.fit_chain); most
of the gain in players' first two NFL seasons and at RB (README, "Fair tests"). The boosted model alone only ties; the
two miss in different places.

What it sees, for each player at week 12 of a base season (2013-2024 to fit, 2026 now):
- production: his level (shrunk, as in dynasty_title.py) and raw level above the position's level, points a game this
  season through week 12 and in each of the two seasons before, games in each, weighted games, availability;
- age, NFL seasons, draft pick (undrafted as 300);
- usage, 3:2:1 by games like the level (nflverse weekly stats and ffopportunity's expected points): expected points a
  game, targets, carries, air yards, rushing and passing yards and attempts a game, his share of his teams' targets,
  carries and air yards (and of targets this season alone);
- his team's points a game through week 12.
(Until Dec 2, 2026 also the contract in force: cap share, years left, rookie deal, guaranteed share; CONTRACT_FEATS.)
Players hurt all of the base season (no games yet) aren't in what it was fitted or tested on, so they keep the
Marcel-style projection alone (dynasty_title.py).

Data: /tmp/nfl/raw from fit/download.py, plus contracts.parquet (nflverse-data release "contracts",
historical_contracts.parquet).
"""
import os

import numpy as np
import pandas as pd

if __package__:
    from . import nflweek
else:
    import nflweek
RAW = nflweek.RAW
POSL = ['QB', 'RB', 'WR', 'TE']
SHARE = 0.5                    # the boosted model's share through week 12 (fair_test.py, Nov 30: 0.5 chosen in 6 of 7 seasons)
# ...then a straight line down to a quarter at week 17, the whole fantasy season, where the page sits from late December
# until the next season starts (Dec 2, 2026; Colin: "I guess I could imagine a more dynamic blend between the boosted and
# the marcel as Marcel gets more data" ... "Instead of fixed 50/50"). cut_test.py, held out at weeks 3-17 in both leagues:
# the boosted half adds most mid-season (+0.4 to +0.6 points of trade accuracy over Marcel alone at weeks 9-12) and little
# once the season is complete (-0.1 and +0.1 at week 17), where 0.2-0.3 did best; through week 12 the best share is flat
# around 0.4-0.5, and choosing it week by week only added noise.
SHARE_WEEKS = {12: SHARE, 17: 0.25}


def share_at(week):
    """The boosted model's share for base seasons cut at `week`: 0.5 through week 12, then a straight line to 0.25 at
    week 17 (0.45, 0.4, 0.35, 0.3 for weeks 13-16), and 0.25 after."""
    ks = sorted(SHARE_WEEKS)
    return round(float(np.interp(week, ks, [SHARE_WEEKS[k] for k in ks])), 4)
SETTINGS = dict(objective='tweedie', tweedie_variance_power=1.3, learning_rate=0.03, n_estimators=500, num_leaves=15,
                min_child_samples=40, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0)
# other tree settings for checks (dynasty_title.py --gbm=small|big, cut_test.py): fair_test.py's smaller, more
# regularized trees (g_tw_s), and bigger trees with smaller leaves
ALT = dict(small=dict(SETTINGS, n_estimators=700, num_leaves=7, min_child_samples=80, colsample_bytree=0.7, reg_lambda=5.0),
           big=dict(SETTINGS, n_estimators=400, num_leaves=31, min_child_samples=20))
# monotone: more production, usage, availability, guaranteed money or team scoring never lowers a projection, and an
# older age or a later pick never raises it (Dec 2, 2026; Colin, on Antonio Williams 14.2 and Malachi Fields 3.7 in the
# boosted half, near twins: "But like so has Malachi fields right")
MONO_UP = ('lvl', 'lvl_raw', 'xlevel', 'avail', 'g', 'g1', 'g2', 'tgt_pg', 'car_pg', 'air_pg', 'rush_pg', 'att_pg', 'pyd_pg',
           'tshare', 'rshare', 'ashare', 'ppg_t', 'ppg_1', 'ppg_2', 'tshare_t', 'tm_ppg', 'c_apy', 'c_gtd')
MONO_DOWN = ('age', 'logpick')


def monotone(feats):
    return [1 if f in MONO_UP else -1 if f in MONO_DOWN else 0 for f in feats]

FEATS = ['lvl', 'lvl_raw', 'xlevel', 'age', 'avail', 'g', 'g1', 'g2', 'n', 'exp', 'logpick', 'tgt_pg', 'car_pg', 'air_pg',
         'rush_pg', 'att_pg', 'pyd_pg', 'tshare', 'rshare', 'ashare', 'ppg_t', 'ppg_1', 'ppg_2', 'tshare_t', 'tm_ppg']
# The contract in force (cap share, years left, rookie deal, guaranteed share) was an input from Nov 30 to Dec 2, 2026
# (Colin: "I don't get why contracts helps if they're all basically on rookie contracts when this model is being used",
# "Why would they not have a contract at all? Every player has a contract" ... "Ok"): re-tested on the page of Dec 2 it
# added nothing (contract_test.py: on player-seasons with a contract on file, without them +0.10, -0.05 points of trade
# accuracy in Super Dynasty at weeks 12 and 17, +0.04, -0.02 in Die Nasty), and its only help, a missing contract,
# was a gap in OverTheCap's early history marking fringe players, true of no one today. use_contracts() puts them back.
CONTRACT_FEATS = ['c_apy', 'c_left', 'c_rookie', 'c_gtd']
GFEATS = FEATS + ['posc', 'h']
# Pro Football Reference's offensive snaps (nflverse snap counts, 2013 on; Dec 2, 2026, Colin: "What data are we using
# for playing time" ... "Ok" to testing snap share): his share of his team's offensive snaps in the games he played, this
# season and 3:2:1 over three like the usage, and his games with a snap this season. Off unless use_snaps().
SNAP_FEATS = ['snap', 'snap_t', 'gsnap_t']


# His team's quarterback (Dec 4, 2026; Colin: "Yes" to testing a QB link for receivers; qb_test.py). Off unless use_qb().
# now: the passer with the most attempts for his team through the week cut, his level above the QB level and his age
#   (what the page knows in season: an old or weak passer is likely to change);
# next: his team's passer in week 1 of the next season (known before it starts, so only for the offseason rebuild):
#   that passer's level and age at the base season (missing for a rookie or a passer with no NFL games then), whether
#   he's the same passer as now, and whether he's a rookie. Only for backs, receivers and tight ends; his team is the
#   one he last played for in the base season (a player who moves isn't followed: that would leak whether he played).
QB_NOW_FEATS = ['qb_lvl', 'qb_age']
QB_NEXT_FEATS = ['qbn_lvl', 'qbn_age', 'qbn_same', 'qbn_new']
# A quarterback's own job (Dec 4, 2026; Colin: "Ok yes" to testing it after the KTC history check, where the page's
# worst buys were quarterbacks without a job the next season; qbjob_test.py). Off unless use_qbjob(). QBs only.
# role (known in season): his share of his team's pass attempts in its last four games through the week cut, and over
#   the season through the cut (his last team; 0 when he's been benched or hurt since);
# start (known before the next season, so only for the offseason page): he threw the most passes for his team (any
#   team) in its first game of the next season.
QB_ROLE_FEATS = ['qr_share4', 'qr_share']
QB_START_FEATS = ['qs_start']
GROUPS = dict(contract=CONTRACT_FEATS, team=['tm_ppg'], qbnow=QB_NOW_FEATS, qbnext=QB_NEXT_FEATS, qbrole=QB_ROLE_FEATS,
              qbstart=QB_START_FEATS)


def use_qbjob(modes):
    """Add a quarterback's own job inputs (dynasty_title.py --qbjob=role|start|role,start)."""
    for m in modes:
        for f in {'role': QB_ROLE_FEATS, 'start': QB_START_FEATS}[m]:
            if f not in FEATS:
                FEATS.append(f)
    GFEATS[:] = FEATS + ['posc', 'h']


def qbjob_cols(B, d, week_now):
    """A quarterback's own job inputs for base rows B (NaN for other positions)."""
    W = []
    for y in range(2012, nflweek.current().season + 1):
        s = pd.read_parquet(f'{RAW}/stats_player_week_{y}.parquet', columns=['player_id', 'season', 'week', 'season_type', 'team', 'attempts'])
        W.append(s[(s.season_type == 'REG') & (s.week <= 17)])
    W = pd.concat(W, ignore_index=True)
    W['player_id'] = W.player_id.astype(str)
    W['attempts'] = W.attempts.fillna(0)
    cut = W[W.week <= week_now]
    tw = cut.groupby(['season', 'team', 'week']).attempts.sum().reset_index()          # team attempts by game
    last4 = {k: set(g.sort_values('week').week.tail(4)) for k, g in tw.groupby(['season', 'team'])}
    team_att = tw.groupby(['season', 'team']).attempts.sum().to_dict()
    tw_i = tw.set_index(['season', 'team', 'week']).attempts.to_dict()
    mine = cut.groupby(['player_id', 'season', 'team', 'week']).attempts.sum().to_dict()
    pl_team = cut.groupby(['player_id', 'season', 'team']).attempts.sum().to_dict()
    tm = d[d.week <= week_now].sort_values('week').groupby(['player_id', 'season']).team.last().to_dict()
    first = W[W.week == W.groupby(['season', 'team']).week.transform('min')]
    starters = set(zip(first.sort_values('attempts').groupby(['season', 'team']).player_id.last().values,
                       first.sort_values('attempts').groupby(['season', 'team']).season.last().values))
    s4, sa, st = [], [], []
    for p, t, pos in zip(B.player_id, B.t, B.pos):
        team = tm.get((p, t))
        if pos != 'QB' or team is None:
            s4.append(np.nan); sa.append(np.nan); st.append(np.nan)
            continue
        wk = last4.get((t, team), set())
        den = sum(tw_i.get((t, team, w), 0) for w in wk)
        s4.append(sum(mine.get((p, t, team, w), 0) for w in wk) / den if den > 0 else np.nan)
        ta = team_att.get((t, team), 0)
        sa.append(pl_team.get((p, t, team), 0) / ta if ta > 0 else np.nan)
        st.append(float((p, t + 1) in starters) if t + 1 <= int(W.season.max()) else np.nan)
    B['qr_share4'], B['qr_share'], B['qs_start'] = s4, sa, st
    return B


def use_qb(modes):
    """Add the quarterback inputs (dynasty_title.py --qb=now|next|now,next)."""
    for m in modes:
        for f in {'now': QB_NOW_FEATS, 'next': QB_NEXT_FEATS}[m]:
            if f not in FEATS:
                FEATS.append(f)
    GFEATS[:] = FEATS + ['posc', 'h']


def qb_cols(B, d, LV, week_now):
    """The quarterback inputs for base rows B (needs B's QB rows at the same base seasons for their levels and ages)."""
    W = []
    for y in range(2012, nflweek.current().season + 1):
        s = pd.read_parquet(f'{RAW}/stats_player_week_{y}.parquet', columns=['player_id', 'season', 'week', 'season_type', 'team', 'attempts'])
        W.append(s[(s.season_type == 'REG') & (s.week <= 17)])
    W = pd.concat(W, ignore_index=True)
    W['player_id'] = W.player_id.astype(str)
    W['attempts'] = W.attempts.fillna(0)
    # the main passer through the cut, and in each team's first game of a season
    cut = W[W.week <= week_now].groupby(['season', 'team', 'player_id']).attempts.sum().reset_index()
    main = cut.sort_values('attempts').groupby(['season', 'team']).player_id.last()
    first = W[W.week == W.groupby(['season', 'team']).week.transform('min')]
    wk1 = first.sort_values('attempts').groupby(['season', 'team']).player_id.last()
    debut = W.groupby('player_id').season.min().to_dict()
    Q = B[B.pos == 'QB'].set_index(['player_id', 't'])
    qlv = (Q.level - LV['QB']).to_dict(); qage = Q.age.to_dict()
    tm = d[d.week <= week_now].sort_values('week').groupby(['player_id', 'season']).team.last().to_dict()
    main, wk1 = main.to_dict(), wk1.to_dict()          # plain dicts: a lookup on a MultiIndex Series is slow
    out = {k: [] for k in QB_NOW_FEATS + QB_NEXT_FEATS}
    for p, t, pos in zip(B.player_id, B.t, B.pos):
        team = tm.get((p, t))
        if pos == 'QB' or team is None:
            for k in out: out[k].append(np.nan)
            continue
        q = main.get((t, team))
        out['qb_lvl'].append(qlv.get((q, t), np.nan)); out['qb_age'].append(qage.get((q, t), np.nan))
        n = wk1.get((t + 1, team))
        if n is None:
            for k in QB_NEXT_FEATS: out[k].append(np.nan)
            continue
        out['qbn_lvl'].append(qlv.get((n, t), np.nan)); out['qbn_age'].append(qage.get((n, t), np.nan))
        out['qbn_same'].append(float(n == q)); out['qbn_new'].append(float(debut.get(n, t + 1) >= t + 1))
    for k, v in out.items():
        B[k] = v
    return B


def use_contracts():
    """Put the contract inputs back (the boosted model of Nov 30 to Dec 2; dynasty_title.py --contracts)."""
    for f in CONTRACT_FEATS:
        if f not in FEATS:
            FEATS.append(f)
    GFEATS[:] = FEATS + ['posc', 'h']


def drop_feats(names):
    """Leave inputs (or groups: contract, team) out of the boosted model (dynasty_title.py --drop=...)."""
    for n in names:
        for f in GROUPS.get(n, [n]):
            if f in FEATS:
                FEATS.remove(f)
    GFEATS[:] = FEATS + ['posc', 'h']


def use_snaps():
    """Add the snap inputs to the boosted model (dynasty_title.py --snaps)."""
    if 'snap' not in FEATS:
        FEATS.extend(SNAP_FEATS)
        GFEATS[:] = FEATS + ['posc', 'h']
ALT['mono'] = dict(SETTINGS, monotone_constraints=monotone(GFEATS), monotone_constraints_method='intermediate')
# mono_core: only production and receiving usage up, age and draft pick down ('advanced', less restrictive); games,
# availability, rushing, passing, contract and team scoring free (Dec 2; mono_test.py: constraining everything cost
# trade accuracy)
MONO_CORE_UP = ('lvl', 'lvl_raw', 'xlevel', 'ppg_t', 'ppg_1', 'ppg_2', 'tgt_pg', 'tshare', 'tshare_t', 'air_pg', 'ashare')
ALT['mono_core'] = dict(SETTINGS, monotone_constraints=[1 if f in MONO_CORE_UP else -1 if f in MONO_DOWN else 0 for f in GFEATS],
                        monotone_constraints_method='advanced')
# mono_usage: only receiving usage up (targets, target and air-yard shares, air yards), everything else free: the
# inputs behind Malachi Fields' extra air yards counting against him
MONO_USAGE_UP = ('tgt_pg', 'tshare', 'tshare_t', 'air_pg', 'ashare')
ALT['mono_usage'] = dict(SETTINGS, monotone_constraints=[1 if f in MONO_USAGE_UP else 0 for f in GFEATS],
                         monotone_constraints_method='advanced')
NF, SEED = 10, 2026            # player groups for held-out checks


def usage_rows(d, te_bonus, week_now):
    """Per player-season: through week 12 (e) and full-season (f) sums of usage, expected points and team totals."""
    cols = ['player_id', 'season', 'week', 'season_type', 'team', 'targets', 'receptions', 'receiving_air_yards', 'carries',
            'rushing_yards', 'attempts', 'passing_yards']
    W = []
    for y in range(2012, nflweek.current().season + 1):
        s = pd.read_parquet(f'{RAW}/stats_player_week_{y}.parquet', columns=cols)
        s = s[(s.season_type == 'REG') & (s.week <= 17)].drop(columns='season_type')
        tm = s.groupby(['team', 'week'])[['targets', 'carries', 'receiving_air_yards']].sum().add_prefix('tm_').reset_index()
        W.append(s.merge(tm, on=['team', 'week'], how='left'))
    W = pd.concat(W, ignore_index=True)
    W['player_id'] = W.player_id.astype(str)
    d = d[['player_id', 'season', 'week', 'pts_lg', 'xpts', 'receptions', 'position']].copy()
    d['xpts_lg'] = d.xpts + np.where(d.position == 'TE', te_bonus * d.receptions.fillna(0), 0.0)
    W = d.drop(columns=['receptions']).merge(W, on=['player_id', 'season', 'week'], how='left')
    num = ['pts_lg', 'xpts_lg', 'targets', 'receptions', 'receiving_air_yards', 'carries', 'rushing_yards', 'attempts',
           'passing_yards', 'tm_targets', 'tm_carries', 'tm_receiving_air_yards']
    W[num] = W[num].fillna(0.0)
    W['g'] = 1
    e = W[W.week <= week_now].groupby(['player_id', 'season'])[num + ['g']].sum()
    f = W.groupby(['player_id', 'season'])[num + ['g']].sum()
    return e, f, num


def snap_rows(week_now):
    """Per player-season: offensive snaps, his teams' offensive snaps in the games he played (the most any of the team's
    players had) and games with a snap, through week_now (e) and the full season (f); 2013 on."""
    ids = pd.read_parquet(f'{RAW}/players.parquet', columns=['gsis_id', 'pfr_id']).dropna().drop_duplicates('pfr_id')
    ids = ids.set_index('pfr_id').gsis_id
    rows = []
    for y in range(2013, nflweek.current().season + 1):
        path = f'{RAW}/snap_counts_{y}.parquet'
        if not os.path.exists(path):
            continue
        q = pd.read_parquet(path, columns=['game_id', 'season', 'game_type', 'week', 'pfr_player_id', 'team', 'offense_snaps'])
        q = q[(q.game_type == 'REG') & (q.week <= 17)].copy()
        q['tm_snaps'] = q.groupby(['game_id', 'team']).offense_snaps.transform('max')
        q = q[q.offense_snaps > 0]
        q['player_id'] = q.pfr_player_id.map(ids)
        rows.append(q.dropna(subset=['player_id']))
    q = pd.concat(rows, ignore_index=True)
    q['season'] = q.season.astype(int)
    q['gs'] = 1
    agg = lambda z: z.groupby(['player_id', 'season'])[['offense_snaps', 'tm_snaps', 'gs']].sum()
    return agg(q[q.week <= week_now]), agg(q)


def team_scoring(week_now):
    """Each team's points a game through week 12 of each season."""
    s = pd.read_parquet(f'{RAW}/sched.parquet')
    s = s[(s.game_type == 'REG') & (s.week <= week_now) & s.home_score.notna()]
    a = pd.concat([s[['season', 'home_team', 'home_score']].set_axis(['season', 'team', 'pf'], axis=1),
                   s[['season', 'away_team', 'away_score']].set_axis(['season', 'team', 'pf'], axis=1)])
    return a.groupby(['season', 'team']).pf.mean()


def contracts():
    c = pd.read_parquet(f'{RAW}/contracts.parquet', columns=['gsis_id', 'year_signed', 'years', 'value', 'apy_cap_pct', 'guaranteed', 'draft_year'])
    c = c[c.gsis_id.notna() & (c.year_signed > 1990)].copy()
    c['gsis_id'] = c.gsis_id.astype(str)
    return c.sort_values(['gsis_id', 'year_signed', 'value'])


def contract_cols(B):
    """The contract in force at each base season (the latest signed in or before it): cap share, years left, rookie
    deal, guaranteed share; missing where OverTheCap's history (nflverse) has none for the player then."""
    C = contracts()
    cd = {k: g[['year_signed', 'years', 'value', 'apy_cap_pct', 'guaranteed', 'draft_year']].values for k, g in C.groupby('gsis_id')}
    ca, cl, cr, cg = [], [], [], []
    for p, t in zip(B.player_id, B.t):
        v = cd.get(p)
        if v is None or not (v[:, 0] <= t).any():
            ca.append(np.nan); cl.append(np.nan); cr.append(np.nan); cg.append(np.nan)
            continue
        r = v[v[:, 0] <= t][-1]
        ca.append(r[3]); cl.append(np.clip(r[0] + r[1] - 1 - t, -1, 6)); cr.append(float(r[0] == r[5]))
        cg.append(r[4] / r[2] if r[2] and r[2] > 0 else np.nan)
    B['c_apy'], B['c_left'], B['c_rookie'], B['c_gtd'] = ca, cl, cr, cg
    return B


def add_features(B, d, LV, te_bonus, week_now):
    """B: dynasty_title.py's base rows (player_id, t, pos, level, level_raw, p1, g1, p2, g2, pick, ...); d: its weekly
    points (pts_lg, xpts). Usage and expected points 3:2:1 like the level, recent seasons apart, draft, contract, team."""
    e, f, num = usage_rows(d, te_bonus, week_now)
    E = e.reindex(list(zip(B.player_id, B.t))).fillna(0.0).values
    F1 = f.reindex(list(zip(B.player_id, B.t - 1))).fillna(0.0).values
    F2 = f.reindex(list(zip(B.player_id, B.t - 2))).fillna(0.0).values
    S = pd.DataFrame(3 * E + 2 * F1 + F2, columns=num + ['g'], index=B.index)
    n = S.g.replace(0, np.nan)
    lv = B.pos.map(LV)
    B = B.copy()
    B['xlevel'] = S.xpts_lg / n - lv
    B['tgt_pg'] = S.targets / n
    B['car_pg'] = S.carries / n
    B['air_pg'] = S.receiving_air_yards / n
    B['rush_pg'] = S.rushing_yards / n
    B['att_pg'] = S.attempts / n
    B['pyd_pg'] = S.passing_yards / n
    B['tshare'] = S.targets / S.tm_targets.replace(0, np.nan)
    B['rshare'] = S.carries / S.tm_carries.replace(0, np.nan)
    B['ashare'] = S.receiving_air_yards / S.tm_receiving_air_yards.replace(0, np.nan)
    Ed = pd.DataFrame(E, columns=num + ['g'], index=B.index)
    B['ppg_t'] = (Ed.pts_lg / Ed.g.replace(0, np.nan)) - lv
    B['ppg_1'] = (B.p1 / B.g1.replace(0, np.nan)) - lv
    B['ppg_2'] = (B.p2 / B.g2.replace(0, np.nan)) - lv
    B['tshare_t'] = Ed.targets / Ed.tm_targets.replace(0, np.nan)
    B['lvl'] = B.level - lv
    B['lvl_raw'] = B.level_raw - lv
    B['logpick'] = np.log(B.pick.clip(1, 300))
    tm = d[d.week <= week_now].sort_values('week').groupby(['player_id', 'season']).team.last()    # his last team in t
    ts = team_scoring(week_now)
    B['tm_ppg'] = [ts.get((t, tm.get((p, t))), np.nan) for p, t in zip(B.player_id, B.t)]
    if any(f in FEATS for f in CONTRACT_FEATS):
        B = contract_cols(B)
    if 'snap' in FEATS:
        se, sf = snap_rows(week_now)
        Es = se.reindex(list(zip(B.player_id, B.t)))
        F1s = sf.reindex(list(zip(B.player_id, B.t - 1))).fillna(0.0)
        F2s = sf.reindex(list(zip(B.player_id, B.t - 2))).fillna(0.0)
        num = 3 * Es.offense_snaps.fillna(0.0).values + 2 * F1s.offense_snaps.values + F2s.offense_snaps.values
        den = 3 * Es.tm_snaps.fillna(0.0).values + 2 * F1s.tm_snaps.values + F2s.tm_snaps.values
        B['snap'] = np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)
        B['snap_t'] = (Es.offense_snaps / Es.tm_snaps).values
        B['gsnap_t'] = Es.gs.values
    if any(f in FEATS for f in QB_NOW_FEATS + QB_NEXT_FEATS):
        B = qb_cols(B, d, LV, week_now)
    if any(f in FEATS for f in QB_ROLE_FEATS + QB_START_FEATS):
        B = qbjob_cols(B, d, week_now)
    B['posc'] = B.pos.map({p: i for i, p in enumerate(POSL)})
    return B


def folds(player_ids):
    """Each player's group (0-9) for held-out checks: the same draw in fair_test.py and dynasty_title.py."""
    ids = np.sort(pd.Series(player_ids).unique())
    return dict(zip(ids, np.random.default_rng(SEED).integers(0, NF, len(ids))))


def stacked(D, target='y'):
    """One row per base row and season ahead (1-5) whose outcome season is complete."""
    through = nflweek.current().through
    rows = []
    for h in range(1, 6):
        q = D[D.t <= through - h] if target == 'y' else D[(D.t <= through - h) & D[f'ar{h}']]
        rows.append(q.assign(h=h, yy=q[f'{target}{h}'].values))
    return pd.concat(rows)


def fit(D, n_jobs=2, settings=None, feats=None, seed=7):
    """Fit on base rows D (with add_features' columns and y1-y5, the line's title odds each season ahead)."""
    import lightgbm as lgb
    st = stacked(D)
    feats = feats or GFEATS
    return lgb.LGBMRegressor(verbose=-1, n_jobs=n_jobs, random_state=seed, **(settings or SETTINGS)).fit(
        st[feats], st.yy, categorical_feature=['posc'] if 'posc' in feats else 'auto')


def fit_predict(D, X, seeds=1, feats=None):
    """predict(fit(D), X), averaged over `seeds` fits with different random draws of rows and features (seeds 7, 8, ...):
    one fit's draw moves a player's value by a point or two (Dec 1, 2026: Coleman 8.1-10.8 over ten seeds)."""
    return np.mean([predict(fit(D, feats=feats, seed=7 + i), X, feats=feats) for i in range(seeds)], axis=0)


def predict(model, X, feats=None):
    """n x 5: title odds 1-5 seasons ahead (the line's unit, before recalibration)."""
    feats = feats or GFEATS
    return np.column_stack([np.maximum(0, model.predict(X.assign(h=h)[feats])) for h in range(1, 6)])
