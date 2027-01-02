"""Check returning backs on earlier seasons, using only preceding years to fit each forecast.

Use the 2012–25 parquet inputs from fit/download.py plus a private cache outside Git.
Run python -m fit.roster_forward NFL_DIR CACHE. Fit once per winter on full seasons,
then grade fantasy Weeks 1–14. This isolates the player rates, without trades or rookie drafts.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from fit import fit_next as fit
from fit.roster_fixes import adjust, leaders
from fit.roster_history import Cache
from maxpf import lineup, model, sim


def vintage(rows, year, *, all_players=False):
    """Use the same forms and tree settings as fit_next with fixed equal-weight blends."""
    import lightgbm as lgb
    from sklearn.linear_model import LinearRegression, LogisticRegression

    N = fit.N
    x = rows.loc[rows.season <= year].copy()
    training = x.season < year
    target = ~training if all_players else ~training & x.roster
    for pos in fit.POS:
        ix = x.position == pos
        for name, td in [('lvl', False), ('td', True)]:
            coef = N.lev_fit(x[ix & training & x.design], pos, td)
            x.loc[ix, name] = N.lev_pred(x[ix], coef, pos, td)
    x['tier'] = np.digitize(x.lvl, fit.TIERS)
    x['band'] = pd.cut(x.age.fillna(27), fit.BANDS, labels=False)
    for pos in fit.POS:
        tr = training & x.roster & (x.position == pos)
        te = target & (x.position == pos)
        fill = x.loc[tr, 'aw'].median()
        a = fit.dmat(x[tr], fill)
        b = fit.dmat(x[te], fill).reindex(columns=a.columns, fill_value=0.)
        plays = x.loc[tr, 'gy'] > 0
        prob = LogisticRegression(max_iter=4000).fit(a, plays).predict_proba(b)[:, 1]
        x.loc[te, 'exit'] = 1. - prob
        share = (x.loc[tr, 'gy'] / x.loc[tr, 'tg_y'])[plays]
        x.loc[te, 'dur'] = prob * np.clip(LinearRegression().fit(a[plays], share).predict(b), .05, 1.)

    def tree(mask, response, weight=None):
        reg = lgb.LGBMRegressor(verbose=-1, n_jobs=1, random_state=7, **N.SET)
        reg.fit(x.loc[mask, N.FEATS], response[mask], sample_weight=weight[mask] if weight is not None else None)
        return reg.predict(x.loc[target, N.FEATS])

    played, weight = N.level_rows(x)
    level = tree(training & played, x.y / x.M, weight)
    games = tree(training & x.roster, x.gy / x.tg_y)
    train = training & x.roster
    classifier = lgb.LGBMClassifier(verbose=-1, n_jobs=1, random_state=7, **dict(N.SET, objective='binary'))
    classifier.fit(x.loc[train, N.FEATS], x.loc[train, 'gy'] == 0)
    cols = ['season', 'position', 'player_id', 'M', 'td', 'dur', 'gy', 'pts_y', 'exit',
            'p1', 'p2', 'p3', 'g1', 'g2', 'g3', 'age', 'yrs', 'team1']
    if all_players:
        cols += ['pick', 'roster', 'targets1', 'carries1', 'attempts1']
    result = x.loc[target, cols].copy()
    result['p_lost'] = .5 * (result['exit'] + classifier.predict_proba(x.loc[target, N.FEATS])[:, 1])
    result['level'] = .5 * result.M * (result.td + np.maximum(0., level))
    result['availability'] = .5 * (result.dur + np.clip(games, 0., 1.))
    result['projection'] = result.level * result.availability * 13
    result['rank'] = result.groupby('position').projection.rank(ascending=False, method='first')
    return result


def forward(raw, cache, *, all_players=False):
    path = cache / 'rows_full.parquet'
    if not path.exists():
        cuts = fit.N.CUT
        try:
            fit.N.CUT = {'full': 99}
            fit.N.build(str(raw), str(cache))
        finally:
            fit.N.CUT = cuts
    rows = fit.N.prep(pd.read_parquet(path).sort_values(['season', 'player_id']).reset_index(drop=True))
    frames = []
    for year in range(2018, 2026):
        predictions = vintage(rows, year, all_players=all_players)
        actual = pd.read_parquet(raw / f'stats_player_week_{year}.parquet')
        games = actual[(actual.season_type == 'REG') & (actual.week <= 14) & actual.position.isin(fit.POS)].copy()
        games['points'] = (games.fantasy_points + games.fantasy_points_ppr) / 2
        labels = games.groupby('player_id').points.agg(['sum', 'size'])
        result = predictions.join(labels, on='player_id').fillna({'sum': 0., 'size': 0.})
        result['at_actual_games'] = result['size'] * result.level
        frames.append(result)
    return pd.concat(frames, ignore_index=True)


def superflex(raw, pred, year, seed, n):
    """Frozen synthetic rosters isolate veteran production. Use the same draws for each rule."""
    rng = np.random.default_rng(seed)
    slots = lineup.parse_slots(['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX', 'FLEX', 'SUPER_FLEX'])
    teams = [sim.Team(i + 1, str(i)) for i in range(12)]
    before = pd.read_parquet(raw / f'stats_player_week_{year-1}.parquet')
    te = before[(before.season_type == 'REG') & (before.position == 'TE')]
    premium = 1 + te.receptions.sum() / (te.fantasy_points + te.fantasy_points_ppr).sum()
    pool = pred.groupby('position').M.first().to_dict()
    pool['TE'] *= premium
    players = []
    for pos, count in dict(QB=4, RB=8, WR=10, TE=4).items():
        rows = pred[pred.position == pos].nlargest(count * 12, 'projection')
        owners = rng.permutation(np.tile(np.arange(12), count))
        for r, owner in zip(rows.itertuples(), owners, strict=True):
            lvl = r.level * (premium if pos == 'TE' else 1.)
            tier = model.tier_of(pos, lvl, pool[pos])
            gp = np.clip(r.availability / max(.01, 1 - r.p_lost), .2, .995)
            history = [(r.p1, r.g1), (r.p2, r.g2), (r.p3, r.g3)]
            _, sd = model.preseason_level(pos, history, r.age, 1., r.yrs)
            players.append(sim.Player(r.player_id, '', pos, str(r.team1), owner, lvl, sd, tier,
                                      model.first_game(None, pos, tier)[0], p_lost=r.p_lost,
                                      miss=model.miss_rate_for(pos, tier, gp), miss_n=0))
    weeks = list(range(1, 15))
    byes = {t: {int(rng.integers(5, 15))} for t in sorted({p.nfl_team for p in players})}
    season = sim.Season(weeks, weeks, {}, byes, 0, [], pool=pool, swing_sd=model.season_swing(0))
    top = leaders(players)
    forecasts = {}
    for name, rb, games in [('base', 1., 1.), ('rb5', 1.05, 1.), ('rb10', 1.1, 1.),
                            ('games', 1., 1.04), ('both', 1.05, 1.04)]:
        roster = adjust(players, top, rb=rb, games=games)
        res = sim.simulate(roster, teams, slots, season, n, seed)
        forecasts[name] = res.maxpf.mean(0)
    # Load target weeks only after all variants have made their forecasts.
    games = pd.read_parquet(raw / f'stats_player_week_{year}.parquet')
    games = games[(games.season_type == 'REG') & (games.week <= 14)].copy()
    games['points'] = (games.fantasy_points + games.fantasy_points_ppr) / 2
    weekly = games.pivot_table(index='player_id', columns='week', values=['points', 'receptions'], aggfunc='sum')
    weekly = weekly.reindex([p.pid for p in players]).fillna(0.)
    scores = weekly.points.to_numpy() + .5 * weekly.receptions.to_numpy() * np.array([[p.pos == 'TE'] for p in players])
    actual = []
    for owner in range(12):
        pos = {q: np.array([i for i, p in enumerate(players) if p.pos == q and p.owner == owner]) for q in pool}
        vectors = lineup.count_vectors(slots, {q: len(ix) for q, ix in pos.items()})
        mx, _ = lineup.best_and_started(scores.T, scores.T, pos, slots, vectors)
        actual.append(mx.sum())
    return pd.DataFrame(forecasts).sub(actual, axis=0).assign(season=year, seed=seed)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('raw', type=Path)
    ap.add_argument('cache', type=Path)
    ap.add_argument('--teams', action='store_true')
    args = ap.parse_args()
    cache = Cache(args.cache).root
    results = forward(args.raw, cache)
    results.to_parquet(cache / 'forward.parquet')
    rb = results[(results.position == 'RB') & (results['rank'] <= 36)]
    annual = rb.groupby('season')[['sum', 'at_actual_games', 'projection', 'size']].sum()
    print(annual.round(1).to_string())
    for factor in (1., 1.05, 1.10):
        err = rb.projection * factor - rb['sum']
        print('RB', factor, 'bias', round(err.mean(), 2), 'RMSE', round(np.sqrt((err ** 2).mean()), 2))
    if args.teams:
        frames = []
        for year, pred in results.groupby('season'):
            for i in range(3):
                frames.append(superflex(args.raw, pred, year, 10 * year + i, 300))
            table = pd.concat(frames, ignore_index=True)
            table.to_csv(cache / 'team_errors.csv', index=False)
            print('Completed', year, flush=True)
        errors = table.drop(columns=['season', 'seed'])
        print('RMSE', errors.pow(2).mean().pow(.5).round(1))
        print('Bias', errors.mean().round(1))


if __name__ == '__main__':
    main()
