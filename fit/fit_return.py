"""Players back from a miss with no injury tag, by the role Sleeper's projection for the game gives them (Dec 14, 2026).
Writes params['return_role'] into maxpf/params.json (or the file named third).

In season, a player on an NFL team with no injury tag who missed his team's last games gets his chance of playing the
next one from a table by position, tier, games missed and whether he had played that season (model.back_game,
fit/fit_params.py, Dec 13). The table pools starters back from an injury with backups who were kept inactive. Week 14 of
2026 showed the cost: Brenton Strange (tier 0, missed week 13, off the injury report, Sleeper projecting 4 catches)
got 69%, and one Super Dynasty playoff spot turned on his Monday night.

Sleeper's projection for the game tells the two apart. Rows: fit/cleared_rows.csv.gz, written by fit/fit_params.py
(every team game of a rosterable player on a team and not on the injury report, before the final NFL week), 2020-2025
(Sleeper's projections), back from 1+ team games missed. Bands of half-PPR points as the deep-bench roles use (0.5, 1.5,
3, 4.5; fit/fit_role.py). Over 4.5, backs, receivers and tight ends played 97.5% (421 rows; the table said 67%); bands
1-3 74% (the table 51%); a QB Sleeper projects for 20+ throws 100% (85; the table 34%). With no projection (band 0)
12% played (the table 25%), but Sleeper's projections here are the last before each game, and the app usually runs
earlier in the week (the hub on Tuesdays), when a player still to be cleared may have none yet: band 0 keeps the table.

Held out by season (each season's rates fitted on the other five; the table itself was fitted on all of them, so the
comparison flatters it): Brier 0.172 -> 0.130, better in 6 of 6 seasons. Band 0 kept on the table leaves those rows
too high (25% against 12%), so over all rows back from a miss games run 0.09 high where the table's errors cancelled;
band 0 at its own rate too: Brier 0.112 (6 of 6) and no bias, not used (above).

usage: python3 -I fit/fit_return.py <nflverse_data_dir> <dir with sleeper_projections.csv.gz and sleeper_players.csv.gz>
       [params.json]
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, os.pardir))
from maxpf import model, usage

DATA, SDIR = sys.argv[1], sys.argv[2]
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, os.pardir, 'maxpf', 'params.json')
FIRST, LAST = 2020, 2025
HALF = {'pass_yd': 0.04, 'pass_td': 4, 'pass_int': -2, 'pass_2pt': 2, 'rush_yd': 0.1, 'rush_td': 6, 'rush_2pt': 2,
        'rec': 0.5, 'rec_yd': 0.1, 'rec_td': 6, 'rec_2pt': 2, 'fum_lost': -2}
CUTS = [0.5, 1.5, 3.0, 4.5]          # as the deep-bench roles (fit/fit_role.py)
QB_START = 20                        # projected throws that mark the starter (fit/fit_role.py)
SKILL = ('RB', 'WR', 'TE')

# ---- Sleeper's projection for each game, matched to nflverse ids, in half-PPR
nf = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'display_name', 'last_name', 'birth_date', 'position', 'espn_id', 'draft_pick']]
nf['espn_id'] = [str(int(v)) if pd.notna(v) else '' for v in pd.to_numeric(nf.espn_id, errors='coerce')]
nf = nf.astype(str).replace({'None': '', 'nan': '', 'NaT': ''})
match = usage.Matcher(nf)
sp = pd.read_csv(f'{SDIR}/sleeper_players.csv.gz', dtype=str).fillna('')
gsis = {r.player_id: match(r.player_id, r._asdict()) for r in sp.itertuples()}
pr = pd.read_csv(f'{SDIR}/sleeper_projections.csv.gz', dtype={'player_id': str}, low_memory=False)
pr = pr[pr.position.isin(('QB',) + SKILL) & pr.season.between(FIRST, LAST)].copy()
pr['gsis'] = pr.player_id.map(gsis)
pr = pr.dropna(subset=['gsis'])
pr['sproj'] = sum(pd.to_numeric(pr[k], errors='coerce').fillna(0) * v for k, v in HALF.items())
pr['satt'] = pd.to_numeric(pr.pass_att, errors='coerce').fillna(0)
sproj = pr.groupby(['gsis', 'season', 'week']).sproj.max().to_dict()
satt = pr.groupby(['gsis', 'season', 'week']).satt.max().to_dict()

# ---- untagged players on a team back from a run of misses, as model.back_game sees them
W = pd.read_csv(os.path.join(HERE, 'cleared_rows.csv.gz'))
R = W[W.season.between(FIRST, LAST) & W.run.notna() & (W.run > 0)].copy()
R['run'] = R.run.astype(int)
R['ever'] = R.ever.astype(bool)
R['play'] = R.play.astype(float)
key = list(zip(R.pid, R.season, R.week))
R['has'] = [k in sproj for k in key]
R['band'] = np.digitize([sproj.get(k, 0.0) for k in key], CUTS, right=True)
R['qs'] = (R.position == 'QB').values & (np.array([satt.get(k, 0.0) for k in key]) >= QB_START)
R['now'] = [model.back_game(q, t, r, ever=e) for q, t, r, e in zip(R.position, R.tier, R.run, R.ever)]
skill = R.position.isin(SKILL).values
print(f'{len(R)} untagged team games after 1+ missed, {FIRST}-{LAST}; Sleeper projection found for {R.has.mean():.0%}')
print('\nShare who played, by position and Sleeper band (n), against back_game now:')
for q, g in R.groupby('position'):
    print(f'  {q}: ' + '  '.join(f'b{b} {x.play.mean():.2f} ({len(x)}) vs {x.now.mean():.2f}' for b, x in g.groupby('band')))
print('Backs, receivers and tight ends by band and games missed (1, 2, 3+):')
for b, g in R[skill].groupby('band'):
    print(f'  band {b}: ' + '  '.join(f'run {k} {x.play.mean():.2f} ({len(x)})' for k, x in g.groupby(g.run.clip(upper=3))))
print('  ... and by tier: ' + ' | '.join(f'b{b} ' + ' '.join(f't{t} {x.play.mean():.2f} ({len(x)})' for t, x in g.groupby('tier'))
                                         for b, g in R[skill].groupby('band')))
for st, g in R[R.position == 'QB'].groupby('qs'):
    print(f'QBs {"projected 20+ throws" if st else "otherwise"}: played {g.play.mean():.2f} (n={len(g)}), back_game {g.now.mean():.2f}')


def fit(tr, by_pos=False, band0=False):
    """{(position or '*', band): rate} for backs, receivers and tight ends (bands 1-4; 0 too if band0) and ('QB', 's')
    for QBs projected to start; half a game's worth each way keeps rates off 0 and 1."""
    out = {}
    s = tr[tr.position.isin(SKILL)]
    for k, g in s.groupby(['position', 'band'] if by_pos else ['band']):
        k = k if by_pos else ('*', k[0] if isinstance(k, tuple) else k)
        if k[1] or band0:
            out[k] = (g.play.sum() + 0.5) / (len(g) + 1)
    q = tr[tr.qs]
    out[('QB', 's')] = (q.play.sum() + 0.5) / (len(q) + 1)
    return out


