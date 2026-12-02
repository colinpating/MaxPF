"""Fair tests of trade-check improvements (Nov 30, 2026).

Colin: "I feel we're being overly quick to reject potential improvements by comparing a half baked idea to an already
optimized model we currently have based on current inputs so be thoughtful about how you're testing best possible
version".

What this changes against the checks so far (marcel_check.py, horizon_check.py, pergame_check.py, curve_blend_check.py):
1. One held-out design for every method: base seasons 2014-2020 held out one at a time, and players split into ten
   groups, so a player's own seasons are never in his training data (the comparables already left him out; the fitted
   models didn't, which a flexible model could exploit).
2. Every method gets the whole chain refitted for it, a base season at a time: recal (position and age band, draft round
   in a player's first two seasons), the season-by-age correction and the top pull-in. Before, the top pull-in was
   refitted for Marcel but not for the split projection, which was then dropped for its top.
3. Ideas that lose alone can still carry information: a stack (each position's non-negative mix of the methods, weights
   fitted on other base seasons, nested) tests whether a method adds anything to the others.
4. Measures that match a trade, on the discounted five-season title odds the page shows: trade accuracy (every pair of
   players in a base season; the share of the value at stake that the projection puts on the right side), squared
   error (what package trades add up), and the rank correlation used so far. Ranges from resampling players.
5. Challengers get tuned too (ridge penalty by cross-validation inside the training data; GBM settings shown side by
   side). The page's own settings were tuned on these seasons, so a challenger's win here is conservative.

usage: python3 fair_test.py [sf|1qb] build        level-1 projections, cached in /tmp/nfl/ktc/fair_<lg>_l1.pkl
       python3 fair_test.py [sf|1qb] gbm [names]  boosted models (VARIANTS), cached in /tmp/nfl/ktc/fair_<lg>_gbm.pkl
       python3 fair_test.py [sf|1qb] eval         every method alone, each with its own chain, against the page
       python3 fair_test.py [sf|1qb] blend        the page mixed with the boosted model: where it helps, nested share
       python3 fair_test.py [sf|1qb] chrono       chronological replay (only what was known at each base season)
       python3 fair_test.py [sf|1qb] now          today's values under the page and the mix -> fair_now_<lg>_<date>.csv
       python3 fair_test.py [sf|1qb] unit         line vs big-season curve against the replays' measured title odds
(nflverse data in /tmp/nfl/raw from fit/download.py, plus contracts.parquet: nflverse-data release "contracts",
historical_contracts.parquet)
"""
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
from scipy.optimize import nnls
from scipy.stats import norm, spearmanr

warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dynasty_title as T                      # reads the league from the command line
import horizon_check as HC
import pergame_check as PG
import curve
import recal

RAW = '/tmp/nfl/raw'
OUT = '/tmp/nfl/ktc'
LG = T.LG
STAGE = next((a for a in sys.argv[2:] if not a.startswith('--')), 'eval')
H5 = range(1, 6)
POSL = ['QB', 'RB', 'WR', 'TE']
T0, T1 = 2014, 2020            # base seasons held out (five seasons of outcomes by 2025)
NF = 10                        # player groups
DISC = np.array([1.08 ** -(h - 1) for h in H5])


# ------------------------------------------------------------------------------------------------ features
import boosted                                  # the features, settings and player groups (shared with the page)


def add_features(B):
    F = boosted.add_features(B, T.d, T.LV, T.TE_BONUS, T.WEEK_NOW).drop(columns='posc')
    return F if 'c_apy' in F else boosted.contract_cols(F)        # the contract columns (out of the page's inputs since Dec 2)


FEATS = boosted.FEATS


def base_table():
    pk = f'{OUT}/fair_{LG}_base.pkl'
    if os.path.exists(pk):
        return pd.read_pickle(pk)
    B = T.B[(T.B.t >= 2013) & (T.B.t <= 2024)].copy()
    # outcomes on the big-season curve too (curve.py), for the curve-unit versions
    Fc = T.FULL[['player_id', 'season', 'pts', 'g', 'pos']].copy()
    Fc['vc'] = curve.title_odds(Fc.pts.values, Fc.g.values, Fc.pos.values, LG)
    vc = Fc.set_index(['player_id', 'season']).vc
    for h in H5:
        B[f'yc{h}'] = vc.reindex(list(zip(B.player_id, B.t + h))).fillna(0.0).values
    B = add_features(B)
    B['fold'] = B.player_id.map(boosted.folds(B.player_id))
    m = pd.read_csv(os.path.join(HERE, f'replay_title_odds_{LG}.csv')).set_index(['pid', 'season']).d_title * 100
    for h in H5:
        B[f'a{h}'] = [m.get((p, t + h), 0.0) for p, t in zip(B.player_id, B.t)]
        B[f'ar{h}'] = [(t + h) >= 2015 for t in B.t]            # replay-measured outcome available
    lv = B.pos.map(T.LV)
    B['test'] = B.t.between(T0, T1) & (B.level_sel > lv - 4) & (B.g + B.g_prev >= 4)
    B.to_pickle(pk)
    return B


