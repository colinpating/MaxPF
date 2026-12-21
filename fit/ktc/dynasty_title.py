"""Baseline retained for comparison. Since December 17, one_method.py supplies veteran
value points and the low-value adjustment. Rows marked method=one bypass the old
calibration. The annual time discount in recal.py still applies.

Dynasty title odds: each veteran's title odds over the next seasons.

Since Nov 30, 2026, evening (Colin: "Yes put the mix in"; "if rb is a tie I'd rather keep everything on the same
basis"): every position, RBs too, is half the Marcel-style projection (marcel_fit, marcel: least-squares fits by position
and season ahead, level and age to points a game, availability, age and level to games) and half a boosted tree model
(boosted.py: production, age, draft pick, usage and team scoring; contracts until Dec 2). Since Dec 2 (Colin: "I guess I could imagine
a more dynamic blend between the boosted and the marcel as Marcel gets more data"), half and half through week 12, then
the boosted share falls in a straight line to a quarter at week 17, the whole season (boosted.share_at; cut_test.py). Held out (fair_test.py: base seasons
2014-2020, players in ten groups, each method with its own recalibration), against the projection before it (Marcel,
comparables for RBs): trade accuracy 85.8% to 86.7% in Super Dynasty and 85.9% to 86.7% in Die Nasty, squared error
-3.9% and -4.3%; most of it in players' first two NFL seasons and at RB. Backs get their own age multiplier in the
season-by-age correction (recal.fit_chain). Players hurt all of 2026 so far keep the Marcel-style projection alone (the
boosted model never saw a base season without games).
The held-out rows (same design) are written as the check recal.py fits on, and the season-by-age correction and the top
pull-in are fitted on them here (season_age_<league>.json), so the calibration always matches the projection.
--boost=w sets the boosted share (0 for Marcel alone); --comps runs the comparables for everyone, without it.

Before (Nov 30, morning; Colin: "is Marcel style projection better than the comp style we use?" ... "Ok yes please"):
QBs, WRs and TEs Marcel-style, RBs on the comparable players below. Held out 2016-2020, five seasons after
recalibration: 0.590 against 0.573 (Super Dynasty), 0.526 against 0.515 (Die Nasty); see README "The projection".

Comparable players: the same position, seasons 2013-2025, weighted by how close they were in production (points a game
over the last three seasons, counted 3:2:1 from the latest), age and share of games played. What they went on to produce 1-5
seasons later (nothing for a player out of the league) is averaged with those weights (locally linear in production, so
the very best aren't pulled toward the middle). The following levels and title rates reproduce this historical
baseline only. For both sides of today's trade prices see one_method.LV and the payout table in README.md.
  sf  (Super Dynasty): QB 13.43, RB 7.84, WR 8.29, TE 7.74 (1.00 per TE catch); 0.06070 per 100 points
  1qb (Die Nasty):     QB 18.59, RB 9.59, WR 10.16, TE 8.42, half PPR for everyone;              0.094 per 100 points
--curve puts each season on the replays' big-season curve instead (curve.py), before averaging. Not adopted: tested in
the prospect model on Nov 29, the curve's lower levels ranked players' title odds over three seasons slightly worse
than the line, whose higher bar already rewards big seasons (NFL-prospect-model NEXT_STEPS.md, "Big-season target").

Since Nov 30, 2026 (Colin: Jonah Coleman, a 4th-round rookie with 6 games, came out the No. 2 back):
- Every past season is cut at week 12, where 2026 is, so a 2026 player's comparables had as many games behind their
  numbers as he has (before, a full past season stood against 11 weeks of 2026). Since the weekly refresh (Nov 30,
  night) the week is the latest the data has (nflweek.py).
- The production level is pulled toward the position's typical level by 12 games' weight (3:2:1 weighted, so four
  games of the latest season): six games at 14.9 a game count as 12.0.
- Since Dec 1, 2026 (Colin: "I think we should use the maxpf weights everywhere for consistency if it doesn't make
  things worse"): the base season and the two before are weighted as MaxPF's next-season level weights them, 1 : d : d^2
  by games with d by position for the week the base seasons are cut at (maxpf/next_params.json; at week 12 QB 0.40,
  RB 0.34, WR 0.46, TE 0.39), not 3:2:1 (0.67 and 0.33), in the Marcel-style level, the level the boosted model sees and
  the QBs' recent seasons held flat; the pull stays four games of the latest season. Held out through the whole chain
  (weights_test.py), Super Dynasty trade accuracy 86.67% to 86.84%, squared error -0.5%, rank 0.559 to 0.562; Die Nasty
  86.73% to 86.96%, -0.6%, 0.492 to 0.498. Backs gain most; quarterbacks lose a little. Held out, short runs at high levels had been
  over-projected by a fifth to a third against everyone else; ranking accuracy is unchanged (0.558 either way).
- recal.py recalibrates players in their first two seasons by draft round (see there).
- Quarterbacks mix the comparables with their recent seasons held flat, 70:30: held out, comparables alone ranked QBs
  0.561 (Super Dynasty) and 0.411 (Die Nasty), recent form alone 0.543 and 0.435, the mix 0.574 and 0.440 (flat from
  50:50 to 80:20). Backs, receivers and tight ends gain nothing from it.

- Touchdowns at what usage predicts (Nov 30, Colin: "look at available research"): touchdowns are the noisiest part of
  fantasy scoring, and expected touchdowns from usage hold up better year to year (PFF; Mike Clay's touchdown
  regression at ESPN). So the level counts QB, WR and TE touchdowns at ffopportunity's expected touchdowns from their
  usage (the outcomes stay actual). Held out, same players: three seasons 2016-2022, 0.659 to 0.663 Super Dynasty and
  0.632 to 0.639 Die Nasty; five seasons 2016-2020 after recalibration, 0.567 to 0.573 and 0.504 to 0.515 (above zero
  in 96% and 98% of resamples); gains at QB, WR and TE. RBs lost (0.653 to 0.634 over three seasons), so they keep
  their actual touchdowns.
- Age curves, tested and not used (Colin, Nov 30: "use age curve... when we have more data on who a player is";
  "per game projection with an age curve should stabilize after like 2 seasons"). Half from smooth age curves for
  players with three full seasons behind them ranked them a little better held out (curve_blend_check.py) but everyone
  the same, and half of that was Travis Kelce and Tom Brady. Split apart (pergame_check.py), the curve's points a game
  were no better than the comparables' after two or three seasons (about even for durable players, worse for those who
  missed games), and its games (the position's average for everyone) undercounted durable players. Comparables split
  into points a game and games ranked everyone slightly better (0.571 against 0.567; 0.513 against 0.504) but put the
  top players far too high (top 6 a season came in at 0.62 of their five-season projection, against 0.81 for the
  comparables whole), and the curve blend lifted the very best too (Jahmyr Gibbs). The comparables, whole, stay.

usage: python3 dynasty_title.py [sf|1qb] [--boost=w] [--comps] [--curve] [--week=N]
       (writes /tmp/nfl/ktc/dynasty_title[_1qb][tag].csv and its check; with the page's settings also season_age_<league>.json here)
"""
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, '/home/claude/maxpf'); sys.path.insert(0, '/home/claude/maxpf/fit'); sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
from history import weekly
import curve
import nflweek