def predict(df, rates, by_pos=False):
    p = df.now.to_numpy().copy()
    for i, r in enumerate(df.itertuples()):
        k = ('QB', 's') if r.qs else (r.position if by_pos else '*', r.band) if r.position in SKILL else None
        if k in rates:
            p[i] = rates[k]
    return p


ARMS = {'used: bands 1-4, positions pooled': (False, False), 'bands 1-4 by position': (True, False),
        'bands 0-4, positions pooled': (False, True)}
y = R.play.to_numpy()
ll = lambda p: -(y * np.log(np.clip(p, 1e-3, 1 - 1e-3)) + (1 - y) * np.log(np.clip(1 - p, 1e-3, 1)))
b0, l0 = (R.now.to_numpy() - y) ** 2, ll(R.now.to_numpy())
print(f'\nHeld out by season: back_game now Brier {b0.mean():.4f}, log loss {l0.mean():.4f}, bias {(R.now - y).mean():+.3f} '
      '(predicted minus played: above 0, too many games)')
for name, (by_pos, band0) in ARMS.items():
    p = np.zeros(len(R))
    for S in range(FIRST, LAST + 1):
        m = (R.season == S).to_numpy()
        p[m] = predict(R[m], fit(R[~m], by_pos, band0), by_pos)
    b = (p - y) ** 2
    per = pd.Series(b - b0).groupby(R.season.to_numpy()).mean()
    print(f'  {name:34s} Brier {b.mean():.4f} ({per.mean():+.4f} +- {2 * per.std() / np.sqrt(len(per)):.4f}, better in '
          f'{(per < 0).sum()} of {len(per)} seasons), log loss {ll(p).mean():.4f}, bias {(p - y).mean():+.3f}')
    for lab, m in (('QBs projected 20+ throws', R.qs.to_numpy()), ('RB/WR/TE over 4.5', skill & (R.band == 4).to_numpy()),
                   ('RB/WR/TE 0.5-4.5', skill & R.band.between(1, 3).to_numpy()), ('no projection (band 0)', (R.band == 0).to_numpy())):
        print(f'      {lab:26s} n={m.sum():4d}  played {y[m].mean():.3f}  now {R.now.to_numpy()[m].mean():.3f}  this {p[m].mean():.3f}'
              f'  Brier {b0[m].mean():.4f} -> {b[m].mean():.4f}')

rates = fit(R)
P = json.load(open(OUT))
P['return_role'] = {'pos': list(SKILL), 'cuts': CUTS, 'p_back': [None] + [round(float(rates[('*', b)]), 4) for b in range(1, len(CUTS) + 1)],
                    'qb_start_att': QB_START, 'qb_starter': round(float(rates[('QB', 's')]), 4)}
json.dump(P, open(OUT, 'w'), indent=1)
print('\nwrote return_role to', OUT, P['return_role'])