# ------------------------------------------------------------------------------------------------ level 1
def title_line(ppg, games, sd, lv):
    z = (ppg - lv) / sd
    return np.maximum(0.0, games) * T.K * ((ppg - lv) * norm.cdf(z) + sd * norm.pdf(z))


ZG = np.linspace(-4, 4, 81)
ZW = norm.pdf(ZG) / norm.pdf(ZG).sum()


def title_curve(ppg, games, sd, pos):
    """Expected title odds on the big-season curve with points a game spread normally (games at their expectation)."""
    ppg = np.asarray(ppg, float)[:, None] + np.asarray(sd, float) * ZG[None, :]
    g = np.maximum(0.0, np.asarray(games, float))[:, None] * np.ones_like(ZG)[None, :]
    v = curve.title_odds((ppg * g).ravel(), g.ravel(), np.full(ppg.size, pos), LG).reshape(ppg.shape)
    return v @ ZW


def kpred(comps, h, x, col, floor=None):
    v = PG.kpredict(comps, h, x, col)
    return v if floor is None else max(floor, v)


def ridge_feats(D):
    a = D.age.values - 27
    X = np.c_[D.lvl.values, np.maximum(0, D.lvl.values), a, a ** 2, a * D.lvl.values, D.avail.values, D.n.values / 48,
              D.exp.clip(0, 15).values, D.logpick.values, D.xlevel.fillna(D.lvl).values, D.ppg_t.fillna(D.lvl).values - D.lvl.values,
              D.tgt_pg.values, D.car_pg.values, D.air_pg.values / 10, D.rush_pg.values / 10, D.att_pg.values / 10,
              D.tshare.fillna(0).values, D.rshare.fillna(0).values, D.c_apy.fillna(0).values, D.c_apy.isna().values,
              D.c_left.fillna(-1).values, D.c_rookie.fillna(0).values, (D.tm_ppg.fillna(22).values - 22) / 5]
    return X


def level1():
    from sklearn.linear_model import RidgeCV
    from sklearn.preprocessing import StandardScaler
    B = base_table()
    pool = B
    out = []
    t0 = time.time()
    for t in range(T0, T1 + 1):
        for k in range(NF):
            tr_all = pool[(pool.t != t) & (pool.fold != k)]
            te_all = pool[(pool.t == t) & (pool.fold == k) & pool.test]
            for p in POSL:
                lv = T.LV[p]
                tr, te = tr_all[tr_all.pos == p], te_all[te_all.pos == p]
                if not len(te):
                    continue
                P = {m: np.zeros((len(te), 5)) for m in ('A', 'Mr', 'R', 'C', 'B', 'F', 'L', 'Ac', 'Mc')}
                fits = [T.marcel_fit(tr, h, lv) for h in H5]
                P['Mr'] = T.marcel(fits, te, lv)
                for h in H5:
                    ph = tr[tr.t <= 2025 - h]
                    g, b, sd = fits[h - 1]
                    games = np.clip(T._gx(te, lv) @ g, 0, 17)
                    P['Mc'][:, h - 1] = title_curve(T._px(te) @ b, games, sd, p)
                    Xr = HC_feats_title(ph, lv)
                    P['R'][:, h - 1] = np.maximum(0, HC_feats_title(te, lv) @ np.linalg.lstsq(Xr, ph[f'y{h}'].values, rcond=None)[0])
                    sc = StandardScaler().fit(ridge_feats(ph))
                    rg = RidgeCV(alphas=np.logspace(-1, 3.5, 12)).fit(sc.transform(ridge_feats(ph)), ph[f'y{h}'].values)
                    P['L'][:, h - 1] = np.maximum(0, rg.predict(sc.transform(ridge_feats(te))))
                cm = T.fit_curve(p, t, drop=set(te.player_id))
                for i, (_, x) in enumerate(te.iterrows()):
                    P['A'][i] = [T.predict(tr, h, x) for h in H5]
                    P['Ac'][i] = [kpred(tr, h, x, f'yc{h}', 0.0) for h in H5]
                    gc = np.clip([kpred(tr, h, x, f'gm{h}') for h in H5], 0, 17)
                    pc = np.array([kpred(tr, h, x, f'pg{h}') for h in H5])
                    P['C'][i] = title_line(pc, gc, np.array([f[2] for f in fits]), lv)
                    P['B'][i] = T.curve_projection(cm, x, 5)
                    P['F'][i] = T.flat(x)
                for i, (ix, x) in enumerate(te.iterrows()):
                    out.append(dict(ix=ix, **{f'{m}{h}': P[m][i, h - 1] for m in P for h in H5}))
        print(f'  base season {t} done ({time.time() - t0:.0f}s)', flush=True)
    L1 = pd.DataFrame(out).set_index('ix')
    L1.to_pickle(f'{OUT}/fair_{LG}_l1.pkl')
    return L1


