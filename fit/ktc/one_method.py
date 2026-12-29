"""One aging method for every position: the trade check's veteran projections (since Dec 17, 2026; Colin: every position
should age differently, with one consistent method of forecasting it).

For QB, RB, WR and TE alike, fitted separately on each position's own players, four logistic fits for a season h years
out. Estimate participation, remaining game share if active, the game-weighted chance that season PPG beats the bar, and the
mean positive season margin per game. Training PAR = max(0, season points - games * bar). A bad week cancels
part of a good week. The weekly input has a zero fantasy-point floor before aggregation. See ../par_floor/RESULTS.md.
Inputs include recent points a game (three seasons, the
decay weights MaxPF uses, pulled toward typical by four games), this season against last, games, NFL experience, draft
pick, catches, and September 1 age. Age can only lower a fit, with the decline free to steepen at 24, 27, 30, 33 and 36,
the same ages for everyone; how much is each position's own. Production above a star level (skill 2.0) adds nothing
further, as almost nobody in the history is past it. Each player-season outcome counts once however many earlier
seasons it was forecast from.

Every past season is cut at the week the current one is at. Training: base seasons 2010 on, outcomes through last season.
Games past that week (a Thursday night's) are left out.

For the NFL projection each league fits a slope through zero of a player-season's expected payout in $37 units
on its PAR (replay_payout_<league>.csv). The draft contribution uses the same replacement levels and its own
forecast conversion. See ../conversion/RESULTS.md. Both use the low-season correction learned from past
misses (discounts). Scale the five prices once by the relative career factor at next September age.
Use the transition season's fixed NFL conversion multipliers before the RB and draft terms.
For drafted players with a prior, blend each remaining career-adjusted draft contribution with its corresponding
NFL forecast. Young TE weights also use offensive snaps (te_evidence.py). Training still uses
the historical four-game panel, including for the new forecasts made below four games.
From Week 14, a provisional starter forecast with retention credit sets expected future games for QBs currently in NFL years 1-3.
Reserve or last-game Out status keeps the original forecast. See ../young_qb/PROVISIONAL.md.
Players below four statistical games with no draft prior have no price. Keep their metadata for the Desk.

Scoring: TE catches 1.00 in Super Dynasty in every season, half PPR otherwise. The
forecasts locked on Dec 17 (week 14) predate the low-value discount. Research: five-season walk-forward tests 2016-24.

usage: python3 one_method.py <sf|1qb> <output.csv> [week] --metadata player_metadata.csv
       Without --metadata, read just the input columns of an existing output and rebuild it in place.
"""
import argparse
import json
import os
import sys

for _k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_k, '1')
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

if __package__:
    from .price_rows import MIN_GAMES
else:
    # Also used by the isolated weekly CLI.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from price_rows import MIN_GAMES

K = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get('RAW', '/tmp/nfl/raw')
NOW = 2026                                   # the season under way
POS = ['QB', 'RB', 'WR', 'TE']
KNOTS = (24, 27, 30, 33, 36)
TYPICAL = dict(QB=12., RB=6., WR=6., TE=5.)
# The 125 column remains available for reproducing old studies only.
# replacement points a game by scoring rule (TE points a catch x 100), from the league replays
LV = {'125': dict(QB=13.43019132, RB=7.92814717, WR=8.35968605, TE=8.00361247),
      '100': dict(QB=15.305364452296844, RB=8.437903582395217, WR=9.081342897893387, TE=8.222303430822937),
      '50': dict(QB=17.644286157491166, RB=9.113088536103884, WR=9.869898789367449, TE=7.540608012277609)}
RULE = {'sf': ['100'] * 5, '1qb': ['50'] * 5}
YEARS = [f't{y}' for y in range(NOW + 1, NOW + 6)]


# Hold the observed low-season adjustments fixed through 2026. A simultaneous
# refit would mix the effect of game exposure with a second pricing change.
# These are the existing Week 15 calibration coefficients from discounts().
SMALL = {
    'sf': dict(QB=0., RB=0., WR=-.465448108572999, TE=0.),
    '1qb': dict(QB=.5633178276076585, RB=0., WR=-.5579098991434196, TE=0.),
}
# A longer scoring window raises the sum of the forecasts but adds no prize
# money, and the cuts in team_signs.py take some out. Calibrated once to preserve
# each Week 15 annual pool after blending and those cuts, before any QB list.
# Fixed by horizon, so a new roster cannot reprice a peer.
NFL_SCALE = {
    'sf': (1.0041, 1.0507, 1.0394, 1.0262, 1.0159),
    '1qb': (1.0087, 1.0556, 1.0432, 1.0279, 1.0168),
}


