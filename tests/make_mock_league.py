"""Build a mock Sleeper league from real NFL data, saved as the JSON files the Sleeper client would fetch: a 12-team
superflex TE-premium league in 2026 after week 11, rosters drafted from preseason levels, real weekly points.

usage: python3 -I tests/make_mock_league.py <nflverse_data_dir> <out_dir> [kdef]
  kdef: also a 1QB league with K and DEF slots (synthetic K/DEF points)
"""
import json, os, sys
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
sys.path.insert(0, ROOT)
from maxpf import model
from maxpf.lineup import parse_slots, count_vectors, best_and_started

DATA, OUT = sys.argv[1], sys.argv[2]
KDEF = len(sys.argv) > 3 and sys.argv[3] == 'kdef'
S, LAST, LID = 2026, 11, 'mock_kdef' if KDEF else 'mock_sf'
POS = ['QB', 'RB', 'WR', 'TE']
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(3)
SCORING = {'pass_yd': 0.04, 'pass_td': 4, 'pass_int': -2, 'pass_2pt': 2, 'rush_yd': 0.1, 'rush_td': 6, 'rush_2pt': 2,
           'rec': 0.5, 'rec_yd': 0.1, 'rec_td': 6, 'rec_2pt': 2, 'fum_lost': -2, 'bonus_rec_te': 0.0 if KDEF else 0.75}
