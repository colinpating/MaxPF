"""Fit the player model on past NFL seasons and write maxpf/params.json. Every number it prints is from seasons held
out one at a time unless it says otherwise.

usage: python3 -I fit/fit_params.py <nflverse_data_dir> <out_json>

Pieces (all scale-free, so they carry over to any league's scoring):
  preseason   level = base * age factor (see levels.py), by position
  rookie      a rookie's level as a share of the position's pool average (drafted in rounds 1-3)
  uncertainty how far a player's true level can sit from the projection, as a share of it
  inseason    this season's points per game blended with the preseason level, which counts as K1 games
  noise       how single games scatter around a player's level (quantiles of points / level), by position and tier
  availability the chance of missing the next game after playing, of staying out after missing, and of playing
               given the injury report
"""
import json, sys, os
import numpy as np
import pandas as pd
from scipy.optimize import least_squares, minimize_scalar

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from history import weekly, seasons, pool_means, team_games, injuries, POS, POOL_N, MIN_G
import levels as L

DATA, OUT = sys.argv[1], sys.argv[2]
FIRST, LAST = 2012, 2025            # inputs from 2012; targets 2015-2025
REG_WEEKS = 14                      # fantasy regular season
NQ = 201
TIERS = [0.8, 1.2]                  # level / pool average: below 0.8, 0.8-1.2, above 1.2

d = weekly(DATA, FIRST, LAST)
s = seasons(d)
pm = pool_means(s)
P = {}


def r2(y, p):
    y, p = np.asarray(y), np.asarray(p)
    return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()


# ---------------------------------------------------------------- preseason level
X = pd.concat([L.design(s, pm, S) for S in range(2015, LAST + 1)], ignore_index=True)
X = X[X.position.isin(POS)].reset_index(drop=True)
X['pred'] = np.nan
pre = {}
THETA = {}
rows = []
for pos in POS:
    Xp = X[X.position == pos]
    use_age = True
    for S in sorted(Xp.season.unique()):
        te = Xp.index[Xp.season == S]
        th = L.fit(Xp[Xp.season != S], pos, use_age)
        X.loc[te, 'pred'] = L.predict(X.loc[te], th, pos, use_age)
    th = L.fit(Xp, pos, use_age)
    THETA[pos] = th
    dd, K0, m, table = L.describe(th, pos)
    pre[pos] = {'d': round(float(dd), 4), 'K0': round(float(K0), 3), 'm': round(float(m), 4),
                'age_center': L.AGE_C, 'age_knots': L.KNOTS[pos], 'age_coef': [round(float(c), 5) for c in th[3:]],
                'age_factor_vs_26': table}
    E = X[(X.position == pos) & X.y.notna() & (X.gy >= MIN_G)]
    last = np.where(E.g1 >= MIN_G, E.p1, E.p2)
    rows.append({'pos': pos, 'n': len(E), 'R2 last season': round(r2(E.y, last), 3), 'R2 model': round(r2(E.y, E.pred), 3),
                 'typical miss': round(float(np.sqrt(((E.y - E.pred) ** 2).mean())), 2), 'd': round(dd, 2), 'K0': round(K0, 1), 'm': round(m, 2)})
print('Preseason level, held-out seasons 2015-2025 (players with 4+ games in the target season)')
print(pd.DataFrame(rows).to_string(index=False))
P['preseason'] = pre

# ---------------------------------------------------------------- weekly scatter around a player's level
w = d.merge(s[['player_id', 'season', 'g']], on=['player_id', 'season'])
w = w[w.g >= 8].copy()
grp = w.groupby(['player_id', 'season'])
tot, n = grp.pts.transform('sum'), grp.pts.transform('size')
w['loo'] = (tot - w.pts) / (n - 1)                                   # level from his other games that season
w['lvl'] = tot / n
w = w[w.loo > 0.5]
w['M'] = [pm.get((a, b), np.nan) for a, b in zip(w.season, w.position)]
w['tier'] = np.digitize(w.lvl / w.M, TIERS)
shrink = np.sqrt((n.loc[w.index] - 1) / n.loc[w.index])             # the other games' mean is itself noisy
w['eps'] = np.maximum(1 + (w.pts / w.loo - 1) * shrink, 0)
noise, cv = {}, {}
qs = np.linspace(0, 1, NQ)
print('\nWeekly scatter (points / level) by position and tier: share of near-zero games, 90th percentile, sd')
for pos in POS:
    noise[pos] = {'tiers': TIERS, 'q': []}
    x = w[w.position == pos]
    cv[pos] = []
    line = []
    for t in range(len(TIERS) + 1):
        e = x[x.tier == t].eps.values
        cv[pos].append(round(float(e.std() / e.mean()), 4))
        q = np.quantile(e, qs) / e.mean()                          # level = expected points when he plays
        noise[pos]['q'].append([round(float(v), 4) for v in q])
        line.append(f'tier {t}: n={len(e)} zero {np.mean(e < 0.1):.0%} p90 {np.quantile(e, .9):.2f} sd {e.std():.2f} mean {e.mean():.2f}')
    print(' ', pos, ' | '.join(line))