def opportunities(season):
    """Scoring games per team through the fantasy final, allowing for one bye."""
    return np.where(np.asarray(season) <= 2020, 15., 16.)


def participation_target(games, seasons):
    """Fraction of remaining games played after the first appearance.

    Nonparticipants have zero fit weight. A change of teams can skip a bye.
    """
    return np.clip((games - 1) / (opportunities(seasons) - 1), 0, 1)


def nfl_price(league, annual, career):
    """Convert corrected annual NFL prices once, before RB and draft terms."""
    return annual * np.asarray(career)[:, None] * NFL_SCALE[league]


def weekly(*, final=False):
    out = []
    for y in range(2008, NOW + 1):
        d = pd.read_parquet(f'{RAW}/stats_player_week_{y}.parquet', columns=['player_id', 'season', 'week', 'season_type',
                            'position', 'fantasy_points_ppr', 'receptions', 'rushing_yards'])
        out.append(d[(d.season_type == 'REG') & d.position.isin(POS) & d.week.between(1, 16 if y <= 2020 else 18 if final and y == NOW else 17)])
    d = pd.concat(out, ignore_index=True)
    assert not d.duplicated(['player_id', 'season', 'week']).any()
    d['rec'] = d.receptions.fillna(0)
    for r in LV:
        d[r] = (d.fantasy_points_ppr.fillna(0) - .5 * d.rec + (float(r) / 100 - .5) * d.rec * (d.position == 'TE')).clip(lower=0)
    return d


def seasons(d):
    return d.groupby(['player_id', 'season']).agg(g=('week', 'size'), pos=('position', 'last'), rec=('rec', 'sum'),
                                                  **{r: (r, 'sum') for r in LV})


def panel(week, cur, *, expanded=False, prospects=None, clock=None):
    """One row per player and base season after `week`. cur supplies current positions, NFL experience and picks."""
    d = weekly(final=True) if week == 18 else weekly()
    assert d[d.season == NOW].week.max() >= week, ('raw data only reaches week', d[d.season == NOW].week.max(), 'not', week)
    whole, cut = seasons(d), seasons(d[d.week <= week])
    look = lambda S, pid, yr: S.reindex(pd.MultiIndex.from_arrays([pid, yr])).reset_index(drop=True)
    prev = whole.reset_index()[['player_id', 'season', 'pos']]
    prev = prev.assign(season=prev.season + 1)
    b = pd.concat([cut.reset_index()[['player_id', 'season', 'pos']], prev]).drop_duplicates(['player_id', 'season']).rename(columns={'season': 't'})
    b = b[b.t.between(2010, NOW)].reset_index(drop=True)
    info = pd.read_parquet(f'{RAW}/players.parquet').dropna(subset=['gsis_id']).drop_duplicates('gsis_id').set_index('gsis_id')
    if expanded:
        # Include missing observations explicitly. A drafted player need never have
        # appeared on a stat sheet. Use the same data at both sides of game four.
        entry = info[info.position.isin(POS) & info.draft_year.notna()][['position', 'draft_year']].reset_index()
        entry = entry.rename(columns={'gsis_id':'player_id', 'position':'pos', 'draft_year':'draft_class'})
        if prospects is not None:
            entry = pd.concat([prospects[entry.columns], entry]).drop_duplicates('player_id')
        starts = pd.concat([entry.assign(t=entry.draft_class + j) for j in range(4)])
        starts = starts[starts.t.between(b.t.min(), NOW)]
        b = pd.concat([b, starts[b.columns]]).drop_duplicates(['player_id', 't']).reset_index(drop=True)
        b['t'] = b.t.astype(int)
    first = whole.reset_index().groupby('player_id').season.min()
    b['exp'] = b.t - b.player_id.map(info.draft_year).fillna(b.player_id.map(first))
    b['pick'] = b.player_id.map(info.draft_pick).fillna(300)
    born = pd.to_datetime(b.player_id.map(info.birth_date))
    b['age'] = ((pd.to_datetime(b.t.astype(str) + '-09-01') - born).dt.days / 365.25).fillna(22.98 + b.exp)
    m, c = b.t == NOW, cur.drop_duplicates('player_id').set_index('player_id')
    for k in ('pos', 'exp', 'pick'):
        b.loc[m, k] = b.player_id.map(c[k])[m].fillna(b.loc[m, k])
    P = json.load(open(os.path.join(K, '../../maxpf/next_params.json')))
    cuts = sorted(P['cuts'].items(), key=lambda kv: kv[1])          # as dynasty_title.maxpf_decay: week 17 is the whole season
    # A diagnostic can hold the observations fixed while changing only calendar inputs.
    clock = week if clock is None else clock
    w = b.pos.map({p: float(np.interp(18 if clock >= 17 else clock, [v for _, v in cuts], [P['by_cut'][k]['level'][p]['plain']['d'] for k, _ in cuts])) for p in POS})
    a0, a1, a2 = [look(S, b.player_id, b.t - j).drop(columns='pos').fillna(0) for S, j in ((cut, 0), (whole, 1), (whole, 2))]
    b['g'], b['prev'] = a0.g, a1.g
    b['avail'] = (a0.g + a1.g) / (min(clock, 16) + np.where((b.exp > 0) | (a1.g > 0), 16, 0))
    b['n'] = a0.g + w * a1.g + w * w * a2.g
    for k in ['rec', *LV]:
        b[k] = (a0[k] + a1[k] * w + a2[k] * w * w) / b.n.clip(lower=.01)
        if k != 'rec':
            b['now' + k], b['last' + k] = a0[k] / a0.g.clip(lower=1), a1[k] / a1.g.clip(lower=1)
    if expanded:
        # Career evidence never forgets games from an older season. Do not count
        # later weeks of the present base in a past Week 14 forecast.
        ix = pd.MultiIndex.from_arrays([b.player_id, b.t])
        tab = whole.g.unstack(fill_value=0).cumsum(axis=1).shift(axis=1, fill_value=0)
        b['career'] = b.g + tab.stack().reindex(ix).fillna(0).values
        keep = (b.g + b.prev >= MIN_GAMES) | (b.exp.between(0, 3) & b.pick.lt(300))
    else:
        keep = b.g + b.prev >= MIN_GAMES
    b = b[keep & (b.exp >= 0)].reset_index(drop=True)
    out = []
    for h in range(1, 6):
        z = b.assign(h=h)
        y = look(whole, z.player_id, z.t + h).fillna({'g': 0, **{r: 0 for r in LV}})
        z['games'] = y.g.values
        for r in LV:
            z['total' + r] = y[r].values
        z.loc[z.t + h >= NOW, ['games'] + ['total' + r for r in LV]] = np.nan          # not finished: never trained on
        out.append(z[(z.t + h < NOW) | (z.t == NOW)])
    return pd.concat(out, ignore_index=True), whole