CURVE = '--curve' in sys.argv
LINE = not CURVE
# The level (not the outcomes) counts touchdowns at what usage predicts (ffopportunity's expected touchdowns) for QBs,
# WRs and TEs; RBs keep their actual touchdowns (Nov 30, from the research Colin asked for; see the top).
# --tdreg=w mixes w x expected + (1 - w) x actual (default 1; 0 turns it off); --tdskip=RB,... leaves positions as they are.
TDREG = float(next((a.split('=')[1] for a in sys.argv if a.startswith('--tdreg=')), 1))
TDSKIP = next((a.split('=')[1].split(',') for a in sys.argv if a.startswith('--tdskip=')), ['RB'])
COMPS = '--comps' in sys.argv  # the comparables (the projection until Nov 30) for everyone, without the boosted half
MARCEL_POS = [] if COMPS else ['QB', 'RB', 'WR', 'TE']   # RBs too since Nov 30, evening (a tie alone; same basis for all)
import boosted
# --boost=w: the boosted model's share for everyone (0 for Marcel alone); without it, boosted.share_at the week the base
# seasons are cut at (Dec 2, 2026: 0.5 through week 12, then down to 0.25 at week 17; cut_test.py)
BOOST_ARG = next((float(a.split('=')[1]) for a in sys.argv if a.startswith('--boost=')), None)
# --weights=maxpf: past seasons weighted as MaxPF's next-season level does (1 : d : d^2 by games, d by position fitted
# for the week the base seasons are cut at; maxpf/next_params.json) instead of 3:2:1 (Dec 1, 2026; Colin: "I think we
# should use the maxpf weights everywhere for consistency if it doesn't make things worse")
# Since Dec 1 the page's (weights_test.py: as good or better in both leagues); --weights=321 is the old 3:2:1.
WEIGHTS = next((a.split('=')[1] for a in sys.argv if a.startswith('--weights=')), 'maxpf')
# --seeds=N: the page's boosted model averaged over N fits with different random draws of rows and features (Dec 1, 2026;
# Colin, on Antonio Williams, Jeanty and Dak looking high: "Ok test both"). One fit's draw moved a player by a point or two
# (Williams' boosted half 9.4-15.3 over ten seeds). seeds_test.py: ten, with the chain from the one-fit check, held out
# Super Dynasty trade accuracy +0.03pp, squared error -0.4%; the check itself (--check-seeds) stays one fit, so a refresh
# takes about as long as before.
SEEDS = int(next((a.split('=')[1] for a in sys.argv if a.startswith('--seeds=')), 10))
CHECK_SEEDS = int(next((a.split('=')[1] for a in sys.argv if a.startswith('--check-seeds=')), 1))
# --week=N: every base season cut at week N instead of 2026's latest (Dec 2, 2026; Colin, on the weekly refresh: "Is that
# logical for something we'll continue to update every week?"), to run the held-out check at other points of the season
# (cut_test.py). Only the check means anything then: 2026's own rows are cut where 2026 is.
WEEK_ARG = next((int(a.split('=')[1]) for a in sys.argv if a.startswith('--week=')), None)
# --gbm=small|big: the boosted model with other tree settings (boosted.ALT), for cut_test.py
GBM = next((a.split('=')[1] for a in sys.argv if a.startswith('--gbm=')), None)
if GBM:
    boosted.SETTINGS = boosted.ALT[GBM]
