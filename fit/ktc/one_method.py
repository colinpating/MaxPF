"""One aging method for every position: the trade check's veteran projections (since Dec 17, 2026; Colin: every position
should age differently, with one consistent method of forecasting it).

For QB, RB, WR and TE alike, fitted separately on each position's own players, four logistic fits for a season h years
out: does he play at all; how many games; the share of those games in a season above replacement; and by how much when
above. Their product is the season's points above replacement (PAR). Inputs: recent points a game (three seasons, the
decay weights MaxPF uses, pulled toward typical by four games), this season against last, games, NFL experience, draft
pick, catches, and September 1 age. Age can only lower a fit, with the decline free to steepen at 24, 27, 30, 33 and 36,
the same ages for everyone; how much is each position's own. Production above a star level (skill 2.0) adds nothing
further, as almost nobody in the history is past it. Each player-season outcome counts once however many earlier
seasons it was forecast from.

Each base season uses the current week, capped at the fantasy finale for its era.
Training uses bases from 2010 and labels through the latest completed regular season.
Games past that week (a Thursday night's) are left out.

PAR becomes the page's value points by one rate a league, from the replays (replay_title_odds_<league>.csv): the slope
through zero of a player-season's measured title odds on its PAR. Low-value seasons then take a discount learned from past
misses (discounts). recal.apply leaves these rows alone: its age factors and top pull-in were fitted to the old projections.

Scoring: TE catches 1.25 in Super Dynasty in 2027 and 1.00 from 2028, half PPR otherwise. The
forecasts locked on Dec 17 (week 14) predate the low-value discount. Research: five-season walk-forward tests 2016-24.

usage: python3 one_method.py <sf|1qb> <dynasty_title*.csv> [week]   rewrites the next five tYYYY columns in place
       (the old projections are kept in old_tYYYY)
"""
import json
import os
import sys

for _k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_k, '1')
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

K = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get('RAW', '/tmp/nfl/raw')
if __package__:
    from . import nflweek
else:
    import nflweek

POS = ['QB', 'RB', 'WR', 'TE']
KNOTS = (24, 27, 30, 33, 36)
TYPICAL = dict(QB=12., RB=6., WR=6., TE=5.)
# replacement points a game by scoring rule (TE points a catch x 100), from the league replays
LV = {'125': dict(QB=13.43019132, RB=7.92814717, WR=8.35968605, TE=8.00361247),
      '100': dict(QB=13.43071621, RB=7.84349131, WR=8.28816864, TE=7.73679126),
      '50': dict(QB=17.71895119, RB=8.53862916, WR=9.05269957, TE=7.47759043)}
RULE = {'sf': ['125', '100', '100', '100', '100'], '1qb': ['50'] * 5}


def scoring(league, base):
    # Super Dynasty's 2027 premium is a calendar rule. From 2028 it is 1.00.
    # Earlier study windows replay the December 2026 scoring rules.
    if league == 'sf' and base >= 2027:
        return ['100'] * 5
    return RULE[league]


def weekly(base=None):
    base = base or nflweek.current(RAW).season
    out = []
    for y in range(2008, base + 1):
        d = pd.read_parquet(f'{RAW}/stats_player_week_{y}.parquet', columns=['player_id', 'season', 'week', 'season_type',
                            'position', 'fantasy_points_ppr', 'receptions', 'rushing_yards'])
        out.append(d[(d.season_type == 'REG') & d.position.isin(POS) & d.week.between(1, nflweek.counted_week(y))])
    d = pd.concat(out, ignore_index=True)
    assert not d.duplicated(['player_id', 'season', 'week']).any()
    d['rec'] = d.receptions.fillna(0)
    for r in LV:
        d[r] = (d.fantasy_points_ppr.fillna(0) - .5 * d.rec + (float(r) / 100 - .5) * d.rec * (d.position == 'TE')).clip(lower=0)
    return d