P['noise'] = noise
P['weekly_cv'] = cv                  # sd of points / level, per tier

# ---------------------------------------------------------------- uncertainty of the preseason level
E = X[X.y.notna() & (X.gy >= MIN_G)].copy()
E['rel'] = E.y / E.pred - 1
E['M1'] = [pm.get((a - 1, b), np.nan) for a, b in zip(E.season, E.position)]
E['tier'] = np.digitize(E.pred / E.M1, TIERS)
E['wcv'] = [cv[a][t] for a, t in zip(E.position, E.tier)]
unc, implied = {}, {}
print('\nPreseason uncertainty: sd of (actual / projected - 1), and the part that is true-level uncertainty')
for pos in POS:
    e = E[E.position == pos]
    tot_var = e.rel.var()
    sampling = (e.wcv ** 2 / e.gy).mean()                     # each player's own tier
    unc[pos] = round(float(np.sqrt(max(tot_var - sampling, 0.01))), 4)
    implied[pos] = float((e.wcv ** 2).mean() / unc[pos] ** 2)
    print(f'  {pos}: total {np.sqrt(tot_var):.2f}, from game-to-game noise {np.sqrt(sampling):.2f}, true level {unc[pos]:.2f}')
P['level_rel_sd'] = unc

# ---------------------------------------------------------------- rookies
rk = s[(s.season == s.rookie) & s.season.between(2013, LAST) & (s.draft_round <= 3) & (s.g >= 1)].copy()
rk['M'] = [pm.get((a - 1, b), np.nan) for a, b in zip(rk.season, rk.position)]
rk['ratio'] = rk.ppg / rk.M
rook = {}
print('\nRookie level (rounds 1-3) as a share of the pool average: mean, sd, n')
for pos in POS:
    r = rk[rk.position == pos].ratio
    rook[pos] = {'ratio': round(float(r.mean()), 4), 'rel_sd': round(float(r.std() / r.mean()), 4)}
    print(f'  {pos}: {r.mean():.2f}, sd {r.std():.2f}, n {len(r)}')
P['rookie'] = rook

# ---------------------------------------------------------------- in-season update
pre_lvl = X[['player_id', 'season', 'position', 'pred']].dropna()
ins_rows = []
for k in range(1, REG_WEEKS):
    a = d[d.week <= k]
    g = a.groupby(['player_id', 'season']).agg(c=('pts', 'mean'), n=('pts', 'size')).reset_index()
    t = d[(d.week > k) & (d.week <= REG_WEEKS)].groupby(['player_id', 'season']).agg(y=('pts', 'mean'), ny=('pts', 'size')).reset_index()
    z = pre_lvl.merge(g, on=['player_id', 'season'], how='left').merge(t, on=['player_id', 'season'])
    z = z[z.ny >= 2].fillna({'c': 0.0, 'n': 0})
    z['k'] = k
    ins_rows.append(z)
Z = pd.concat(ins_rows, ignore_index=True)
ins = {}
print('\nIn-season: preseason level counts as K1 games against this season\'s points per game (target: rest of the '
      'season to week 14). R2 by week: preseason only / this season only / blend')