# --snaps: snap shares among the boosted model's inputs (boosted.SNAP_FEATS; snap_test.py)
SNAPS = '--snaps' in sys.argv
if SNAPS:
    boosted.use_snaps()
# --drop=contract,team,<input>: leave inputs out of the boosted model (Dec 2; Colin: "I don't get why contracts helps if
# they're all basically on rookie contracts when this model is being used")
CONTRACTS = '--contracts' in sys.argv          # the contract inputs back (the boosted model of Nov 30 to Dec 2)
if CONTRACTS:
    boosted.use_contracts()
# --qb=now|next|now,next: his team's quarterback among the boosted model's inputs (boosted.QB_NOW_FEATS, QB_NEXT_FEATS; qb_test.py)
QBL = next((a.split('=')[1].split(',') for a in sys.argv if a.startswith('--qb=')), [])
if QBL:
    boosted.use_qb(QBL)
# --qbjob=role|start|role,start: a quarterback's own job among the boosted model's inputs (boosted.QB_ROLE_FEATS,
# QB_START_FEATS; qbjob_test.py)
QBJ = next((a.split('=')[1].split(',') for a in sys.argv if a.startswith('--qbjob=')), [])
if QBJ:
    boosted.use_qbjob(QBJ)
# --starters=<csv>: next season's expected week-1 quarterbacks (a column player_id or name), for the offseason page once
# jobs are clear. Every other QB's seasons ahead are scaled down by the factors the held-out check measures for QBs who
# weren't their team's week-1 passer the next season (qbjob_test.py, Dec 4, 2026: about 0.4 in season 1, about half
# after; trade accuracy +0.15 and +0.11 points, QBs alone +1.0 and +2.0). Without it nothing changes.
STARTERS = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--starters=')), None)
START_K = 20.0                 # flagged QB-seasons of weight that pull each factor toward 1 (5 and 50 also tested)
DROP = next((a.split('=')[1].split(',') for a in sys.argv if a.startswith('--drop=')), [])
if DROP:
    boosted.drop_feats(DROP)
assert WEIGHTS in ('321', 'maxpf'), WEIGHTS
WEEK_NOW, POSS_NOW = nflweek.week_now()   # 2026 through its latest week (12 and 11 games on Nov 30); every past base season is cut at the same week
if WEEK_ARG is not None:
    WEEK_NOW, POSS_NOW = WEEK_ARG, nflweek.poss_at(WEEK_ARG)
BOOST = 0.0 if COMPS else (BOOST_ARG if BOOST_ARG is not None else boosted.share_at(WEEK_NOW))
TAG = (('_curve' if CURVE else '') + (f'_td{TDREG:g}' if TDREG != 1 else '') + ('_skip' + ''.join(TDSKIP) if TDSKIP != ['RB'] else '')
       + ('_comps' if COMPS else '') + (f'_boost{BOOST:g}' if not COMPS and BOOST_ARG is not None and BOOST_ARG != boosted.share_at(WEEK_NOW) else '')
       + ('_w321' if WEIGHTS == '321' else '') + (f'_s{SEEDS}' if SEEDS != 10 else '') + (f'_cs{CHECK_SEEDS}' if CHECK_SEEDS != 1 else '')
       + (f'_wk{WEEK_ARG}' if WEEK_ARG is not None else '') + (f'_g{GBM}' if GBM else '') + ('_snaps' if SNAPS else '') + ('_qb' + ''.join(QBL) if QBL else '') + ('_qbjob' + ''.join(QBJ) if QBJ else '') + ('_contracts' if CONTRACTS else '') + ('_drop-' + '-'.join(DROP) if DROP else ''))
PAGE = TAG == ''               # the page's settings: write the season-by-age correction where recal.py reads it
LG = next((a for a in sys.argv[1:] if not a.startswith('--')), 'sf')
assert LG in ('sf', '1qb'), LG
# Frozen comparison basis only. The page uses one_method for veterans.
LV = dict(QB=13.43071621, RB=7.84349131, WR=8.28816864, TE=7.73679126) if LG == 'sf' else dict(QB=18.59025, RB=9.5895, WR=10.164, TE=8.42325)
K = 0.06070 if LG == 'sf' else 0.094
TE_BONUS = 0.50 if LG == 'sf' else 0.0      # extra points a catch for tight ends
SUF = '' if LG == 'sf' else '_1qb'
POSS = 16                      # games a full fantasy season (weeks 1-17, a bye)
SHRINK = 12                    # weighted games (3:2:1) of the position's typical level mixed into each player's level
                               # (with MaxPF's weights, 12 / 3 = 4: the same four games of the latest season)