def seasons(d):
    return d.groupby(['player_id', 'season']).agg(g=('week', 'size'), pos=('position', 'last'), rec=('rec', 'sum'),
                                                  **{r: (r, 'sum') for r in LV})


def panel(week, cur, *, base=None, complete=False, eligible_week=None):
    """One row per player and base season, as he stood after `week`; cur: this season's dynasty_title.csv (pos, exp, pick)."""
    base = base or nflweek.current(RAW).season
    if complete and week != nflweek.counted_week(base):
        raise ValueError('Completed training requires the final counted week')
    through = base if complete else base - 1
    d = weekly(base)
    assert d[d.season == base].week.max() >= week, ('raw data only reaches week', d[d.season == base].week.max(), 'not', week)
    whole, cut = seasons(d), seasons(d[d.week <= week])
    look = lambda S, pid, yr: S.reindex(pd.MultiIndex.from_arrays([pid, yr])).reset_index(drop=True)
    # Historical comparisons can hold the cohort and positions fixed at a prior cut.
    eligibility = cut if eligible_week is None else seasons(d[d.week <= eligible_week])
    prev = whole.reset_index()[['player_id', 'season', 'pos']]
    prev = prev.assign(season=prev.season + 1)
    b = pd.concat([eligibility.reset_index()[['player_id', 'season', 'pos']], prev]).drop_duplicates(['player_id', 'season']).rename(columns={'season': 't'})
    b = b[b.t.between(2010, base)].reset_index(drop=True)
    info = pd.read_parquet(f'{RAW}/players.parquet').dropna(subset=['gsis_id']).drop_duplicates('gsis_id').set_index('gsis_id')
    first = whole.reset_index().groupby('player_id').season.min()
    b['exp'] = b.t - b.player_id.map(info.draft_year).fillna(b.player_id.map(first))
    b['pick'] = b.player_id.map(info.draft_pick).fillna(300)
    born = pd.to_datetime(b.player_id.map(info.birth_date))
    b['age'] = ((pd.to_datetime(b.t.astype(str) + '-09-01') - born).dt.days / 365.25).fillna(22.98 + b.exp)
    m, c = b.t == base, cur.drop_duplicates('player_id').set_index('player_id')
    for k in ('pos', 'exp', 'pick'):
        b.loc[m, k] = b.player_id.map(c[k])[m].fillna(b.loc[m, k])
    P = json.load(open(os.path.join(K, '../../maxpf/next_params.json')))
    cuts = sorted(P['cuts'].items(), key=lambda kv: kv[1])          # as dynasty_title.maxpf_decay: week 17 is the whole season
    w = b.pos.map({p: float(np.interp(18 if complete or week >= 17 else week, [v for _, v in cuts], [P['by_cut'][k]['level'][p]['plain']['d'] for k, _ in cuts])) for p in POS})
    a0, a1, a2 = [look(S, b.player_id, b.t - j).drop(columns='pos').fillna(0) for S, j in ((cut, 0), (whole, 1), (whole, 2))]
    b['g'], b['prev'] = a0.g, a1.g
    b['avail'] = (a0.g + a1.g) / (min(week, 16) + np.where((b.exp > 0) | (a1.g > 0), 16, 0))
    b['n'] = a0.g + w * a1.g + w * w * a2.g
    for k in ['rec', *LV]:
        b[k] = (a0[k] + a1[k] * w + a2[k] * w * w) / b.n.clip(lower=.01)
        if k != 'rec':
            b['now' + k], b['last' + k] = a0[k] / a0.g.clip(lower=1), a1[k] / a1.g.clip(lower=1)
    eligible = b.g if eligible_week is None else look(eligibility, b.player_id, b.t).g.fillna(0)
    b = b[(eligible + b.prev >= 4) & (b.exp >= 0)].reset_index(drop=True)
    out = []
    for h in range(1, 6):
        z = b.assign(h=h)
        y = look(whole, z.player_id, z.t + h).fillna({'g': 0, **{r: 0 for r in LV}})
        z['games'] = y.g.values
        for r in LV:
            z['total' + r] = y[r].values
        z.loc[z.t + h > through, ['games'] + ['total' + r for r in LV]] = np.nan          # not finished: never trained on
        out.append(z[(z.t + h <= through) | (z.t == base)])
    return pd.concat(out, ignore_index=True), whole


