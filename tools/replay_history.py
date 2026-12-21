"""Offline, display only. Never overwrite fit/ktc/replay_payout_* or read 2026.

Run with the historical SF 1.00 calibration environment and the local lineup
archive. Use scoring and fixtures from the frozen simulation. Only the
player's weekly eligibility and missing projection treatment can change.
"""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'fit/active')]
from tools.season_value import starter_estimate
from sf_gap import Format, deal
from colin import ancillary, calendar
from sim import solve
from panel import cached, recall, weekdata


class Superflex(Format):
    def claims(self, own, seed, bids):
        # Hold transactions fixed when correcting lineup forecasts.
        return deal(self.template_pool, seed, 'move:0.2:0.4')


def submitted(year, weeks):
    """Only an anonymous yes/no start indicator leaves the local cache."""
    leagues = recall('discovery')
    _, ids = weekdata(year)
    starts = set()
    for lid, league in leagues.items():
        if int(league['season']) != year or league['settings'].get('best_ball'):
            continue
        for week in range(1, weeks + 1):
            for row in cached(f'league/{lid}/matchups/{week}') or []:
                starts.update((week, ids[s]) for s in row.get('starters') or [] if s in ids)
    if {w for w, _ in starts} != set(range(1, weeks + 1)):
        raise ValueError(f'Incomplete historical lineup coverage in {year}')
    return starts


def adjust(pool, starts):
    r = pd.read_parquet(Path(os.environ['RAW']) / f'roster_weekly_{pool.y}.parquet')
    status = {(t.week, t.gsis_id): t.status for t in r[r.game_type == 'REG'].itertuples()}
    pool.exp = pool.exp.copy()
    before = pool.exp.copy()
    for j, pid in enumerate(pool.pid):
        prior = []
        for w, projection in enumerate(before[:, j]):
            entry = (w + 1, pid)
            value = starter_estimate(status.get(entry), projection, entry in starts, pool.pos[j], prior)
            pool.exp[w, j] = value or 0
            if value and projection > 0:
                prior.append(projection)
    print(pool.lg, pool.y, 'suppressed', (pool.exp < before).sum(), 'filled', (pool.exp > before).sum())


def build(key, scratch):
    baseline = pd.read_csv(ROOT / f'fit/ktc/replay_payout_{key}.csv')
    changes = []
    # Earlier seasons already use dated status and a pregame QB hierarchy.
    for year in range(2020, 2026):
        p = (Superflex if key == 'sf' else Format)(key, year)
        if key == 'sf':
            p.template_pool = Format(key, year)
            p.template_pool.prep()
        else:
            calendar(p)
            p.kd = ancillary(year, p.W)

        def replay(label):
            return solve(p, scratch / f'{label}{key}{year}.csv',
                         50173 + year * 251, .1, .2 if key == 'sf' else .3, 150)

        ref = baseline[baseline.season == year].set_index('pid').cash.sort_index()
        actual = replay('baseline').set_index('pid').cash.sort_index()
        pd.testing.assert_series_equal(ref, actual, atol=1e-7, rtol=0)
        adjust(p, submitted(year, p.W))
        after = replay('display').set_index('pid').cash.sort_index()
        assert ref.index.equals(after.index)
        diff = pd.DataFrame(dict(season=year, original=ref, corrected=after))
        changes.append(diff[(ref - after).abs() > 1e-7])
    return pd.concat(changes).reset_index()


def production(raw):
    """Public draft identity and regular-season stats. No forecast or private row."""
    people = pd.read_parquet(raw / 'players.parquet', columns=['gsis_id','draft_year','draft_pick','position'])
    people = people[people.position.isin(['QB','RB','WR','TE','FB'])].dropna()
    people = people[people.draft_year.between(2008,2025)].drop_duplicates('gsis_id')
    people['draft'] = 'd' + people.draft_year.astype(int).astype(str) + '-' + people.draft_pick.astype(int).astype(str)
    assert not people.draft.duplicated().any()
    records = []
    for year in range(2008, 2026):
        frame = pd.read_parquet(raw / f'stats_player_week_{year}.parquet',
                                columns=['season_type','player_id','fantasy_points_ppr','receptions'])
        frame = frame[frame.season_type == 'REG']
        totals = frame.groupby('player_id')[['fantasy_points_ppr','receptions']].sum()
        totals['half'] = (totals.fantasy_points_ppr - .5 * totals.receptions).round(2)
        totals['season'] = year
        records.append(totals)
    data = people.merge(pd.concat(records), left_on='gsis_id', right_index=True)
    return data[['draft','gsis_id','season','half','receptions']].sort_values(['draft','season'])


if __name__ == '__main__':
    production(Path(os.environ['RAW_STATS'])).to_csv(ROOT / 'tools/display_players.csv', index=False)
    with TemporaryDirectory() as folder:
        for league in ('sf', '1qb'):
            changes = build(league, Path(folder))
            changes.to_csv(ROOT / f'tools/display_{league}.csv', index=False, float_format='%.12f')
