"""A quarterback's chance of starting week 1 next season (Dec 4, 2026; Colin: "Would be better to have something that
sorta predicts next year starter like combo of age contract performance of season").

The page can't know next season's starters in season, so this predicts them from what it does know at the week cut:
- his starts: share of his team's games through the cut, of its last four, his team's week-1 start this season, his
  starts the season before (starting QBs from nflverse's schedules);
- his play: his level above the QB level (the page's), this season's level, passing EPA per dropback;
- who he is: age, years in the league, draft pick (undrafted as pick 300);
- his contract (OverTheCap through nflverse, the deal in force): cap share, years left, rookie deal, guaranteed share;
- his team: win share and points a game through the cut, and another QB taken in round 1 in its last two drafts.
Label: he started his team's (any team's) first regular-season game the next season. Logistic regression on
standardized inputs (missing filled with the training median, with a flag for a missing contract), held out by base
season; a boosted classifier is fitted the same way for comparison (`python3 qbstart.py <sf|1qb> <week>` prints both).

starter_prob(B, d, week_now, LV, train_upto) -> probability for each QB row of B (NaN for other positions).
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import boosted

RAW = boosted.RAW
FEATS = ['st_share', 'st_last4', 'st_wk1', 'st_prev', 'lvl', 'lvl_now', 'epa_db', 'age', 'exp', 'pick_l',
         'c_apy', 'c_left', 'c_rookie', 'c_gtd', 'c_miss', 'win', 'tm_pg', 'r1_mate']
_CACHE = {}


def _sched():
    if 'sched' not in _CACHE:
        s = pd.read_parquet(f'{RAW}/sched.parquet', columns=['season', 'game_type', 'week', 'away_team', 'home_team',
                                                              'away_score', 'home_score', 'away_qb_id', 'home_qb_id'])
        s = s[(s.game_type == 'REG') & (s.season >= 2011)]
        a = pd.DataFrame(dict(season=s.season, week=s.week, team=s.away_team, qb=s.away_qb_id, pf=s.away_score, pa=s.home_score))
        h = pd.DataFrame(dict(season=s.season, week=s.week, team=s.home_team, qb=s.home_qb_id, pf=s.home_score, pa=s.away_score))
        g = pd.concat([a, h], ignore_index=True)
        g['qb'] = g.qb.astype(str)
        _CACHE['sched'] = g
    return _CACHE['sched']


def features(B, d, week_now, LV):
    """Starter-model inputs and label for B's QB rows (the others are dropped)."""
    G = _sched()
    Q = B[B.pos == 'QB'].copy()
    played = G[G.pf.notna()]
    cut = played[played.week <= week_now]
    tm = d[d.week <= week_now].sort_values('week').groupby(['player_id', 'season']).team.last().to_dict()
    tgames = {k: g.sort_values('week') for k, g in cut.groupby(['season', 'team'])}
    starts_all = played.groupby(['qb', 'season']).size().to_dict()
    wk1 = G[G.week == G.groupby(['season', 'team']).week.transform('min')]
    wk1_set = set(zip(wk1.qb, wk1.season))
    W = []
    for y in sorted(set(Q.t)):
        f = f'{RAW}/stats_player_week_{y}.parquet'
        if os.path.exists(f):
            s = pd.read_parquet(f, columns=['player_id', 'season', 'week', 'season_type', 'attempts', 'sacks_suffered', 'passing_epa'])
            W.append(s[(s.season_type == 'REG') & (s.week <= week_now)])
    W = pd.concat(W)
    W['player_id'] = W.player_id.astype(str)
    E = W.groupby(['player_id', 'season'])[['attempts', 'sacks_suffered', 'passing_epa']].sum()
    P = pd.read_parquet(f'{RAW}/players.parquet', columns=['gsis_id', 'position', 'draft_round', 'rookie_season', 'draft_year'])
    r1 = P[(P.position == 'QB') & (P.draft_round == 1)].copy()
    r1['gsis_id'] = r1.gsis_id.astype(str)
    r1_team = {}
    for pid, dy in zip(r1.gsis_id, r1.draft_year):
        for y in (dy, dy + 1):          # his team in his first two seasons
            t_ = tm.get((pid, y))
            if t_ is not None:
                r1_team.setdefault((t_, y), set()).add(pid)
    Q = boosted.contract_cols(Q)
    rows = []
    for x in Q.itertuples():
        p, t = x.player_id, x.t
        team = tm.get((p, t))
        g = tgames.get((t, team)) if team is not None else None
        n = len(g) if g is not None else 0
        e = E.loc[(p, t)] if (p, t) in E.index else None
        db = (e.attempts + e.sacks_suffered) if e is not None else 0
        rows.append(dict(
            st_share=(g.qb == p).mean() if n else 0.0,
            st_last4=(g.qb.tail(4) == p).mean() if n else 0.0,
            st_wk1=float((p, t) in wk1_set),
            st_prev=min(starts_all.get((p, t - 1), 0) / 17, 1.0),
            lvl=x.level - LV['QB'], lvl_now=x.level_raw - LV['QB'] if pd.notna(x.level_raw) else np.nan,
            epa_db=e.passing_epa / db if db >= 50 else np.nan,
            age=x.age, exp=x.exp, pick_l=np.log(x.pick if pd.notna(x.pick) and x.pick > 0 else 300),
            c_apy=x.c_apy, c_left=x.c_left, c_rookie=x.c_rookie, c_gtd=x.c_gtd, c_miss=float(pd.isna(x.c_apy)),
            win=((g.pf > g.pa).sum() + 0.5 * (g.pf == g.pa).sum()) / n if n else np.nan,
            tm_pg=g.pf.mean() if n else np.nan,
            r1_mate=float(len(r1_team.get((team, t), set()) - {p}) > 0),
            start_next=float((p, t + 1) in wk1_set) if t + 1 <= int(played.season.max()) else np.nan))
    F = pd.DataFrame(rows, index=Q.index)
    return pd.concat([Q[['player_id', 'name', 't']], F], axis=1)