for pos in POS:
    z = Z[Z.position == pos]
    def loss(K1):
        lv = (z.n * z.c + K1 * z.pred) / (z.n + K1)
        return ((z.y - lv) ** 2).mean()
    K1 = minimize_scalar(loss, bounds=(0.5, 40), method='bounded').x
    # stability: fit K1 on early / late cutoffs separately
    Ke = minimize_scalar(lambda K: (((zz := z[z.k <= 6]).y - (zz.n * zz.c + K * zz.pred) / (zz.n + K)) ** 2).mean(), bounds=(.5, 40), method='bounded').x
    Kl = minimize_scalar(lambda K: (((zz := z[z.k > 6]).y - (zz.n * zz.c + K * zz.pred) / (zz.n + K)) ** 2).mean(), bounds=(.5, 40), method='bounded').x
    ins[pos] = {'K1': round(float(K1), 3)}
    line = []
    for k in (3, 6, 9, 11):
        zk = z[(z.k == k) & (z.n >= 1)]
        lv = (zk.n * zk.c + K1 * zk.pred) / (zk.n + K1)
        line.append(f'wk{k}: {r2(zk.y, zk.pred):.2f}/{r2(zk.y, zk.c):.2f}/{r2(zk.y, lv):.2f}')
    print(f'  {pos}: K1 {K1:.1f} games (weeks 1-6: {Ke:.1f}, 7-13: {Kl:.1f}; implied by noise/uncertainty {implied[pos]:.1f})  ' + '  '.join(line))
P['inseason'] = ins

# ---------------------------------------------------------------- availability
# Players a deep dynasty league would roster (top N by preseason level, not just the starter-level pool), with the
# tier of their preseason level, so deep-bench players get their own (lower) chances of playing.
tg = team_games(DATA, FIRST, LAST)
meta = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'last_season', 'birth_date']].drop_duplicates('gsis_id').set_index('gsis_id')
cands = []
for S in range(2015, LAST + 1):
    prev = {j: s[s.season == S - j].set_index('player_id') for j in (1, 2, 3)}
    ids = set().union(*[set(prev[j].index) for j in (1, 2, 3)])
    rows_ = []
    for pid in ids:
        r = {'player_id': pid, 'season': S}
        for j in (1, 2, 3):
            if pid in prev[j].index:
                x = prev[j].loc[pid]
                r[f'p{j}'], r[f'g{j}'] = float(x.ppg), float(min(x.g, 17))
                r.setdefault('position', x.position)
                if pd.isna(r.get('age', np.nan)) and pd.notna(x.age):
                    r['age'] = float(x.age) + j
            else:
                r[f'p{j}'], r[f'g{j}'] = 0.0, 0.0
        rows_.append(r)
    c = pd.DataFrame(rows_)
    c = c[c.position.isin(POS)]
    c['M'] = [pm.get((S - 1, q), np.nan) for q in c.position]
    c['lvl'] = np.nan
    for pos in POS:
        mk = c.position == pos
        c.loc[mk, 'lvl'] = L.predict(c[mk].assign(age=c[mk].age.fillna(27.0)), THETA[pos], pos, True)
    c['tier'] = np.digitize(c.lvl / c.M, TIERS)
    cands.append(c)
C = pd.concat(cands, ignore_index=True)
C = C.join(meta, on='player_id')
# keep players a deep dynasty league would roster (12 teams x ~26 spots): top N by preseason level at each position
ROSTERABLE = {'QB': 48, 'RB': 108, 'WR': 120, 'TE': 48}
C['rk'] = C.groupby(['season', 'position']).lvl.rank(ascending=False, method='first')
C = C[C.rk <= C.position.map(ROSTERABLE)].reset_index(drop=True)
played = set(map(tuple, d[['player_id', 'season', 'week']].values))
team_of = d.groupby(['player_id', 'season']).team.agg(lambda x: x.mode().iat[0]).to_dict()
first_wk = d.groupby(['player_id', 'season']).week.min().to_dict()
games_in = d.groupby(['player_id', 'season']).size().to_dict()
tier_of = {(a, b): t for a, b, t in zip(C.player_id, C.season, C.tier)}
pos_of = dict(zip(zip(C.player_id, C.season), C.position))
trans = {(pos, t): {'pp': 0, 'pm': 0, 'out': np.zeros((6, 2))} for pos in POS for t in range(3)}
for (pid, y), fw in first_wk.items():
    key = (pid, y)
    if key not in tier_of or y > LAST:
        continue
    tr = trans[(pos_of[key], tier_of[key])]
    weeks = [x for x in tg.get((y, team_of[key]), []) if x >= fw]
    seq = [(pid, y, x) in played for x in weeks]
    run = 0                                                       # misses in a row, ending at game i
    for i in range(len(seq) - 1):
        run = 0 if seq[i] else run + 1
        if seq[i]:
            tr['pp' if seq[i + 1] else 'pm'] += 1
        else:
            tr['out'][min(run, 5), 1 if seq[i + 1] else 0] += 1   # col 0: still out, col 1: back