QB_MIX = 0.7                   # quarterbacks: this much projection, the rest recent seasons held flat
H = 5
BW = dict(level={'QB': 2.0, 'RB': 1.5, 'WR': 1.5, 'TE': 1.5}, age=1.5, avail=0.2)

d = weekly('/tmp/nfl/raw', 2012, 2026)
d = d[(d.season != 2026) | (d.week <= WEEK_NOW)].copy()   # a Thursday game of an unfinished week waits (Dec 17, 2026)
d = d[(d.week <= 17) & d.position.isin(['QB', 'RB', 'WR', 'TE'])].copy()
d['pts_lg'] = d.pts + np.where(d.position == 'TE', TE_BONUS * d.receptions.fillna(0), 0.0)
d['pts_lvl'] = d.pts_lg
if TDREG:
    _td = []
    for _y in range(2012, 2027):
        _e = pd.read_parquet(f'/tmp/nfl/raw/ep_weekly_{_y}.parquet', columns=['season', 'week', 'player_id', 'pass_touchdown_diff',
                                                                            'rec_touchdown_diff', 'rush_touchdown_diff'])
        _e = _e[_e.player_id.notna()]
        _td.append(_e.assign(tdluck=4 * _e.pass_touchdown_diff.fillna(0) + 6 * (_e.rec_touchdown_diff.fillna(0) + _e.rush_touchdown_diff.fillna(0)),
                             season=_e.season.astype(int), week=_e.week.astype(int), player_id=_e.player_id.astype(str))
                   [['season', 'week', 'player_id', 'tdluck']])
    _td = pd.concat(_td).groupby(['season', 'week', 'player_id'], as_index=False).tdluck.sum()
    d = d.merge(_td, on=['season', 'week', 'player_id'], how='left')
    d['pts_lvl'] = d.pts_lg - TDREG * d.tdluck.fillna(0.0) * ~d.position.isin(TDSKIP)
pos = d.groupby('player_id').position.agg(lambda s: s.value_counts().index[0])
info = d.groupby('player_id').agg(name=('player_display_name', 'last'), birth=('birth_date', 'first'),
                                  rookie=('rookie_season', 'first'), pick=('draft_pick', 'first'))
info['pos'] = pos


def seasons(x, col='pts_lg'):
    return x.groupby(['player_id', 'season']).agg(g=('pts', 'size'), pts=(col, 'sum')).reset_index()


FULL = seasons(d)
FULL['pos'] = FULL.player_id.map(pos)
# each season's title odds, percentage points: the straight line at the measured levels, or the replays' curve
FULL['value'] = (K * np.maximum(0.0, FULL.pts - FULL.pos.map(LV) * FULL.g) if LINE
                 else curve.title_odds(FULL.pts.values, FULL.g.values, FULL.pos.values, LG))


def maxpf_decay(week):
    """MaxPF's next-season decay per season back, by position, for base seasons cut after `week` (its plain form, fitted
    at seven points of the season; interpolated as the app does). Week 17 is the trade check's whole season (it leaves
    out week 18), so from there it takes MaxPF's whole-season fit (Dec 2, 2026; before, two thirds of it and a third of
    week 15's)."""
    from maxpf import nextmodel
    a, b, t = nextmodel.bracket(18 if week >= 17 else week)
    P = nextmodel.params()['by_cut']
    return {p: (1 - t) * P[a]['level'][p]['plain']['d'] + t * P[b]['level'][p]['plain']['d'] for p in ('QB', 'RB', 'WR', 'TE')}