def design(d, r, pos):
    level = (d[r] * d.n + 4 * TYPICAL[pos]) / (d.n + 4)
    scale = 6. if pos == 'QB' else 5.
    skill = ((level - TYPICAL[pos]) / scale).clip(-2.5, 2.)
    recent = ((d['now' + r] - d['last' + r]) / scale).clip(-2, 2) * (d.g.clip(0, 8) / 8) * (d.prev.clip(0, 8) / 8)
    h = (d.h - 1) / 4
    cap, youth = np.log(301 / d.pick.clip(1, 300)) / 4, np.exp(-d.exp / 2)
    avail, absent = d.avail.clip(0, 1), (1 - d.g).clip(0, 1)
    catches = d.rec
    if 'expanded_fit' in d:  # optional research alternative only, see fit/blend
        # Avoid a separate indicator step for the first observation.
        absent = np.exp(-d.g / 2)
        catches = d.rec * d.n / (d.n + 2)
    X = np.column_stack([np.ones(len(d)), skill, skill.clip(lower=0), (skill - 1).clip(lower=0), recent, avail, absent,
                         d.g / 14, d.prev / 16, np.log1p(d.n) / 3, cap, cap * youth, youth, (catches / 4).clip(0, 2), h, h * skill,
                         h * avail, h * absent, h * cap, h * youth] + [(d.age + d.h - k).clip(lower=0) / 4 for k in KNOTS])
    assert np.isfinite(X).all()
    return X.astype(float)


def fit(X, y, w, ridge):
    k = w > 0
    X, y, w = X[k], y[k], w[k]
    reg = np.full(X.shape[1], float(ridge)); reg[0] = 1e-6
    f = minimize(lambda b: (w @ (np.logaddexp(0, X @ b) - y * (X @ b)) + .5 * reg @ (b * b), (expit(X @ b) - y) * w @ X + reg * b),
                 np.zeros(len(reg)), jac=True, method='L-BFGS-B', bounds=[(None, None)] * (len(reg) - len(KNOTS)) + [(None, 0)] * len(KNOTS),
                 options=dict(maxiter=1000, ftol=1e-10, maxcor=20))
    if not f.success:
        raise RuntimeError(f.message)
    return f.x