def HC_feats_title(D, lv):
    a = D.age.values - 27
    return np.c_[np.ones(len(D)), D.level.values, np.maximum(0, D.level.values - lv), a, a ** 2, D.avail.values]


GBM_CFG = {
    'g_l2': dict(objective='regression', learning_rate=0.03, n_estimators=500, num_leaves=15, min_child_samples=40,
                 subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0),
    'g_tw': boosted.SETTINGS,                                                                  # on the page since Nov 30
    'g_tw_s': dict(objective='tweedie', tweedie_variance_power=1.3, learning_rate=0.03, n_estimators=700, num_leaves=7,
                   min_child_samples=80, subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_lambda=5.0),
    'g_dt': dict(objective='regression', learning_rate=0.03, n_estimators=500, num_leaves=15, min_child_samples=40,
                 subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0),     # on the replays' title odds
}
GFEATS = boosted.GFEATS


def stacked(D, target):
    """One row per player, base season and season ahead (1-5) with an outcome."""
    rows = []
    for h in H5:
        q = D[D.t <= 2025 - h] if target == 'y' else D[(D.t <= 2025 - h) & D[f'ar{h}']]
        q = q.assign(h=h, yy=q[f'{target}{h}'].values)
        rows.append(q)
    return pd.concat(rows)


BASEF = ['lvl', 'lvl_raw', 'age', 'avail', 'g', 'g1', 'g2', 'n', 'exp', 'ppg_t', 'ppg_1', 'ppg_2', 'posc', 'h']
USAGE = ['xlevel', 'tgt_pg', 'car_pg', 'air_pg', 'rush_pg', 'att_pg', 'pyd_pg', 'tshare', 'rshare', 'ashare', 'tshare_t']
CONTRACT = ['c_apy', 'c_left', 'c_rookie', 'c_gtd']
VARIANTS = {          # name: (settings, features, target)
    'g_l2': ('g_l2', GFEATS, 'y'), 'g_tw': ('g_tw', GFEATS, 'y'), 'g_tw_s': ('g_tw_s', GFEATS, 'y'), 'g_dt': ('g_dt', GFEATS, 'a'),
    'gb_prod': ('g_tw', BASEF, 'y'),                                   # production, age and games only (the page's inputs)
    'gb_draft': ('g_tw', BASEF + ['logpick'], 'y'),
    'gb_usage': ('g_tw', BASEF + USAGE, 'y'),
    'gb_contract': ('g_tw', BASEF + CONTRACT, 'y'),
    'gb_nocontract': ('g_tw', BASEF + ['logpick'] + USAGE + ['tm_ppg'], 'y'),
    'gb_noteam': ('g_tw', BASEF + ['logpick'] + USAGE + CONTRACT, 'y'),
    'gb_dtw': ('g_tw', GFEATS, 'a+'),                                  # the replays' title odds (negatives as 0), tweedie
}