avail = {}
print('\nAvailability by tier (0 = below 80% of the pool average, 1 = 80-120%, 2 = above): chance of missing the next '
      'game after playing; chance of still being out after 1, 2, 3, 4, 5+ missed games')
for pos in POS:
    avail[pos] = []
    for t in range(3):
        tr = trans[(pos, t)]
        h = tr['pm'] / (tr['pm'] + tr['pp'])
        out = tr['out']
        stay = [(out[j, 0] / out[j].sum()) if out[j].sum() > 30 else None for j in range(1, 6)]
        for j in range(len(stay)):
            if stay[j] is None:
                stay[j] = stay[j - 1] if j else 0.6
        avail[pos].append({'miss_after_play': round(float(h), 4), 'stay_out': [round(float(v), 4) for v in stay]})
        share = 1 / (1 + h / (1 - np.mean(stay[:2])))
        print(f'  {pos} tier {t}: miss next {h:.1%}; still out {", ".join(f"{v:.0%}" for v in stay)}; long-run share ~{share:.0%} '
              f'(n={tr["pp"] + tr["pm"]})')

# whole season lost: no games at all, though not retired (still in the league later)
C['age_band'] = pd.cut(C.age.fillna(27) + 0, [0, 25.5, 29.5, 99], labels=['<=25', '26-29', '30+'])
C['zero'] = [(games_in.get((a, b), 0) == 0) for a, b in zip(C.player_id, C.season)]
alive = C[C.last_season.fillna(0) >= C.season]
season_out = {}
print('\nNo games all season (not retired), by tier and age:')
for pos in POS:
    x = alive[alive.position == pos]
    tab = x.pivot_table(index='tier', columns='age_band', values='zero', aggfunc='mean', observed=False)
    season_out[pos] = {str(t): {str(a): round(float(tab.loc[t, a]), 4) if t in tab.index and pd.notna(tab.loc[t, a]) else 0.1
                                for a in tab.columns} for t in range(3)}
    print(' ', pos, '  '.join(f'tier {t}: ' + ', '.join(f'{a} {season_out[pos][str(t)][str(a)]:.0%}' for a in tab.columns) for t in range(3)))

inj = injuries(DATA, 2012, LAST)
inj = inj[[(a, b) in tier_of for a, b in zip(inj.gsis_id, inj.season)]]
inj['played'] = [(a, b, c) in played for a, b, c in zip(inj.gsis_id, inj.season, inj.week)]
st = inj.groupby('report_status').played.agg(['mean', 'size'])
listed = set(map(tuple, inj[['gsis_id', 'season', 'week']].values))
ok = np.zeros((3, 2))
for (pid, y), fw in first_wk.items():                              # games he was healthy enough not to be listed
    if (pid, y) not in tier_of or y > LAST:
        continue
    t = tier_of[(pid, y)]
    for x in tg.get((y, team_of[(pid, y)]), []):
        if x > fw and (pid, y, x) not in listed and ((pid, y, x - 1) in played or (pid, y, x - 2) in played):
            ok[t, 0] += 1; ok[t, 1] += (pid, y, x) in played
print('\nChance of playing given the injury report:')
print(st.round(3).to_string())
print('not listed (and played one of the last two games), by tier:', ', '.join(f'{ok[t, 1] / ok[t, 0]:.3f} (n={int(ok[t, 0])})' for t in range(3)))
P['status_play'] = {k: round(float(v), 4) for k, v in st['mean'].items() if k in ('Questionable', 'Doubtful', 'Out')}
P['status_play']['healthy'] = [round(float(ok[t, 1] / ok[t, 0]), 4) for t in range(3)]
P['availability'] = avail
P['season_out'] = season_out

P['pool_n'] = POOL_N
P['tier_cuts'] = TIERS
P['reg_weeks'] = REG_WEEKS
P['fitted'] = {'inputs_from': FIRST, 'targets': f'2015-{LAST}', 'scoring': 'half-PPR (scale-free parameters)'}
json.dump(P, open(OUT, 'w'), indent=1)
print('\nwrote', OUT)