def build():
    """One row per player and base season t: production through week 12 of t with the full seasons t-1 and t-2,
    age, share of games played, draft pick and NFL seasons before t; outcomes t+1..t+5 (full seasons)."""
    base = seasons(d[d.week <= WEEK_NOW], 'pts_lvl').rename(columns={'season': 't'})
    base['pa'] = seasons(d[d.week <= WEEK_NOW]).pts.values               # actual points (the same rows, same order)
    f = seasons(d, 'pts_lvl')[['player_id', 'season', 'g', 'pts']]          # = FULL's unless --tdreg
    f['pa'] = seasons(d).pts.values
    p1 = f.rename(columns={'season': 't', 'g': 'g1', 'pts': 'p1', 'pa': 'p1a'}).assign(t=lambda z: z.t + 1)
    p2 = f.rename(columns={'season': 't', 'g': 'g2', 'pts': 'p2', 'pa': 'p2a'}).assign(t=lambda z: z.t + 2)
    B = base.merge(p1, on=['player_id', 't'], how='left').merge(p2, on=['player_id', 't'], how='left')
    # players hurt all of 2026 so far keep their 2025 and 2024 lines
    hurt = FULL[(FULL.season == 2025) & ~FULL.player_id.isin(FULL[FULL.season == 2026].player_id)][['player_id']]   # noqa
    hurt = hurt.assign(t=2026, g=0, pts=0.0, pa=0.0).merge(p1, on=['player_id', 't'], how='left').merge(p2, on=['player_id', 't'], how='left')
    B = pd.concat([B, hurt], ignore_index=True)
    B[['g1', 'g2', 'p1', 'p2', 'p1a', 'p2a']] = B[['g1', 'g2', 'p1', 'p2', 'p1a', 'p2a']].fillna(0)
    B['n'] = 3 * B.g + 2 * B.g1 + B.g2                       # three seasons, the latest counted three times
    B['level_raw'] = (3 * B.pts + 2 * B.p1 + B.p2) / B.n.replace(0, np.nan)
    B['level_sel'] = (3 * B.pa + 2 * B.p1a + B.p2a) / B.n.replace(0, np.nan)   # actual points: who is tested, whatever --tdreg
    I = info.reindex(B.player_id)
    B['name'], B['pos'] = I.name.values, I.pos.values
    shrink = SHRINK
    if WEIGHTS == 'maxpf':
        dd = B.pos.map(maxpf_decay(WEEK_NOW)).fillna(0.5)
        B['n'] = B.g + dd * B.g1 + dd ** 2 * B.g2           # the latest season's games count one each
        B['level_raw'] = (B.pts + dd * B.p1 + dd ** 2 * B.p2) / B.n.replace(0, np.nan)
        shrink = SHRINK / 3                                 # the same pull: four games of the latest season
    ok = (B.g + B.g1 >= 4) & B.level_raw.notna()
    typical = (B.level_raw * B.n)[ok].groupby(B.pos[ok]).sum() / B.n[ok].groupby(B.pos[ok]).sum()
    B['level'] = (B.n * B.level_raw + shrink * B.pos.map(typical)) / (B.n + shrink)
    B['age'] = (pd.to_datetime(B.t.astype(str) + '-09-01') - pd.to_datetime(I.birth.values)).dt.days.values / 365.25
    B['pick'] = I.pick.fillna(300).values                    # undrafted: 300
    B['exp'] = B.t - I.rookie.values                         # NFL seasons before t (0: a rookie in t)
    poss_prev = np.where((B.g1 > 0) | (B.t - 1 >= I.rookie.values), POSS, 0)
    B['avail'] = (B.g + B.g1) / (POSS_NOW + poss_prev)
    B['g_prev'] = B.g1
    for h in range(1, H + 1):
        y = FULL[['player_id', 'season', 'value', 'g', 'pts']].rename(columns={'season': 't', 'value': f'y{h}'}).assign(t=lambda z: z.t - h)
        B = B.merge(y, on=['player_id', 't'], how='left')
        B[f'y{h}'] = B[f'y{h}'].fillna(0.0)
        B[f'gm{h}'] = B.g_y.fillna(0.0) if 'g_y' in B else 0.0          # games h seasons later (0 out of the league)
        B[f'pg{h}'] = np.where(B[f'gm{h}'] >= 6, B.pts_y / B[f'gm{h}'].clip(lower=1), np.nan)   # points a game, 6+ games
        B = B.drop(columns=['g_y', 'pts_y']).rename(columns={'g_x': 'g', 'pts_x': 'pts'})
    return B.dropna(subset=['level', 'age']).reset_index(drop=True), typical


B, TYPICAL = build()

# ---- smooth age curves by position: tested on Nov 30 (curve_blend_check.py, pergame_check.py), not used ----
_F = FULL.copy()
_F['age'] = [(pd.Timestamp(f'{s}-09-01') - pd.to_datetime(info.birth.get(p))).days / 365.25 if pd.notna(info.birth.get(p)) else np.nan
             for p, s in zip(_F.player_id, _F.season)]
_F = _F.dropna(subset=['age'])
_F['ppg'] = _F.pts / _F.g
_ix = _F.set_index(['player_id', 'season'])
_tr = []
for _r in _F[(_F.g >= 6) & (_F.season <= 2024)].itertuples():       # 2025 to 2026 isn't over yet
    _q = _ix.loc[(_r.player_id, _r.season + 1)] if (_r.player_id, _r.season + 1) in _ix.index else None
    _tr.append(dict(pid=_r.player_id, pos=_r.pos, s=_r.season, age=_r.age, ppg=_r.ppg, g=_r.g, back=_q is not None and _q.g >= 6,
                    ppg1=_q.ppg if _q is not None and _q.g >= 6 else np.nan, g1=_q.g if _q is not None else 0))
TR = pd.DataFrame(_tr)
CURVE_AGES = np.arange(17, 48)