def gbm(names):
    import lightgbm as lgb
    B = base_table()
    B = B.assign(posc=B.pos.map({p: i for i, p in enumerate(POSL)}))
    gp = f'{OUT}/fair_{LG}_gbm.pkl'
    have = pd.read_pickle(gp) if os.path.exists(gp) else pd.DataFrame(index=B.index[B.test.values])
    for name in names:
        cfg_name, feats, target = VARIANTS[name]
        cfg = GBM_CFG[cfg_name]
        P = np.zeros((len(B), 5))
        t0 = time.time()
        for t in range(T0, T1 + 1):
            for k in range(NF):
                te = B[(B.t == t) & (B.fold == k) & B.test]
                if not len(te):
                    continue
                tr = stacked(B[(B.t != t) & (B.fold != k)], target.rstrip('+'))
                if target == 'a+':
                    tr = tr.assign(yy=tr.yy.clip(lower=0))
                mdl = lgb.LGBMRegressor(verbose=-1, n_jobs=int(os.environ.get('NJOBS', 2)), random_state=7, **cfg).fit(
                    tr[feats], tr.yy, categorical_feature=['posc'] if 'posc' in feats else 'auto')
                for h in H5:
                    P[B.index.get_indexer(te.index), h - 1] = np.maximum(0, mdl.predict(te.assign(h=h)[feats]))
        sel = B.test.values
        new = pd.DataFrame(P[sel], index=B.index[sel], columns=[f'{name}{h}' for h in H5])
        have = have.drop(columns=[c for c in new.columns if c in have], errors='ignore').join(new)
        have.to_pickle(gp)
        print(f'  {name} done ({time.time() - t0:.0f}s)', flush=True)
    return have


# ------------------------------------------------------------------------------------------------ level 2
def chain_fit(tr):
    """recal, season x age (RBs their own since Nov 30, evening) and the top pull-in, fitted on tr (pos, age, pick, exp,
    p1-p5, a1-a5): recal.fit_chain, the page's own calibration."""
    return recal.fit_chain(tr)


def chain_apply(tr, te, sa):
    cal, cell = recal.factors(tr.assign(pred3=tr.p1 + tr.p2 + tr.p3, act3=tr.a1 + tr.a2 + tr.a3))
    f = recal.row_factor(cal, cell, te)
    R = np.column_stack([te[f'p{h}'].values for h in H5]) * f[:, None] * recal.season_age_matrix(sa, te.age, te.pos)
    r = R.sum(axis=1)
    tp = sa['top']
    pulled = tp['below'] * np.minimum(r, tp['knee']) + tp['above'] * np.maximum(0, r - tp['knee'])
    k = np.where(r > 0, pulled / np.where(r > 0, r, 1), tp['below'])
    return R * k[:, None]


def evaluate(R, Pfun, qb_mix=True):
    """Held out a base season at a time. Pfun(excl) gives every row's five seasons (n x 5) from a fit that leaves the
    base seasons in excl out (only stacks use it). Returns rows with r1-r5 calibrated, r5d and a5d discounted."""
    parts = []
    for t in sorted(R.t.unique()):
        Ptest = Pfun({t})
        trs = []
        for u in sorted(R.t.unique()):
            if u == t:
                continue
            Pu = Pfun({t, u})
            m = (R.t == u).values
            trs.append(R[m].assign(**{f'p{h}': Pu[m, h - 1] for h in H5}))
        tr = pd.concat(trs)
        m = (R.t == t).values
        te = R[m].assign(**{f'p{h}': Ptest[m, h - 1] for h in H5})
        if qb_mix:
            for D in (tr, te):
                q = D.pos.eq('QB').values
                for h in H5:
                    D[f'p{h}'] = np.where(q, T.QB_MIX * D[f'p{h}'] + (1 - T.QB_MIX) * D[f'F{h}'], D[f'p{h}'])
        rr = chain_apply(tr, te, chain_fit(tr))
        te = te.assign(**{f'r{h}': rr[:, h - 1] for h in H5})
        parts.append(te)
    O = pd.concat(parts)
    O['r5d'] = O[[f'r{h}' for h in H5]].values @ DISC
    O['a5d'] = O[[f'a{h}' for h in H5]].values @ DISC
    O['r3'] = O.r1 + O.r2 + O.r3
    O['a3'] = O.a1 + O.a2 + O.a3
    return O


def method_P(R, spec):
    """spec: a method name, or {pos: method}. Returns n x 5."""
    if isinstance(spec, str):
        return R[[f'{spec}{h}' for h in H5]].values
    P = np.zeros((len(R), 5))
    for p, m in spec.items():
        q = (R.pos == p).values
        P[q] = R.loc[q, [f'{m}{h}' for h in H5]].values
    return P


