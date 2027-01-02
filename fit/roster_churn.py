"""Attribute actual fantasy Weeks 1–14 to the winter pool, rookie draft and additions.

Run python -m fit.roster_churn CACHE using the same external cache as roster_replay.
Pool membership follows each player across teams. A trade does not create a new
player. Snapshot changes cannot distinguish trades from drops and pickups. A
matchup list can exceed the roster cap. These labels never enter a forecast.
"""
import argparse
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from fit import roster_history as history
from maxpf import league, lineup

GROUPS = ('Winter', 'Draft', 'Other by W1', 'Other W2–14')


def _selector(slots):
    """Recover who scored the hindsight points using the engine's legal count vectors."""
    @lru_cache(None)
    def legal(counts):
        return lineup.count_vectors(slots, dict(zip(lineup.CORE, counts)))

    def best(players):
        positions = {p: [] for p in lineup.CORE + lineup.SOLO}
        for row in sorted(players, key=lambda r: -r['points']):
            positions[row['pos']].append(row)
        counts = tuple(len(positions[p]) for p in lineup.CORE)
        options = legal(counts)
        scores = [np.cumsum([0.] + [r['points'] for r in positions[p]]) for p in lineup.CORE]
        pick = options[np.argmax(sum(pre[col] for pre, col in zip(scores, options.T)))]
        limits = {**slots.dedicated, **dict(zip(lineup.CORE, pick))}
        return [r for p, rows in positions.items() for r in rows[:limits[p]]]
    return best


def audit(cache, fmt, year):
    """Return only aggregate points and player counts, with each team weighted equally."""
    if (fmt, year) not in history.CASES:
        raise ValueError('No matched winter and regular season')
    lid, = [lid for lid, key in history.LEAGUES.items() if key == fmt]
    cfg = cache.get('league/' + lid)
    while int(cfg['season']) > year:
        cfg = cache.get('league/' + cfg['previous_league_id'])
    if int(cfg['season']) != year:
        raise ValueError('Missing league season')
    winter = {pid: m['roster_id'] for m in cache.get(f"league/{cfg['previous_league_id']}/matchups/17")
              for pid in m['players']}
    draft = {p['player_id'] for p in cache.get(f"draft/{cfg['draft_id']}/picks")}
    if len(draft) != 60 or draft.intersection(winter):
        raise ValueError('Expected a five-round rookie-only draft')

    db = cache.get('players/nfl')
    weeks = {w: cache.get(f"league/{cfg['league_id']}/matchups/{w}") for w in range(1, 15)}
    opening = {pid: m['roster_id'] for m in weeks[1] for pid in m['players']}
    rosters = history._rosters(cache, cfg)
    ids = {r['roster_id']: i for i, r in enumerate(rosters)}
    slots = league.parse_slots(cfg['roster_positions'])
    check, _ = league.rebuild_check(rosters, list(ids), weeks, db, slots, 14, ids)
    history._check(check, year, weeks, rosters, slots, db)
    delta = (league.forecast_scoring(cfg).get('bonus_rec_te', 0)
             - cfg['scoring_settings'].get('bonus_rec_te', 0))
    best = _selector(slots)
    records = []
    cumulative = np.zeros((len(ids), len(GROUPS)))
    started = np.zeros(len(ids))
    without_draft = np.zeros(len(ids))
    for week, games in weeks.items():
        stats = cache.get(f'stats/nfl/regular/{year}/{week}') if delta else {}
        if sorted(game['roster_id'] for game in games) != list(ids):
            raise ValueError('Missing weekly matchup')
        for game in games:
            team = game['roster_id']
            players = []
            for pid in game['players']:
                pos = league.player_info(pid, db)[0]
                # Match the one documented historical eligibility discrepancy.
                if (year, week, pid) == (2024, 11, '4381'):
                    pos = 'QB'
                group = 0 if pid in winter else 1 if pid in draft else 2 if pid in opening else 3
                raw = game['players_points'][pid]
                adj = delta * stats.get(pid, {}).get('rec', 0) if pos == 'TE' else 0
                game['players_points'][pid] = raw + adj
                start = pid in game['starters']
                started[ids[team]] += raw if start else 0
                if pid not in winter:
                    move = None
                elif winter[pid] == team:
                    move = 'Original winter team'
                elif opening.get(pid) == team:
                    move = 'Different team, here W1'
                else:
                    move = 'Different team, arrived later'
                players.append(dict(group=group, pos=pos, points=raw + adj, move=move,
                                    held=1, week1=int(week == 1), positive=int(raw + adj > 0),
                                    starts=int(start), starter_pf=raw + adj if start else 0., maxpf=0.))
            without_draft[ids[team]] += sum(r['points'] for r in best([r for r in players if r['group'] != 1]))
            for j in range(len(GROUPS)):
                selected = best([r for r in players if r['group'] <= j])
                cumulative[ids[team], j] += sum(r['points'] for r in selected)
            for r in selected:
                r['maxpf'] = r['points']
            records.extend(players)

    # Check every team against the independent reconstruction and official bank.
    official = [r['settings']['fpts'] + r['settings']['fpts_decimal'] / 100 for r in rosters]
    np.testing.assert_allclose(started, official, atol=.011)
    target = check['Sleeper Max PF'].to_numpy()
    if delta:
        _, scores = league.rebuild_check(rosters, list(ids), weeks, db, slots, 14, ids)
        target = np.sum(list(scores.values()), axis=0)
    np.testing.assert_allclose(cumulative[:, -1], target, atol=.011)
    frame = pd.DataFrame(records).drop(columns='points')
    frame[['held', 'positive']] = frame[['held', 'positive']] / len(weeks)
    frame['origin'] = frame.pop('group').map(dict(enumerate(GROUPS)))
    by_group = frame.groupby('origin').sum(numeric_only=True).loc[list(GROUPS)] / len(ids)
    by_group['increment'] = np.diff(cumulative.mean(0), prepend=0.)
    by_pos = frame.groupby('pos').sum(numeric_only=True) / len(ids)
    additions = frame[frame.origin.isin(GROUPS[2:])].groupby('pos').sum(numeric_only=True) / len(ids)
    transfers = frame.groupby('move').sum(numeric_only=True) / len(ids)
    draft_last = pd.DataFrame([dict(actual_base=without_draft.mean(),
                                    actual_draft=(target - without_draft).mean(),
                                    draft_starts=by_group.loc['Draft', 'starter_pf'])])
    return {'Draft added last': draft_last, 'Pool': by_group, 'Winter players by team at each matchup': transfers,
            'All positions': by_pos, 'Other additions by position': additions}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache', type=Path)
    cache = history.Cache(ap.parse_args().cache)
    print('Per team. Held and positive scorers are weekly means. Starts and points are 14-week totals.')
    print('Increment is the change in re-optimized MaxPF when each pool joins the preceding pools.')
    for fmt, year in history.CASES:
        for name, table in audit(cache, fmt, year).items():
            print(fmt, year, name)
            print(table.round(2).to_string())


if __name__ == '__main__':
    main()
