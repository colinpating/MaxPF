"""Past NFL seasons in the shape the fitting scripts need (nflverse files from fit/download.py).

Points are half-PPR (nflverse standard + PPR, halved). The fitted parameters are scale-free, so the scoring used here
only has to be typical, not identical to a league's.
"""
import numpy as np
import pandas as pd

POS = ['QB', 'RB', 'WR', 'TE']
# Rostered-level pool per position: top N by points per game (4+ games). Roughly what 12-team dynasty rosters hold.
POOL_N = {'QB': 32, 'RB': 60, 'WR': 72, 'TE': 32}
MIN_G = 4


def weekly(data_dir, first=2012, last=2026):
    """One row per player-game with a stat line: season, week, player_id, position, team, pts, age, rookie_season."""
    rows = []
    for y in range(first, last + 1):
        s = pd.read_parquet(f'{data_dir}/stats_player_week_{y}.parquet')
        s = s[(s.season_type == 'REG') & s.position.isin(POS)].copy()
        s['pts'] = (s.fantasy_points + s.fantasy_points_ppr) / 2
        rows.append(s[['season', 'week', 'player_id', 'player_display_name', 'position', 'team', 'pts', 'receptions']])
    d = pd.concat(rows, ignore_index=True)
    d['season'] = d.season.astype(int); d['week'] = d.week.astype(int); d['player_id'] = d.player_id.astype(str)
    p = pd.read_parquet(f'{data_dir}/players.parquet')[['gsis_id', 'birth_date', 'rookie_season', 'draft_round', 'draft_pick']]
    p = p.drop_duplicates('gsis_id')
    p['birth_date'] = pd.to_datetime(p.birth_date, errors='coerce')
    d = d.merge(p, left_on='player_id', right_on='gsis_id', how='left').drop(columns='gsis_id')
    d['age'] = (pd.to_datetime(d.season.astype(str) + '-09-01') - d.birth_date).dt.days / 365.25
    return d.sort_values(['season', 'week']).reset_index(drop=True)


def seasons(d):
    """Player-season totals: games, points per game, age at the season's start, rookie season."""
    s = d.groupby(['player_id', 'season']).agg(position=('position', 'last'), name=('player_display_name', 'last'),
                                               g=('pts', 'size'), ppg=('pts', 'mean'), pts=('pts', 'sum'),
                                               age=('age', 'first'), rookie=('rookie_season', 'first'),
                                               draft_round=('draft_round', 'first')).reset_index()
    s['rk'] = s[s.g >= MIN_G].groupby(['season', 'position']).ppg.rank(ascending=False, method='first')
    s['pool'] = s.rk <= s.position.map(POOL_N)
    return s


def pool_means(s):
    """Average points per game of each season's rostered-level pool, by position."""
    return s[s.pool].groupby(['season', 'position']).ppg.mean()


def team_games(data_dir, first=2012, last=2026):
    """Regular-season weeks each team played: {(season, team): sorted list of weeks}."""
    g = pd.read_parquet(f'{data_dir}/sched.parquet')
    g = g[(g.game_type == 'REG') & g.season.between(first, last)]
    out = {}
    for side in ('home_team', 'away_team'):
        for (y, t), w in g.groupby(['season', side]).week:
            out.setdefault((int(y), t), set()).update(int(x) for x in w)
    return {k: sorted(v) for k, v in out.items()}


def injuries(data_dir, first=2012, last=2026):
    rows = []
    for y in range(first, last + 1):
        try:
            i = pd.read_parquet(f'{data_dir}/injuries_{y}.parquet')
        except FileNotFoundError:
            continue
        i = i[i.game_type == 'REG'][['season', 'week', 'gsis_id', 'team', 'report_status']]
        rows.append(i)
    i = pd.concat(rows, ignore_index=True)
    i['season'] = i.season.astype(int); i['week'] = i.week.astype(int)
    return i.dropna(subset=['gsis_id'])