def stack_pfun(R, mlist, by=('pos',), lam=0.0):
    """Non-negative weights for each method by position (and by young/veteran if 'young' in by), fitted on five-season
    totals against the replays' title odds, leaving out the base seasons in excl. lam: ridge pull toward equal weights."""
    grp = R.pos.values.copy()
    if 'young' in by:
        grp = grp + np.where(R.exp.fillna(99).values <= 1, '_y', '_v')
    A5 = R[[f'a{h}' for h in H5]].sum(axis=1).values
    M5 = np.column_stack([R[[f'{m}{h}' for h in H5]].sum(axis=1).values for m in mlist])
    Ph = np.stack([R[[f'{m}{h}' for h in H5]].values for m in mlist], axis=2)      # n x 5 x M

    def pf(excl):
        P = np.zeros((len(R), 5))
        keep = ~R.t.isin(excl).values
        for gname in np.unique(grp):
            gm = grp == gname
            fm = gm & keep
            X, y = M5[fm], A5[fm]
            if lam > 0:
                sc = np.sqrt(lam * (X ** 2).sum() / len(mlist))
                X = np.vstack([X, sc * np.eye(len(mlist))])
                y = np.r_[y, sc * np.full(len(mlist), (y.sum() / X[:fm.sum()].sum()))]
            w, _ = nnls(X, y)
            P[gm] = Ph[gm] @ w
        return P
    return pf


def weights_of(R, mlist, by=('pos',)):
    grp = R.pos.values.copy()
    if 'young' in by:
        grp = grp + np.where(R.exp.fillna(99).values <= 1, '_y', '_v')
    A5 = R[[f'a{h}' for h in H5]].sum(axis=1).values
    M5 = np.column_stack([R[[f'{m}{h}' for h in H5]].sum(axis=1).values for m in mlist])
    return {g: dict(zip(mlist, np.round(nnls(M5[grp == g], A5[grp == g])[0], 3))) for g in np.unique(grp)}


# ------------------------------------------------------------------------------------------------ measures
def season_stats(r, a):
    dr = np.sign(r[:, None] - r[None, :])
    da = a[:, None] - a[None, :]
    w = np.abs(da)
    ok = (dr * np.sign(da) > 0) + 0.5 * (dr == 0)
    return (w * ok).sum() / 2, w.sum() / 2


def measures(O, idx=None, col='r5d', act='a5d'):
    """trade accuracy (value-weighted pairs within a base season), squared error, rank correlation (mean of seasons),
    and the top 12 a season's actual over projected."""
    O = O if idx is None else O.iloc[idx]
    num = den = 0.0
    sp, topn, topd = [], 0.0, 0.0
    for _, g in O.groupby('t'):
        r, a = g[col].values, g[act].values
        n_, d_ = season_stats(r, a)
        num += n_; den += d_
        sp.append(spearmanr(r, a)[0])
        o = np.argsort(-r)[:12]
        topn += a[o].sum(); topd += r[o].sum()
    return dict(acc=num / den, mse=float(np.mean((O[col] - O[act]) ** 2)), rank=float(np.mean(sp)), top12=topn / topd)


def boot(O1, O0, n=600, seed=11):
    """Players resampled (all their base seasons together); paired differences O1 - O0."""
    assert (O1.index == O0.index).all()
    rng = np.random.default_rng(seed)
    pid = O1.player_id.values
    ids = np.unique(pid)
    rows = {p: np.where(pid == p)[0] for p in ids}
    D = []
    for _ in range(n):
        idx = np.concatenate([rows[p] for p in rng.choice(ids, len(ids))])
        m1, m0 = measures(O1, idx), measures(O0, idx)
        D.append([m1['acc'] - m0['acc'], m1['mse'] / m0['mse'] - 1, m1['rank'] - m0['rank']])
    return np.array(D)


def fmt_line(name, m, D=None):
    s = f'  {name:22s} trade acc {m["acc"]:.4f}  sq err {m["mse"]:6.2f}  rank {m["rank"]:.3f}  top12 {m["top12"]:.2f}'
    if D is not None:
        lo, hi = np.percentile(D, [5, 95], axis=0)
        s += (f' | vs page: acc {np.mean(D[:, 0]) * 100:+.2f}pp [{lo[0] * 100:+.2f},{hi[0] * 100:+.2f}] better {np.mean(D[:, 0] > 0):.0%};'
              f' sq err {np.mean(D[:, 1]) * 100:+.1f}% [{lo[1] * 100:+.1f},{hi[1] * 100:+.1f}];'
              f' rank {np.mean(D[:, 2]):+.3f} better {np.mean(D[:, 2] > 0):.0%}')
    return s


INC = {'QB': 'Mr', 'RB': 'A', 'WR': 'Mr', 'TE': 'Mr'}         # the page since Nov 30