def design(d, r, pos):
    level = (d[r] * d.n + 4 * TYPICAL[pos]) / (d.n + 4)
    scale = 6. if pos == 'QB' else 5.
    skill = ((level - TYPICAL[pos]) / scale).clip(-2.5, 2.)
    recent = ((d['now' + r] - d['last' + r]) / scale).clip(-2, 2) * (d.g.clip(0, 8) / 8) * (d.prev.clip(0, 8) / 8)
    h = (d.h - 1) / 4
    cap, youth = np.log(301 / d.pick.clip(1, 300)) / 4, np.exp(-d.exp / 2)
    avail, absent = d.avail.clip(0, 1), (d.g == 0).astype(float)
    X = np.column_stack([np.ones(len(d)), skill, skill.clip(lower=0), (skill - 1).clip(lower=0), recent, avail, absent,
                         d.g / 14, d.prev / 16, np.log1p(d.n) / 3, cap, cap * youth, youth, (d.rec / 4).clip(0, 2), h, h * skill,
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


def project(B, league, base=None, *, complete=False, rules=None):
    """PAR for the five seasons after `base`, from completed outcomes: a frame by player_id, one column a season."""
    base = base or int(B.t.max())
    rules = rules or scoring(league, base)
    through = base if complete else base - 1
    train = B[(B.t < base) & (B.t + B.h <= through)].copy()
    if train.games.isna().any():
        raise ValueError('Missing training outcome')
    train['w'] = 1 / train.groupby(['player_id', train.t + train.h, 'pos']).h.transform('size')
    now, out = B[B.t == base], []
    for pos in POS:
        for r in sorted(set(rules)):
            tr = train[train.pos == pos]
            te = now[(now.pos == pos) & now.h.map(lambda h: rules[h - 1] == r)]
            if te.empty:                           # a past base's seasons still to come
                continue
            lv, g, u = LV[r][pos], tr.games.values, tr.w.values
            s = tr['total' + r].values / np.maximum(1, g)
            above, cap, gw = (s > lv) * 1., max(24., float((s - lv).max()) + 1), g / 12
            X, T = design(tr, r, pos), design(te, r, pos)
            c = [fit(X, y, w * u, q) for y, w, q in (((g > 0) * 1., np.ones(len(g)), 4), ((g - 1) / 16, (g > 0) * 1., 3),
                                                    (above, gw, 3), (np.maximum(0, s - lv) / cap, gw * above, 1.))]
            play, games, hit, margin = [expit(T @ b) for b in c]
            out.append(te[['player_id', 'h']].assign(par=play * (1 + 16 * games) * hit * margin * cap))
    o = pd.concat(out).pivot(index='player_id', columns='h', values='par')
    assert (o.notna().all().all() or base < B.t.max()) and not (o.values < 0).any()
    return o.set_axis([f't{base + h}' for h in o.columns], axis=1)


def rate(whole, league, *, base=None):
    """Value points (title odds x 100) per point of PAR, from the replays of 2015 on, in the replays' own scoring."""
    base = base or nflweek.current(RAW).season
    # The historical title replays used 1.25 for SF TEs even when all
    # five *future* seasons use 1.00. Keep their conversion in those units.
    r = RULE[league][0]
    R = pd.read_csv(f'{K}/replay_title_odds_{league}.csv').set_index(['pid', 'season']).d_title * 100
    # Never treat a missing replay season as thousands of zero title effects.
    a = whole.reset_index()
    a = a[(a.season < base) & a.season.isin(R.index.get_level_values('season'))]
    par = np.maximum(0, a[r] - a.g * a.pos.map(LV[r])).values
    y = R.reindex(pd.MultiIndex.from_arrays([a.player_id, a.season])).fillna(0).values
    return float(par @ y / (par @ par))


def discounts(B, league, k, *, base=None):
    """How much a low-value season is marked down (or up), by position: {pos: b}; a season worth f < 2 value points counts
    f x (1 + b x (1 - f / 2)), 2 or more as it is (Dec 17, 2026).

    Small projected seasons ran high at receiver: the PAR came in under its projection, and the replays pay less for a
    point of PAR in a small season than in a big one. b is learned from the forecasts this method would have made after
    each season since 2014 against the replays' title odds, each player-season counted once, and pulled to zero: nothing
    unless the miss is two standard errors (clustered by player) from zero."""
    R = pd.read_csv(f'{K}/replay_title_odds_{league}.csv').set_index(['pid', 'season']).d_title * 100
    base = base or int(B.t.max())
    years = R.index.get_level_values('season')
    last = min(base - 1, years.max())
    H = []
    for t in range(2014, last):
        o = project(B, league, t, rules=scoring(league, base))
        z = B[(B.t == t) & (B.t + B.h >= 2015) & (B.t + B.h <= last) & (B.t + B.h).isin(years)][['player_id', 'pos', 't', 'h']]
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


def main():
    league, path = sys.argv[1:3]
    cut = nflweek.current(RAW)
    week = int(sys.argv[3]) if len(sys.argv) > 3 else cut.week
    complete = cut.complete and week == cut.week
    if complete:
        nflweek.check_stats(cut, RAW)
    years = [f't{y}' for y in cut.years]
    O = pd.read_csv(path)
    old = [c for c in O.columns if c.startswith('old_t')]
    if [c for c in O if c.startswith('t') and c[1:].isdigit()] != years or (
            old and old != ['old_' + c for c in years]):
        raise ValueError('Input season columns do not match the current NFL season')
    if old:                                     # run twice: start again from the old projections
        O[years] = O[old]; O = O.drop(columns=old + ['method'])
    B, whole = panel(week, O, base=cut.season, complete=complete)
    P, k = project(B, league, complete=complete), rate(whole, league, base=cut.season)
    O = O.join(O[years].add_prefix('old_'))
    V = P.reindex(O.player_id).values * k
    b = discounts(B, league, k)
    V = V * (1 + O.pos.map(b).values[:, None] * np.clip(1 - V / 2, 0, None))
    has = np.isfinite(V).all(axis=1)
    need = O.g + O.g_prev >= 4
    assert (has | ~need).all(), ('no projection for', O[need & ~has].name.tolist())
    assert set(P.index) <= set(O.player_id), ('projected but not in the file', sorted(set(P.index) - set(O.player_id)))
    O[years] = np.where(has[:, None], V, O[years].values)
    O['method'] = np.where(has, 'one', 'old')
    O['title3'], O['title5'] = O[years[:3]].sum(axis=1).round(1), O[years].sum(axis=1).round(1)
    O = O.sort_values('title5', ascending=False)
    O.to_csv(path, index=False)
    tr = B[B.t < cut.season]
    print(f'one_method {league}: week {week}, {has.sum()} players; {k:.5f} value points a point of PAR; low-value seasons x (1 + b(1 - f/2)), b ' +
          ', '.join(f'{p} {v:+.3f}' for p, v in b.items()) + f'; trained on {len(tr)} rows, '
          f'{len(tr.assign(s=tr.t + tr.h).drop_duplicates(["player_id", "s"]))} player-seasons, outcomes {int((tr.t + tr.h).min())}-{int((tr.t + tr.h).max())}')


if __name__ == '__main__':
    main()
