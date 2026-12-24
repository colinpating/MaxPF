"""Offline, display only. Never overwrite fit/ktc/replay_payout_* or read 2026.

Run with the historical SF 1.00 calibration environment and the local lineup
archive. Use scoring and fixtures from the frozen simulation. Only the
player's weekly eligibility and missing projection treatment can change.
"""
import os
import sys
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path[:0] = [str(ROOT), str(ROOT / 'fit/active')]
from tools.season_value import starter_estimate


def paired_solver(pool, solve, seed, rho, bids, draws):
    """Deal and settle waivers once, before changing any start estimates.

    prep() reorders free agents by projection. Reusing seeds alone would
    sample different players from the revised order on the second pass.
    Both passes still prepare their own starting lineups.
    """
    pool.prep()
    ownership = np.stack([pool.claims(pool.deal(s, rho), s, bids)
                          for s in range(seed, seed + draws)])
    ownership.setflags(write=False)
    return partial(solve, pool, seed=seed, rho=rho, bids=bids, draws=draws,
                   ownership=ownership)


def submitted(year, weeks):
    """Only an anonymous yes/no start indicator leaves the local cache."""
    from panel import cached, recall, weekdata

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
    # The offline solver requires the archived calibration paths and C library.
    from sf_gap import Format, deal
    from colin import ancillary, calendar
    from sim import solve

    class Superflex(Format):
        def claims(self, own, seed, bids):
            return deal(self.template_pool, seed, 'move:0.2:0.4')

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

        replay = paired_solver(p, solve, seed=50173 + year * 251, rho=.1,
                               bids=.2 if key == 'sf' else .3, draws=150)
        ref = baseline[baseline.season == year].set_index('pid').cash.sort_index()
        actual = replay(scratch / f'baseline{key}{year}.csv').set_index('pid').cash.sort_index()
        pd.testing.assert_series_equal(ref, actual, atol=1e-7, rtol=0)
        adjust(p, submitted(year, p.W))
        after = replay(scratch / f'display{key}{year}.csv').set_index('pid').cash.sort_index()
        assert ref.index.equals(after.index)
        diff = pd.DataFrame(dict(season=year, original=ref, corrected=after))
        changes.append(diff[(ref - after).abs() > 1e-7])
    return pd.concat(changes).reset_index()


def production(raw):
    """Public draft identity and regular-season stats. No forecast or private row."""
    people = pd.read_parquet(raw / 'players.parquet',
                             columns=['gsis_id', 'draft_year', 'draft_pick', 'position', 'rookie_season'])
    people = people.dropna(subset=['gsis_id']).drop_duplicates('gsis_id').copy()
    people['entry'] = people.draft_year.fillna(people.rookie_season).fillna(0).astype(int)
    drafted = people[people.draft_year.between(2008, 2025) & people.draft_pick.notna()]
    people['draft'] = 'd' + drafted.entry.astype(str) + '-' + drafted.draft_pick.astype(int).astype(str)
    assert not people.draft.dropna().duplicated().any()
    records = []
    for year in range(2008, 2026):
        frame = pd.read_parquet(raw / f'stats_player_week_{year}.parquet',
                                columns=['season_type', 'player_id', 'week', 'fantasy_points_ppr', 'receptions'])
        frame = frame[frame.season_type == 'REG'].copy()
        assert not frame.duplicated(['player_id', 'week']).any()
        # Use every NFL regular-season game in the log. Match one_method's
        # weekly score floor before subtracting replacement for the season.
        frame['full'] = frame.fantasy_points_ppr.fillna(0).clip(lower=0)
        frame['half'] = (frame.fantasy_points_ppr.fillna(0) - .5 * frame.receptions.fillna(0)).clip(lower=0)
        totals = frame.groupby('player_id').agg(half=('half', 'sum'), full=('full', 'sum'),
                                                games=('week', 'size')).round(2)
        totals['season'] = year
        records.append(totals)
    data = people.merge(pd.concat(records), left_on='gsis_id', right_index=True)
    # A player may be listed at a defensive position today. Retain his
    # receiving or rushing seasons under his public offensive draft profile.
    core = data.position.isin(['QB', 'RB', 'WR', 'TE', 'FB'])
    data = data[core | (data.draft.notna() & (data.full > 0))]
    return data[['draft', 'gsis_id', 'entry', 'season', 'half', 'full', 'games']].sort_values(
        ['draft', 'gsis_id', 'season'])


if __name__ == '__main__':
    production(Path(os.environ['RAW_STATS'])).to_csv(ROOT / 'tools/display_players.csv', index=False)
    with TemporaryDirectory() as folder:
        for league in ('sf', '1qb'):
            changes = build(league, Path(folder))
            changes.to_csv(ROOT / f'tools/display_{league}.csv', index=False, float_format='%.12f')