def project(B, league, base=NOW, with_fifth=False, *, jobs=None, diagnostics=None):
    """PAR for the five seasons after `base`, from outcomes before it: a frame by player_id, one column a season."""
    train = B[(B.t < base) & (B.t + B.h < base)].copy()
    train['w'] = 1 / train.groupby(['player_id', train.t + train.h, 'pos']).h.transform('size')
    now, out, fifth = B[B.t == base], [], []
    for pos in POS:
        for r in sorted(set(RULE[league])):
            tr = train[train.pos == pos]
            te = now[(now.pos == pos) & now.h.map(lambda h: RULE[league][h - 1] == r)]
            if te.empty:                           # a past base's seasons still to come
                continue
            lv, g, u = LV[r][pos], tr.games.values, tr.w.values
            s = tr['total' + r].values / np.maximum(1, g)
            above, cap, gw = (s > lv) * 1., max(24., float((s - lv).max()) + 1), g / 12
            X, T = design(tr, r, pos), design(te, r, pos)
            fraction = participation_target(g, tr.t + tr.h)
            c = [fit(X, y, w * u, q) for y, w, q in (((g > 0) * 1., np.ones(len(g)), 4), (fraction, (g > 0) * 1., 3),
                                                    (above, gw, 3), (np.maximum(0, s - lv) / cap, gw * above, 1.))]
            play, share, hit, margin = [expit(T @ b) for b in c]
            games = 1 + (opportunities(te.t + te.h) - 1) * share
            if pos == "QB" and jobs is not None:
                from fit.young_qb.starter import apply
                # The separate job model supplies absolute expected games and
                # parametrizes its conditional count on the NFL's 1–17 scale.
                play, normalized = apply(te, play, (games - 1) / 16, jobs, diagnostics)
                games = 1 + 16 * normalized
            if with_fifth:
                state = te[['player_id', 'h']].assign(
                    survival=play, games_if_active=games, hit=hit, margin=margin * cap)
                fifth.append(state[state.h == 5])
            out.append(te[['player_id', 'h']].assign(par=play * games * hit * margin * cap))
    o = pd.concat(out).pivot(index='player_id', columns='h', values='par')
    assert (o.notna().all().all() or base < NOW) and not (o.values < 0).any()
    result = o.set_axis(YEARS[:o.shape[1]], axis=1)
    if with_fifth:
        return result, pd.concat(fifth).set_index('player_id').loc[result.index]
    return result


def replay_points(league):
    """Incremental playoff prizes plus regular-season high scores. One point is $37."""
    d = pd.read_csv(f'{K}/replay_payout_{league}.csv')
    value = d.set_index(['pid', 'season']).cash / 37
    assert value.index.is_unique and np.isfinite(value).all()
    return value


def rate(whole, league):
    """Value points (expected dollars / 37) per point of PAR, from the replays of 2015 on, in the replays' own scoring."""
    r = RULE[league][0]
    R = replay_points(league)
    a = whole.reset_index(); a = a[(a.season < NOW) & a.season.isin(R.index.get_level_values('season'))]
    par = np.maximum(0, a[r] - a.g * a.pos.map(LV[r])).values
    y = R.reindex(pd.MultiIndex.from_arrays([a.player_id, a.season])).fillna(0).values
    return float(par @ y / (par @ par))