def fit_curve(pos, hold=None, drop=()):
    """The position's age curve (smoothed year-to-year change in points a game for players who kept playing), the
    spread around it, the chance of a 6-game season next year (logistic in age, age squared and level) and games
    when playing; leaving out transitions from base season hold, and those of the players in drop from hold on
    (their own futures, when they are the ones being projected)."""
    from scipy.optimize import minimize
    D = TR[(TR.pos == pos) & (TR.s != hold)]
    if len(drop):
        D = D[~(D.pid.isin(drop) & (D.s >= hold))]
    Bk = D[D.back]
    w = 2 / (1 / Bk.g + 1 / Bk.g1)
    dd = (Bk.ppg1 - Bk.ppg).values
    curve = {}
    for a in CURVE_AGES:
        k = np.exp(-0.5 * ((Bk.age.values - (a + 0.5)) / 2.0) ** 2) * w.values
        X = np.c_[np.ones(len(Bk)), Bk.age.values - (a + 0.5)]
        WX = X * k[:, None]
        curve[a] = float(np.linalg.solve(X.T @ WX + 1e-9 * np.eye(2), WX.T @ dd)[0])
    at = lambda a: curve[min(max(int(np.floor(a)), CURVE_AGES[0]), CURVE_AGES[-1])]
    pred = Bk.ppg.values + np.array([at(a) for a in Bk.age.values])
    sd = float(np.sqrt(np.average((Bk.ppg1.values - pred) ** 2, weights=w)))
    x = np.c_[np.ones(len(D)), D.age.values - 27, (D.age.values - 27) ** 2, D.ppg.values - LV[pos]]
    y = D.back.values.astype(float)
    beta = minimize(lambda b: -np.sum(y * (x @ b) - np.logaddexp(0, x @ b)) + 0.01 * b @ b, np.zeros(4), method='BFGS').x
    return at, sd, beta, float(Bk.g1.mean())


def curve_projection(m, x, H=5):
    """Title odds for seasons 1..H from the age curve: his level moved along it, the chance he's still playing,
    a normal spread, title odds above the level (the replays' straight line)."""
    from scipy.stats import norm
    at, sd, beta, games = m
    lv = LV[x.pos]
    level, age, alive, out = x.level, x.age, 1.0, []
    for h in range(1, H + 1):
        alive *= 1 / (1 + np.exp(-(beta @ np.array([1, age - 27, (age - 27) ** 2, level - lv]))))
        level = level + at(age)
        age += 1
        z = (level - lv) / sd
        out.append(alive * games * K * ((level - lv) * norm.cdf(z) + sd * norm.pdf(z)))
    return out


def _gx(D, lv):
    a = D.age.values - 27
    return np.c_[np.ones(len(D)), D.avail.values, a, a ** 2, D.level.values - lv]


def _px(D):
    return np.c_[np.ones(len(D)), D.level.values, D.age.values - 27]


def marcel_fit(pool, h, lv):
    """The Marcel-style pieces for h seasons ahead, fitted on the pool's players (by least squares): games (0 for those
    out of the league) on availability, age, age squared and level; points a game (seasons of 6+ games) on level and
    age; the spread of points a game around that."""
    q = pool[pool.t <= 2025 - h]
    g = np.linalg.lstsq(_gx(q, lv), q[f'gm{h}'].values, rcond=None)[0]
    r = q[q[f'pg{h}'].notna()]
    b = np.linalg.lstsq(_px(r), r[f'pg{h}'].values, rcond=None)[0]
    return g, b, float(np.std(r[f'pg{h}'].values - _px(r) @ b))


def marcel(fits, X, lv):
    """Title odds for each row of X, one column per season ahead: games x the line's title odds a game above the level,
    with points a game spread normally around the projection."""
    from scipy.stats import norm
    out = []
    for g, b, sd in fits:
        games = np.clip(_gx(X, lv) @ g, 0, 17)
        ppg = _px(X) @ b
        z = (ppg - lv) / sd
        out.append(games * K * ((ppg - lv) * norm.cdf(z) + sd * norm.pdf(z)))
    return np.array(out).T


def predict(comps, h, x):
    """Kernel-weighted average of the comparable players' value h seasons later, adjusted for where he sits within
    them by slopes in production and in age taken over a neighbourhood twice as wide (steadier than purely local
    slopes). The age slope (since Nov 30, 2026; Colin: "are we not building actual age curves?") keeps an older
    player's projection from leaning toward his younger comparables, who outnumber his older ones: held out, players
    28 and up were projected 0.79 of the way right over five seasons without it, 0.82 with it (Die Nasty 0.77, 0.81),
    ranking unchanged; horizon_check.py's season-by-age correction takes the rest."""
    c = comps[comps.t <= 2025 - h]
    y, L, A = c[f'y{h}'].values, c.level.values, c.age.values

    def kern(widen):
        return np.exp(-0.5 * (((L - x.level) / (BW['level'][x.pos] * widen)) ** 2 + ((A - x.age) / (BW['age'] * widen)) ** 2
                              + ((c.avail.values - x.avail) / (BW['avail'] * widen)) ** 2))
    for widen in (1.0, 1.5, 2.25):
        w = kern(widen)
        if w.sum() ** 2 / (w ** 2).sum() >= 12:
            break
    w2 = kern(widen * 2)
    mL, mA, my = np.average(L, weights=w2), np.average(A, weights=w2), np.average(y, weights=w2)
    X = np.c_[L - mL, A - mA]
    WX = X * w2[:, None]
    bL, bA = np.linalg.solve(X.T @ WX + 1e-9 * np.eye(2), WX.T @ (y - my))
    return max(0.0, float(np.average(y, weights=w) + bL * (x.level - np.average(L, weights=w)) + bA * (x.age - np.average(A, weights=w))))


def flat(x):
    """A season's title odds if he repeats his recent seasons: his level (unshrunk) over a full share of games."""
    gn = POSS * min(1.0, x.avail)
    return K * max(0.0, x.level_raw - LV[x.pos]) * gn if LINE else float(curve.title_odds(x.level_raw * gn, gn, x.pos, LG)[0])