def load():
    B = base_table()
    L1 = pd.read_pickle(f'{OUT}/fair_{LG}_l1.pkl')
    R = B.loc[L1.index].join(L1)
    gp = f'{OUT}/fair_{LG}_gbm.pkl'
    if os.path.exists(gp):
        R = R.join(pd.read_pickle(gp))
    return R.reset_index(drop=True)


def run_eval():
    R = load()
    print(f'{LG}: {len(R)} player-seasons, base seasons {T0}-{T1} held out (players in {NF} groups); measures on the '
          f'discounted five-season title odds after each method\'s own recal, season x age and top pull-in')
    cands = {'page (Marcel QB/WR/TE, comps RB)': INC}
    for m in ['A', 'Mr', 'R', 'C', 'B', 'L', 'Ac', 'Mc'] + [g for g in VARIANTS if f'{g}1' in R]:
        cands[m] = m
    res = {}
    for name, spec in cands.items():
        P = method_P(R, spec)
        res[name] = evaluate(R, lambda excl, P=P: P)
    base = res['page (Marcel QB/WR/TE, comps RB)']
    print(fmt_line('page', measures(base)))
    for name, O in res.items():
        if name.startswith('page'):
            continue
        print(fmt_line(name, measures(O), boot(O, base)))
    return R, res, base


def run_blend():
    """The page's projection mixed with the boosted model (g_tw), and where the mix helps."""
    R = load()
    P0, Pg, Pm = method_P(R, INC), method_P(R, 'g_tw'), method_P(R, 'Mr')
    young = (R.exp.fillna(99).values <= 1)[:, None]
    base = evaluate(R, lambda excl: P0)
    print(f'{LG}: the page and its mix with the boosted model, held out as above')
    print(fmt_line('page', measures(base)))
    V = {'half page, half boosted': 0.5 * P0 + 0.5 * Pg,
         'half Marcel (RBs too), half boosted': 0.5 * Pm + 0.5 * Pg,
         'mix only in first two seasons': np.where(young, 0.5 * P0 + 0.5 * Pg, P0),
         'mix only for veterans': np.where(young, P0, 0.5 * P0 + 0.5 * Pg),
         '75% boosted young, 50% veterans': np.where(young, 0.25 * P0 + 0.75 * Pg, 0.5 * P0 + 0.5 * Pg)}
    res = {}
    for nm, P in V.items():
        res[nm] = evaluate(R, lambda excl, P=P: P)
        print(fmt_line(nm[:22], measures(res[nm]), boot(res[nm], base)), '|', nm)
    a, b = res['half Marcel (RBs too), half boosted'], res['half page, half boosted']
    print(fmt_line('Marcel-RB mix vs mix', measures(a), boot(a, b)).replace('vs page', 'vs the mix'))
    # the boosted model's share, chosen on the other base seasons (nested)
    outs = {w: evaluate(R, lambda excl, P=(1 - w) * P0 + w * Pg: P) for w in (0, 0.25, 0.4, 0.5, 0.6, 0.75, 1.0)}
    print('  boosted share: ' + ' '.join(f'{w:.2f} {measures(O)["acc"]:.4f}' for w, O in outs.items()) + ' (trade accuracy)')
    pick, parts = {}, []
    for t in sorted(R.t.unique()):
        sc = {w: measures(O[O.t != t])['acc'] for w, O in outs.items()}
        pick[int(t)] = max(sc, key=sc.get)
        parts.append(outs[pick[int(t)]][outs[pick[int(t)]].t == t])
    N = pd.concat(parts).loc[outs[0].index]
    print(f'  nested choice by base season {pick}'); print(fmt_line('nested share', measures(N), boot(N, base)))
    O = res['half page, half boosted']
    print('  by base season, trade accuracy page -> mix:', ' '.join(
        f'{t}: {measures(base[base.t == t])["acc"]:.3f}->{measures(O[O.t == t])["acc"]:.3f}' for t in sorted(R.t.unique())))
    se = lambda D: np.mean((D.r5d - D.a5d) ** 2)
    print('  squared error page -> mix by position:', ' '.join(f'{p} {se(base[base.pos == p]):.1f}->{se(O[O.pos == p]):.1f}' for p in POSL))
    y = R.exp.fillna(99).values <= 1
    print(f'  first two NFL seasons {se(base[y]):.1f}->{se(O[y]):.1f}; veterans {se(base[~y]):.1f}->{se(O[~y]):.1f}')
    for nm, D in [('page', base), ('mix', O)]:
        tier = D.groupby('t').r5d.rank(ascending=False, method='first')
        top = (tier <= 24) | (D.groupby('t').a5d.rank(ascending=False, method='first') <= 24)
        print(f'  {nm}: actual/projected by projected rank a season ' + ' '.join(
            f'{lo + 1}-{hi}: {D.a5d[(tier > lo) & (tier <= hi)].sum() / D.r5d[(tier > lo) & (tier <= hi)].sum():.2f}'
            for lo, hi in [(0, 6), (6, 12), (12, 24), (24, 48), (48, 96), (96, 999)]) + f'; squared error, top 24 by either {se(D[top]):.1f}')
    pd.to_pickle({'base': base, **res}, f'{OUT}/fair_{LG}_blend.pkl')