def discounts(B, league, k):
    """How much a low-value season is marked down (or up), by position: {pos: b}; a season worth f < 2 value points counts
    f x (1 + b x (1 - f / 2)), 2 or more as it is (Dec 17, 2026).

    Small projected seasons ran high at receiver: the PAR came in under its projection, and the replays pay less for a
    point of PAR in a small season than in a big one. b is learned from the forecasts this method would have made after
    each season since 2014 against the replays' payout points, each player-season counted once, and pulled to zero: nothing
    unless the miss is two standard errors (clustered by player) from zero."""
    R = replay_points(league)
    H = []
    for t in range(2014, NOW - 1):
        o = project(B, league, t)
        z = B[(B.t == t) & (B.t + B.h).isin(R.index.get_level_values('season')) & (B.t + B.h < NOW)][['player_id', 'pos', 't', 'h']]
        z = z.assign(f=o.values[o.index.get_indexer(z.player_id), z.h.values - 1] * k)
        H.append(z.assign(v=R.reindex(pd.MultiIndex.from_arrays([z.player_id, z.t + z.h])).fillna(0).values))
    H = pd.concat(H)
    assert np.isfinite(H[['f', 'v']].values).all() and not H.duplicated(['player_id', 't', 'h']).any()
    w = 1 / H.groupby(['player_id', H.t + H.h]).h.transform('size')
    fade = (1 - H.f / 2).clip(lower=0)
    H['miss'], H['mass'] = w * fade * (H.v - H.f), w * fade ** 2 * H.f
    out = {}
    for pos, g in H.groupby('pos'):
        g = g.groupby('player_id')[['miss', 'mass']].sum()
        D = g.mass.sum()
        raw = g.miss.sum() / D
        var = ((g.miss - raw * g.mass) ** 2).sum() / D ** 2
        out[pos] = float(np.clip(raw * (1 - 4 * var / raw ** 2) * D / (D + 10), -1, 1)) if raw ** 2 > 4 * var else 0.0
    return out


def career_scale(league, positions, ages, ids):
    """Earlier ratio-only proposal retained for the age audit."""
    with open(os.path.join(K, 'career.json')) as fp:
        table = json.load(fp)[league]
    return np.array([
        table['excluded'].get(pid, table['live'][pos])[str(int(age))]
        for pos, age, pid in zip(positions, ages, ids, strict=True)
    ])


def extend_prices(league, frame):
    """The relative career price uses the year-five distribution only once."""
    from career_model import extend
    with open(os.path.join(K, 'adjacent.json')) as fp:
        config = json.load(fp)[league]
    excess = frame.player_id.map(config['excluded']).fillna(config['excess'])
    return extend(frame.assign(excess=excess), config)


def starters(week):
    """The provisional starter forecast for young quarterbacks. Needs the repository root on sys.path."""
    if week == 18:
        from reprice import jobs_at, roles
        return jobs_at(NOW, 18, 17, roles.features(NOW, 18, RAW, live=True)[0],
                       roles.features(NOW-1, 17, RAW, live=False))
    from fit.young_qb.starter import forecast
    return forecast(RAW, NOW, week)


def read_metadata(path):
    """Read only player inputs, including when the source is an older price file."""
    if __package__:
        from .player_metadata import COLUMNS
    else:
        from player_metadata import COLUMNS
    players = pd.read_csv(path, usecols=COLUMNS)[COLUMNS]
    if players.player_id.isna().any() or not players.player_id.is_unique:
        raise ValueError("Missing or repeated NFL identity")
    return players


def pricing_panel(rows, board):
    """Fit on established players. Add current prospects even before their first game."""
    recent = rows.g + rows.prev >= MIN_GAMES
    return rows[recent | ((rows.t == NOW) & rows.player_id.isin(board.player_id))]


def label_prices(players, values, board):
    """Only publish complete forecasts. The old tag keeps archived eligibility checks compatible."""
    priced = players.g + players.g_prev >= MIN_GAMES
    expected = (priced | players.player_id.isin(board.player_id)).to_numpy()
    if not np.isfinite(values[expected]).all() or (values[expected] < 0).any():
        raise ValueError("Missing or invalid eligible NFL projection")
    if not np.isnan(values[~expected]).all():
        raise ValueError("Unexpected forecast below the evidence threshold")
    players[YEARS] = values
    players['method'] = np.where(expected, 'one', 'old')