def heldout(P, now_cols):
    """Base seasons 2014-2020 held out one at a time and players in ten groups (boosted.folds), a player's own seasons
    never in his training data: seasons 1-5 projected the page's way (Marcel-style or comparables by MARCEL_POS, BOOST
    of the boosted model, QBs 70:30 with recent seasons held flat). fair_test.py's design, so the calibration fitted on
    these rows is the one that was tested."""
    rows = []
    for t in range(2014, 2021):
        for k in range(boosted.NF):
            tr = P[(P.t != t) & (P.fold != k)]
            te = P[(P.t == t) & (P.fold == k) & P.test]
            G = boosted.fit_predict(tr, te, CHECK_SEEDS) if BOOST > 0 else np.zeros((len(te), H))
            for p in LV:
                q = (te.pos == p).values
                if not q.any():
                    continue
                tp, cp = te[q], tr[tr.pos == p]
                if p in MARCEL_POS:
                    M = marcel([marcel_fit(cp, h, LV[p]) for h in range(1, H + 1)], tp, LV[p])
                else:
                    M = np.array([[predict(cp, h, x) for h in range(1, H + 1)] for _, x in tp.iterrows()])
                pr = (1 - BOOST) * M + BOOST * G[q]
                fl = np.array([flat(x) for _, x in tp.iterrows()])
                if p == 'QB':
                    pr = QB_MIX * pr + (1 - QB_MIX) * fl[:, None]
                for i, (_, x) in enumerate(tp.iterrows()):
                    rows.append(dict(**{c: x[c] for c in now_cols}, t=t, naive3=3 * fl[i],
                                     **{f'p{h}': pr[i, h - 1] for h in range(1, H + 1)},
                                     **{f'y{h}': x[f'y{h}'] for h in range(1, H + 1)}))
        print(f'  held out base season {t}', flush=True)
    return pd.DataFrame(rows)