def run_chrono():
    """Each base season (2017-2022) projected only from outcome seasons finished before it; raw projections compared
    within position (recalibration isn't needed for that), seasons 1-3 ahead."""
    import lightgbm as lgb
    B = base_table()
    B = B.assign(posc=B.pos.map({p: i for i, p in enumerate(POSL)}))
    lvl = B.pos.map(T.LV)
    rows = []
    for t in range(2017, 2023):
        st = pd.concat([B[B.t + h <= t - 1].assign(h=h, yy=lambda z, h=h: z[f'y{h}'].values) for h in H5])
        mdl = lgb.LGBMRegressor(verbose=-1, n_jobs=int(os.environ.get('NJOBS', 2)), random_state=7, **GBM_CFG['g_tw']).fit(
            st[GFEATS], st.yy, categorical_feature=['posc'])
        te_all = B[(B.t == t) & (B.level_sel > lvl - 4) & (B.g + B.g_prev >= 4)]
        for p in POSL:
            lv, te = T.LV[p], te_all[te_all.pos == p]
            fl = np.array([T.flat(x) for _, x in te.iterrows()])
            for h in (1, 2, 3):
                pool = B[(B.pos == p) & (B.t + h <= t - 1)]
                pool = pool.assign(t=pool.t + 2026 - t)          # so marcel_fit and predict keep every row
                mr = T.marcel([T.marcel_fit(pool, h, lv)], te, lv)[:, 0]
                a = np.array([T.predict(pool, h, x) for _, x in te.iterrows()])
                g = np.maximum(0, mdl.predict(te.assign(h=h)[GFEATS]))
                page = a if p == 'RB' else mr
                qb = (lambda v: T.QB_MIX * v + (1 - T.QB_MIX) * fl) if p == 'QB' else (lambda v: v)
                for i, (_, x) in enumerate(te.iterrows()):
                    rows.append(dict(t=t, h=h, pos=p, pid=x.player_id, page=qb(page)[i], boosted=qb(g)[i],
                                     mix=qb(0.5 * page + 0.5 * g)[i], mixM=qb(0.5 * mr + 0.5 * g)[i], act=x[f'a{h}']))
    D = pd.DataFrame(rows)
    print(f'{LG}: chronological replay, base seasons 2017-2022, within position, trade accuracy against the replays\' title odds')
    for h in (1, 2, 3, 'sum'):
        Dh = D[D.h == h] if h != 'sum' else D.groupby(['t', 'pos', 'pid'], as_index=False)[['page', 'boosted', 'mix', 'mixM', 'act']].sum()
        acc = {}
        for col in ('page', 'boosted', 'mix', 'mixM'):
            st_ = [season_stats(g[col].values, g.act.values) for _, g in Dh.groupby(['t', 'pos'])]
            acc[col] = sum(a for a, _ in st_) / sum(b for _, b in st_)
        wins = np.mean([season_stats(g.mix.values, g.act.values)[0] / season_stats(g.mix.values, g.act.values)[1]
                        > season_stats(g.page.values, g.act.values)[0] / season_stats(g.page.values, g.act.values)[1]
                        for _, g in Dh.groupby(['t', 'pos'])])
        print(f'  seasons ahead {h}: ' + ' '.join(f'{k} {v:.4f}' for k, v in acc.items()) + f' | mix ahead of the page in {wins:.0%} of season-position groups')