class Logit:
    def fit(self, X, y):
        from sklearn.linear_model import LogisticRegression
        self.med = X.median()
        Z = X.fillna(self.med)
        self.mu, self.sd = Z.mean(), Z.std().replace(0, 1)
        self.m = LogisticRegression(C=1.0, max_iter=2000).fit((Z - self.mu) / self.sd, y)
        return self

    def predict(self, X):
        return self.m.predict_proba((X.fillna(self.med) - self.mu) / self.sd)[:, 1]


class Boost:
    def fit(self, X, y):
        import lightgbm as lgb
        self.m = lgb.LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=7, min_child_samples=20,
                                    subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=1,
                                    random_state=7).fit(X, y)
        return self

    def predict(self, X):
        return self.m.predict_proba(X)[:, 1]


def heldout(F, kind=Logit, seasons=None):
    """Probability for each row from a model fitted on the other base seasons' labelled rows."""
    out = pd.Series(np.nan, index=F.index)
    lab = F.start_next.notna()
    for t in (seasons if seasons is not None else sorted(F.t.unique())):
        tr = lab & (F.t != t)
        te = F.t == t
        if te.any():
            out[te] = kind().fit(F.loc[tr, FEATS], F.loc[tr, 'start_next']).predict(F.loc[te, FEATS])
    return out


def fitted(F, kind=Logit):
    lab = F.start_next.notna()
    return kind().fit(F.loc[lab, FEATS], F.loc[lab, 'start_next'])


if __name__ == '__main__':
    from sklearn.metrics import roc_auc_score, log_loss
    lg, wk = sys.argv[1], int(sys.argv[2])
    sys.argv = ['dynasty_title.py', lg, f'--week={wk}', '--seeds=1']
    import dynasty_title as T
    F = features(T.B[(T.B.t >= 2013) & (T.B.t <= 2026)], T.d, T.WEEK_NOW, T.LV)
    L = F[F.start_next.notna()]
    print(f'{lg}, week {wk}: {len(L)} QB-seasons 2013-2025 labelled, {L.start_next.mean():.2f} started week 1 next season')
    for name, kind in (('logistic', Logit), ('boosted', Boost)):
        p = heldout(L, kind)
        print(f'  {name}: held out by base season, AUC {roc_auc_score(L.start_next, p):.3f}, log loss {log_loss(L.start_next, p):.3f} '
              f'(base rate {log_loss(L.start_next, np.full(len(L), L.start_next.mean())):.3f})')
        b = pd.cut(p, [0, .1, .3, .5, .7, .9, 1.0], include_lowest=True)
        print('    calibration (predicted band: n, actual):', {str(k): (int(v['size']), round(float(v['mean']), 2)) for k, v in
                                                            L.start_next.groupby(b, observed=True).agg(['size', 'mean']).iterrows()})
    for st in ('st_share', 'st_last4'):
        print(f'  {st} alone: AUC {roc_auc_score(L.start_next, L[st]):.3f}')
    m = fitted(L)
    print('  logistic coefficients (per standard deviation):', {k: round(float(v), 2) for k, v in zip(FEATS, m.m.coef_[0])})
    N = F[F.t == 2026].copy()
    N['p'] = m.predict(N[FEATS])
    print('  2026, chance of starting week 1 of 2027 (logistic, all labelled seasons):')
    print(N.sort_values('p')[['name', 'age', 'st_share', 'st_last4', 'lvl', 'c_left', 'r1_mate', 'p']].round(2).to_string(index=False))