if __name__ == '__main__':
    import json
    import os
    import recal
    from scipy.stats import spearmanr
    print('typical levels the small samples are pulled toward:', {p: round(v, 2) for p, v in TYPICAL.items()})
    print(f'projection: {"comparables" if COMPS else "Marcel-style"} for {MARCEL_POS or "no one"}, comparables for the rest; '
          f'boosted share {BOOST:g}')
    F = boosted.add_features(B[((B.t >= 2013) & (B.t <= 2024)) | (B.t == 2026)], d, LV, TE_BONUS, WEEK_NOW)
    P = F[F.t <= 2024].copy()
    P['fold'] = P.player_id.map(boosted.folds(P.player_id))
    P['test'] = P.t.between(2014, 2020) & (P.level_sel > P.pos.map(LV) - 4) & (P.g + P.g_prev >= 4)
    keep = ['player_id', 'name', 'pos', 'age', 'n', 'pick', 'exp', 'level_raw']
    C = heldout(P, keep).rename(columns={'level_raw': 'level'})
    m = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), f'replay_title_odds_{LG}.csv')).set_index(['pid', 'season']).d_title * 100
    for h in range(1, H + 1):
        C[f'a{h}'] = [m.get((pid, t + h), 0.0) for pid, t in zip(C.player_id, C.t)]      # the replays' measured title odds
    START_FAC = None
    if STARTERS:                 # QBs who weren't next season's week-1 passer: each season ahead's factor, from the check
        J = boosted.qbjob_cols(B[(B.t >= 2014) & (B.t <= 2020)].copy(), d, WEEK_NOW).set_index(['player_id', 't']).qs_start
        st = np.array([J.get(k, np.nan) for k in zip(C.player_id, C.t)])
        qb_ = (C.pos == 'QB').values; fl_ = qb_ & (st == 0)
        START_FAC = {}
        for h in range(1, H + 1):
            rf = C[f'a{h}'].values[fl_].sum() / max(C[f'p{h}'].values[fl_].sum(), 1e-9)
            rr = C[f'a{h}'].values[qb_ & ~fl_].sum() / max(C[f'p{h}'].values[qb_ & ~fl_].sum(), 1e-9)
            START_FAC[h] = float(1 + (rf / rr - 1) * fl_.sum() / (fl_.sum() + START_K))
            C.loc[fl_, f'p{h}'] = C.loc[fl_, f'p{h}'] * START_FAC[h]
        print(f'QBs not starting next season ({fl_.sum()} of {qb_.sum()} in the check): seasons 1-5 x',
              [round(START_FAC[h], 2) for h in range(1, H + 1)])
    C['pred3'] = C.p1 + C.p2 + C.p3
    C['act3'] = C.y1 + C.y2 + C.y3          # the line; recal.measured swaps in the replays' a1-a3
    print('held out, base seasons 2014-2020: rank correlation with the replays\' measured title odds over five seasons')
    C['pred5'], C['act5'] = C[[f'p{h}' for h in range(1, 6)]].sum(axis=1), C[[f'a{h}' for h in range(1, 6)]].sum(axis=1)
    for p in list(LV) + ['all']:
        cc = C if p == 'all' else C[C.pos == p]
        r1 = np.mean([spearmanr(g.pred5, g.act5)[0] for _, g in cc.groupby('t')])
        top = cc.groupby('t', group_keys=False).apply(lambda g: g.nlargest(12, 'pred5'))
        print(f'   {p:4s} n {len(cc):5d}  rank {r1:.3f} | top 12 a season: projected {top.pred5.mean():.1f}, measured {top.act5.mean():.1f}')
    C.to_csv(f'/tmp/nfl/ktc/dynasty_title_check{SUF}{TAG}.csv', index=False)
    sa = recal.fit_chain(C)
    for a_ in sa['factors']:
        print(f'  season x age {a_}: seasons 1-5 x {sa["factors"][a_]}')
    print(f'  backs, times: {sa["rb"]["mult"]} ({recal.RB_POOLED} as all backs past 28)')
    print(f'  top pulled in above {sa["top"]["knee"]}: x {sa["top"]["below"]} below, x {sa["top"]["above"]} above')
    sa = {'about': 'dynasty_title.py: after recal, each season (1 = 2027) times this, by age band at the base season (September '
                   '2026), backs times their own multiplier by their own age bands (rb); fitted on its held-out rows (base seasons 2014-2020, players in ten '
                   'groups) against the replays\' measured title odds', **sa}
    sa['top'] = {'about': 'then each player\'s five-season total r (undiscounted) becomes below x min(r, knee) + above x '
                          'max(0, r - knee), every season scaled alike: the top ran high held out', **sa['top']}
    sa_path = (os.path.join(os.path.dirname(os.path.abspath(__file__)), f'season_age_{LG}.json') if PAGE
               else f'/tmp/nfl/ktc/season_age_{LG}{TAG}.json')
    json.dump(sa, open(sa_path, 'w'), indent=1)
    # everyone now: 2027-2031
    comps_all = {p: B[(B.pos == p) & (B.t <= 2024) & (B.t >= 2013)] for p in LV}
    now = F[F.t == 2026].copy()
    fits = {p: [marcel_fit(comps_all[p], h, LV[p]) for h in range(1, H + 1)] for p in LV}
    G = boosted.fit_predict(P, now, SEEDS) if BOOST > 0 else np.zeros((len(now), H))
    out = []
    for i, (_, x) in enumerate(now.iterrows()):
        mp = np.array([predict(comps_all[x.pos], h, x) for h in range(1, H + 1)] if x.pos not in MARCEL_POS
                      else marcel(fits[x.pos], now.loc[[x.name]], LV[x.pos])[0])
        w = BOOST if x.g > 0 else 0.0           # hurt all of 2026 so far: the boosted model never saw such a season
        pr = (1 - w) * mp + w * G[i]
        if x.pos == 'QB':
            pr = QB_MIX * pr + (1 - QB_MIX) * flat(x)
        out.append(dict(player_id=x.player_id, name=x['name'], pos=x.pos, g=int(x.g), g_prev=int(x.g_prev), n=int(x.n), age=round(x.age + 0.25, 1),
                        level=round(x.level_raw, 2), level_used=round(x.level, 2), avail=round(x.avail, 2), pick=int(x.pick),
                        exp=int(x.exp) if pd.notna(x.exp) else None, marcel5=round(float(mp.sum()), 2), boosted5=round(float(G[i].sum()), 2),
                        boost=w, **{f'v{2026 + h}': round(v, 3) for h, v in zip(range(1, H + 1), pr)}))
    O = pd.DataFrame(out)
    if START_FAC:
        L_ = pd.read_csv(STARTERS)
        norm_ = lambda x: re.sub(r'[^a-z]', '', str(x).lower())
        ids_ = set(L_.player_id.astype(str)) if 'player_id' in L_ else set()
        nms_ = set(L_.name.map(norm_)) if 'name' in L_ else set()
        on_ = O.player_id.astype(str).isin(ids_) | O.name.map(norm_).isin(nms_)
        off_ = (O.pos == 'QB') & ~on_
        for h in range(1, H + 1):
            O.loc[off_, f'v{2026 + h}'] = O.loc[off_, f'v{2026 + h}'] * START_FAC[h]
        O['starter'] = np.where(O.pos == 'QB', on_, np.nan)
        print(f'starters list: {on_[O.pos == "QB"].sum()} QBs on it, {off_.sum()} scaled down')
    for h in range(1, H + 1):
        O[f't{2026 + h}'] = O[f'v{2026 + h}'].round(2)          # percentage points of title odds
    O['title3'] = O[['t2027', 't2028', 't2029']].sum(axis=1).round(1)
    O['title5'] = O[[f't{y}' for y in range(2027, 2032)]].sum(axis=1).round(1)
    O.sort_values('title5', ascending=False).to_csv(f'/tmp/nfl/ktc/dynasty_title{SUF}{TAG}.csv', index=False)
    print(O.sort_values('title5', ascending=False).head(25)[['name', 'pos', 'age', 'level', 'level_used', 'avail', 'marcel5', 'boosted5', 't2027', 't2028', 't2029', 'title3', 'title5']].to_string(index=False))