def run_now(stamp='2026-11-30'):
    """Today's five-season title odds (2027-31, discounted) under the page and the mix, each through its own chain
    fitted on the held-out rows; saved dated, to check against what happens."""
    import lightgbm as lgb
    R = load()
    B = base_table(); B = B.assign(posc=B.pos.map({p: i for i, p in enumerate(POSL)}))
    now = add_features(T.B[T.B.t == 2026].copy())
    now = now.assign(posc=now.pos.map({p: i for i, p in enumerate(POSL)}))
    comps_all = {p: T.B[(T.B.pos == p) & (T.B.t <= 2024) & (T.B.t >= 2013)] for p in T.LV}
    fits = {p: [T.marcel_fit(comps_all[p], h, T.LV[p]) for h in H5] for p in T.LV}
    Pa, Pm, Fl = np.zeros((len(now), 5)), np.zeros((len(now), 5)), np.zeros(len(now))
    for i, (ix, x) in enumerate(now.iterrows()):
        Pm[i] = T.marcel(fits[x.pos], now.loc[[ix]], T.LV[x.pos])[0]
        Pa[i] = [T.predict(comps_all[x.pos], h, x) for h in H5] if x.pos == 'RB' else Pm[i]
        Fl[i] = T.flat(x)
    st = stacked(B, 'y')
    mdl = lgb.LGBMRegressor(verbose=-1, n_jobs=int(os.environ.get('NJOBS', 2)), random_state=7, **GBM_CFG['g_tw']).fit(
        st[GFEATS], st.yy, categorical_feature=['posc'])
    Pg = np.column_stack([np.maximum(0, mdl.predict(now.assign(h=h)[GFEATS])) for h in H5])
    out = now[['player_id', 'name', 'pos', 'age', 'exp', 'pick', 'g', 'level_raw']].copy()
    out['age'] = out.age + 0.25
    qb = (now.pos == 'QB').values[:, None]
    for nm, P, Ptr in [('page', Pa, method_P(R, INC)), ('boosted', Pg, method_P(R, 'g_tw')),
                       ('mix', 0.5 * Pa + 0.5 * Pg, 0.5 * method_P(R, INC) + 0.5 * method_P(R, 'g_tw')),
                       ('mix_marcel_rb', 0.5 * Pm + 0.5 * Pg, 0.5 * method_P(R, 'Mr') + 0.5 * method_P(R, 'g_tw'))]:
        P = np.where(qb, T.QB_MIX * P + (1 - T.QB_MIX) * Fl[:, None], P)
        tr = R.assign(**{f'p{h}': Ptr[:, h - 1] for h in H5})
        q = tr.pos.eq('QB').values
        for h in H5:
            tr[f'p{h}'] = np.where(q, T.QB_MIX * tr[f'p{h}'] + (1 - T.QB_MIX) * tr[f'F{h}'], tr[f'p{h}'])
        rr = chain_apply(tr, now.assign(**{f'p{h}': P[:, h - 1] for h in H5}), chain_fit(tr))
        for h in H5:
            out[f'{nm}_{2026 + h}'] = rr[:, h - 1].round(3)
        out[nm] = (rr @ DISC).round(2)
    out = out.sort_values('mix', ascending=False)
    path = os.path.join(HERE, f'fair_now_{LG}_{stamp}.csv')
    out.to_csv(path, index=False)
    print(f'{LG}: wrote {os.path.basename(path)}')
    print(out.head(30)[['name', 'pos', 'age', 'page', 'mix', 'mix_marcel_rb', 'boosted']].to_string(index=False))


def run_unit():
    """Is a season's measured title odds closer to the straight line or the big-season curve (actual seasons)?"""
    r = pd.read_csv(os.path.join(HERE, f'replay_title_odds_{LG}.csv'))
    y = r.d_title.values * 100
    line = T.K * np.maximum(0, r.pts.values - r.pos.map(T.LV).values * r.g.values)
    cur = curve.title_odds(r.pts.values, r.g.values, r.pos.values, LG)
    for nm, x in [('line', line), ('curve', cur)]:
        b = (x * y).sum() / (x * x).sum()
        print(f'{LG} {nm}: best scale {b:.3f}, R2 {1 - ((y - b * x) ** 2).sum() / ((y - y.mean()) ** 2).sum():.3f}, rank {spearmanr(x, y)[0]:.3f}')
    c = pd.cut(line, [0, 0.5, 2, 5, 10, 15, 25, 99])
    print('  measured over line by size of season:', (pd.Series(y).groupby(c, observed=True).sum() / pd.Series(line).groupby(c, observed=True).sum()).round(2).to_dict())


if __name__ == '__main__':
    {'build': level1, 'gbm': lambda: gbm([a for a in sys.argv[3:] if not a.startswith('--')] or list(VARIANTS)),
     'eval': run_eval, 'blend': run_blend, 'chrono': run_chrono, 'now': run_now, 'unit': run_unit}[STAGE]()