RP = (['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX', 'K', 'DEF'] if KDEF else
      ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX', 'FLEX', 'SUPER_FLEX']) + ['BN'] * 15 + ['TAXI'] * 3


def save(path, obj):
    with open(os.path.join(OUT, path.strip('/').replace('/', '_') + '.json'), 'w') as f:
        json.dump(obj, f)


def stat_line(r):
    fl = sum(float(getattr(r, k, 0) or 0) for k in ('rushing_fumbles_lost', 'receiving_fumbles_lost', 'sack_fumbles_lost'))
    x = {'gp': 1.0, 'pass_yd': r.passing_yards, 'pass_td': r.passing_tds, 'pass_int': r.passing_interceptions,
         'pass_2pt': r.passing_2pt_conversions, 'rush_yd': r.rushing_yards, 'rush_td': r.rushing_tds,
         'rush_2pt': r.rushing_2pt_conversions, 'rec': r.receptions, 'rec_yd': r.receiving_yards, 'rec_td': r.receiving_tds,
         'rec_2pt': r.receiving_2pt_conversions, 'fum_lost': fl}
    if r.position == 'TE':
        x['bonus_rec_te'] = r.receptions
    return {k: float(v or 0) for k, v in x.items()}


def pts(x):
    return sum(float(x.get(k, 0)) * v for k, v in SCORING.items())


frames = {y: pd.read_parquet(f'{DATA}/stats_player_week_{y}.parquet') for y in (2023, 2024, 2025, 2026)}
for y, f in frames.items():
    frames[y] = f[(f.season_type == 'REG') & f.position.isin(POS)].fillna(0)
meta = pd.read_parquet(f'{DATA}/players.parquet').drop_duplicates('gsis_id').set_index('gsis_id')

# season totals 2023-2025 and weekly 2026
for y in (2023, 2024, 2025):
    tot = {}
    for r in frames[y].itertuples():
        x = stat_line(r)
        t = tot.setdefault(r.player_id, {})
        for k, v in x.items():
            t[k] = t.get(k, 0.0) + v
    save(f'stats/nfl/regular/{y}', tot)
wk = {}
for w in range(1, LAST + 1):
    g = frames[S][frames[S].week == w]
    wk[w] = {r.player_id: stat_line(r) for r in g.itertuples()}
    save(f'stats/nfl/regular/{S}/{w}', wk[w])

# players: anyone seen 2023-2026; team = latest
db, latest = {}, {}
for y in (2023, 2024, 2025, 2026):
    for r in frames[y].itertuples():
        latest[r.player_id] = (r.team, r.position, r.player_display_name)
for pid, (team, pos, name) in latest.items():
    m = meta.loc[pid] if pid in meta.index else None
    bd = str(m.birth_date)[:10] if m is not None and pd.notna(m.birth_date) else None
    rook = int(m.rookie_season) if m is not None and pd.notna(m.rookie_season) else 2020
    db[pid] = {'player_id': pid, 'full_name': name, 'position': pos, 'team': {'LA': 'LAR'}.get(team, team), 'birth_date': bd,
               'years_exp': S - rook, 'injury_status': None}
# a few injury tags on players who missed week 11
missed = [p for p in db if p in set(frames[S][frames[S].week == 10].player_id) and p not in wk[LAST]]
for p in missed[:15]:
    db[p]['injury_status'] = 'Out'
for p in missed[15:30]:
    db[p]['injury_status'] = 'Questionable'
teams_nfl = sorted({v['team'] for v in db.values() if v['team']})
if KDEF:
    for t in teams_nfl:
        db[t] = {'player_id': t, 'position': 'DEF', 'team': t, 'full_name': f'{t} DEF'}
    for i, t in enumerate(teams_nfl):
        db[f'K{i}'] = {'player_id': f'K{i}', 'position': 'K', 'team': t, 'full_name': f'Kicker {t}', 'years_exp': 5}
save('players/nfl', db)

# draft from preseason levels
hist_tot = {y: json.load(open(os.path.join(OUT, f'stats_nfl_regular_{y}.json'))) for y in (2023, 2024, 2025)}
M = {}
for pos in POS:
    v = sorted([pts(x) / x['gp'] for pid, x in hist_tot[2025].items() if db.get(pid, {}).get('position') == pos and x['gp'] >= 4], reverse=True)
    M[pos] = float(np.mean(v[:model.params()['pool_n'][pos]]))
rows = []
for pid, p in db.items():
    if p['position'] not in POS:
        continue
    hist = [((pts(hist_tot[y][pid]) / hist_tot[y][pid]['gp']), hist_tot[y][pid]['gp']) if pid in hist_tot[y] else (0.0, 0.0) for y in (2025, 2024, 2023)]
    if all(g == 0 for _, g in hist) and p['years_exp'] != 0:
        continue
    bd = p['birth_date']
    age = (pd.Timestamp(f'{S}-09-01') - pd.Timestamp(bd)).days / 365.25 if bd else 27.0
    lvl, _ = model.preseason_level(p['position'], hist, age, M[p['position']], p['years_exp'])
    rows.append((pid, p['position'], lvl))
P = pd.DataFrame(rows, columns=['pid', 'pos', 'lvl'])
repl = {'QB': 18, 'RB': 36, 'WR': 42, 'TE': 14}
P['value'] = P.lvl - P.pos.map({q: P[P.pos == q].lvl.nlargest(n).min() for q, n in repl.items()})
P = P.sort_values('value', ascending=False).reset_index(drop=True)
caps = {'QB': 3 if KDEF else 4, 'RB': 9, 'WR': 10, 'TE': 4}
own = {t: [] for t in range(12)}
cnt = {t: {q: 0 for q in POS} for t in range(12)}
avail = list(P.index)
for r in range(26):
    for t in (range(12) if r % 2 == 0 else range(11, -1, -1)):
        for i in avail:
            if cnt[t][P.pos[i]] < caps[P.pos[i]]:
                own[t].append(P.pid[i]); cnt[t][P.pos[i]] += 1; avail.remove(i); break
if KDEF:
    for t in range(12):
        own[t] += [teams_nfl[t], f'K{t}']

# K/DEF weekly points (synthetic) and real weekly points for everyone else
def week_pts(pid, w):
    if pid in wk[w]:
        return round(pts(wk[w][pid]), 2)
    if KDEF and db[pid]['position'] in ('K', 'DEF'):
        return round(float(max(rng.normal(8, 4), -2)), 2)
    return 0.0

slots = parse_slots(RP)
order = list(rng.permutation(12))
rounds = []
for r in range(11):
    rounds.append([(order[i], order[11 - i]) for i in range(6)])
    order = [order[0]] + [order[-1]] + order[1:-1]
sched = {w: rounds[(w - 1) % 11] for w in range(1, 15)}
lvl_of = dict(zip(P.pid, P.lvl))
wins, fpts, ppts = np.zeros(12), np.zeros(12), np.zeros(12)
for w in range(1, 15):
    mu, score = [], np.zeros(12)
    for t in range(12):
        ids = own[t]
        sc_ = np.array([week_pts(p, w) if w <= LAST else 0.0 for p in ids])
        posl = [db[p]['position'] for p in ids]
        pos_idx = {}
        for j, q in enumerate(posl):
            pos_idx.setdefault(q, []).append(j)
        pos_idx = {k: np.array(v) for k, v in pos_idx.items()}
        combos = count_vectors(slots, {k: len(v) for k, v in pos_idx.items()})
        ex = np.array([lvl_of.get(p, 8.0) * (sc_[j] != 0) for j, p in enumerate(ids)])
        best, st = best_and_started(sc_[None, :], ex[None, :], pos_idx, slots, combos)
        score[t] = st[0]
        if w <= LAST:
            ppts[t] += best[0]; fpts[t] += st[0]
        mid = [k for k, (a, b) in enumerate(sched[w]) if t in (a, b)][0] + 1
        mu.append({'roster_id': t + 1, 'matchup_id': mid, 'players': ids, 'starters': [],
                   'players_points': {p: float(v) for p, v in zip(ids, sc_)} if w <= LAST else {}, 'points': float(score[t]) if w <= LAST else 0.0})
    if w <= LAST:
        for a, b in sched[w]:
            wins[a] += score[a] > score[b]; wins[b] += score[b] > score[a]
    save(f'league/{LID}/matchups/{w}', mu)
rosters = []
for t in range(12):
    taxi = [p for p in own[t] if db[p].get('years_exp') == 0][:2]
    rosters.append({'roster_id': t + 1, 'owner_id': f'u{t}', 'players': own[t], 'taxi': taxi, 'reserve': [], 'starters': [],
                    'metadata': {}, 'settings': {'wins': int(wins[t]), 'losses': int(LAST - wins[t]), 'ties': 0,
                                                 'fpts': int(fpts[t]), 'fpts_decimal': int(round((fpts[t] % 1) * 100)),
                                                 'ppts': int(ppts[t]), 'ppts_decimal': int(round((ppts[t] % 1) * 100))}})
save(f'league/{LID}/rosters', rosters)
save(f'league/{LID}/users', [{'user_id': f'u{t}', 'display_name': f'Manager{t + 1}', 'metadata': {'team_name': f'Team {chr(65 + t)}'}} for t in range(12)])
save(f'league/{LID}', {'league_id': LID, 'name': 'Mock 1QB K/DEF' if KDEF else 'Mock Superflex TEP', 'season': str(S), 'status': 'in_season',
                       'total_rosters': 12, 'roster_positions': RP, 'scoring_settings': SCORING,
                       'settings': {'playoff_teams': 6, 'playoff_week_start': 15, 'playoff_round_type': 0, 'last_scored_leg': LAST,
                                    'league_average_match': 0, 'start_week': 1}})
save(f'league/{LID}/traded_picks', [{'season': '2027', 'round': 1, 'roster_id': 3, 'previous_owner_id': 3, 'owner_id': 7}])
save(f'league/{LID}/winners_bracket', [])
save('state/nfl', {'season': '2026', 'season_type': 'regular', 'week': LAST + 1})
print('mock league', LID, 'written to', OUT)