def main():
    parser = argparse.ArgumentParser(description="Price NFL players from the shared metadata file.")
    parser.add_argument("league", choices=RULE)
    parser.add_argument("path")
    parser.add_argument("week", nargs="?", type=int)
    parser.add_argument("--metadata", help="Player input CSV, defaults to the existing price file")
    args = parser.parse_args()
    league, path = args.league, args.path
    sys.path.insert(0, K)
    import nflweek
    week = args.week if args.week is not None else nflweek.evidence_week(RAW, NOW)
    O = read_metadata(args.metadata or path)
    # Keep training and the small-season calibration fixed. Add prediction
    # rows for every prospect, including those with no statistical games.
    from credibility import update
    board = pd.read_csv(os.environ.get('PROSPECTS_FILE') or os.path.join(K, 'current/prospect_recent.csv'))
    B, whole = panel(week, O, expanded=True, prospects=board)
    B = pricing_panel(B, board)
    now = B[(B.t == NOW) & (B.h == 1)].set_index('player_id')
    add = now[~now.index.isin(O.player_id)].reset_index()
    if len(add):
        add = add[['player_id', 'pos', 'age', 'pick', 'exp', 'g', 'prev']].rename(columns={'prev':'g_prev'})
        add['name'] = add.player_id.map(board.set_index('player_id').player)
        add['age'] = (add.age + .25).round(1)
        O = pd.concat([O, add], ignore_index=True)
    O['career_games'] = O.player_id.map(now.career)

    # Provisional after the post-hoc B review. Never use today's jobs for the historical fits.
    sys.path.insert(0, os.path.abspath(os.path.join(K, "../..")))
    jobs = starters(week)
    diagnostics = []
    P, fifth = project(B, league, with_fifth=True, jobs=jobs, diagnostics=diagnostics)
    if diagnostics:
        pd.concat(diagnostics).assign(season=NOW,week=week).to_csv(
            os.path.join(os.path.dirname(path), "qb_jobs.csv"), index=False)
    k = rate(whole, league)
    V = P.reindex(O.player_id).values * k
    b = SMALL[league]
    V = V * (1 + O.pos.map(b).values[:, None] * np.clip(1 - V / 2, 0, None))
    # Fit rates and discounts on unscaled seasons. Apply only after all annual fits.
    age = now.age + 1
    has = np.isfinite(V).all(axis=1)
    ids = O.player_id[has]
    assert ids.map(age).notna().all()
    rows = fifth.loc[ids].reset_index().assign(
        age=ids.map(age).values, pos=O.pos[has].values, par=P.loc[ids].iloc[:, -1].values,
        k=k, beta=O.pos[has].map(b).values, live=V[has] @ (1.08 ** -np.arange(5)))
    scale, tail = extend_prices(league, rows)
    O['career_factor'] = 1.
    O['tail_points'] = 0.
    O.loc[has, 'career_factor'] = scale
    O.loc[has, 'tail_points'] = tail
    V = nfl_price(league, V, O.career_factor)
    assert set(P.index) <= set(O.player_id), ('projected but not in the file', sorted(set(P.index) - set(O.player_id)))
    label_prices(O, V, board)
    # Retain the pre-adjustment quotes for the young RB audit. Both use the
    # same NFL forecast, and the adjustment precedes the draft blend.
    from fit.ev.runtime import adjustments, apply
    previous = O.copy()
    update(previous, board, YEARS, league, NOW, week, raw=RAW)
    apply(O, YEARS, league, k, O.career_factor, adjustments(RAW, NOW, week))
    update(O, board, YEARS, league, NOW, week, raw=RAW)
    # A player his own team has moved on from, after the blend because the test marked down the whole price (team_signs.py).
    import team_signs
    signs = team_signs.read(RAW, O.player_id, O.pos, NOW, week)
    keep = team_signs.keep(signs, league)
    for frame in (previous, O):
        frame[YEARS] = frame[YEARS].to_numpy() * keep
    O = O.join(signs[['first_team', 'team', 'moved', 'rival', 'extended']].reset_index(drop=True)).assign(keep_next=keep[:, 0], keep_later=keep[:, 1])
    changed = has & (previous[YEARS] != O[YEARS]).any(axis=1)
    assert O.pos[changed].eq("RB").all()
    shadow = previous[changed].set_index("player_id")[YEARS]
    with open(os.path.join(os.path.dirname(path), f"shadow-{league}.json"), "w") as fp:
        json.dump({pid: dict(zip([str(NOW+j) for j in range(1,6)], row))
                   for pid, row in zip(shadow.index, shadow.to_numpy().tolist())}, fp, allow_nan=False)
    for h in (3, 5):
        O[f'title{h}'] = O[YEARS[:h]].sum(axis=1, min_count=h).round(1)
    O = O.sort_values(['title5', 'player_id'], ascending=[False, True])
    O.to_csv(path, index=False)
    tr = B[B.t < NOW]
    print(f'one_method {league}: week {week}, {has.sum()} players, {len(board)} updated draft forecasts; {k:.5f} value points a point of PAR; low-value seasons x (1 + b(1 - f/2)), b ' +
          ', '.join(f'{p} {v:+.3f}' for p, v in b.items()) + f'; trained on {len(tr)} rows, '
          f'{len(tr.assign(s=tr.t + tr.h).drop_duplicates(["player_id", "s"]))} player-seasons, outcomes {int((tr.t + tr.h).min())}-{int((tr.t + tr.h).max())}')


if __name__ == '__main__':
    main()
