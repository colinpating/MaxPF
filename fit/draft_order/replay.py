"""Forecast rookie drafts using only pre-draft fantasy rankings and archived NFL boards.

From MaxPF: python fit/draft_order/replay.py <cache directory outside Git>
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from maxpf.draft_order import ACTUAL_WEIGHT, PROJECTED_WEIGHT, RANKS, SLOTS, opponent_ranks

SOURCES = {
    'fp.parquet': 'https://raw.githubusercontent.com/dynastyprocess/data/8d4957b9effb58c566d25c90154e245ef12f0f8a/files/db_fpecr.parquet',
    'mdd.csv': 'https://raw.githubusercontent.com/pwendel3/NFL_Draft_Dashboard/242cf1153fb55c3978cf4b9af910c226f8fd40b9/big_board_final.csv',
    'april.csv': 'https://datawrapper.dwcdn.net/UIm7C/1/dataset.csv',
    'nfl.csv': 'https://github.com/nflverse/nflverse-data/releases/download/draft_picks/draft_picks.csv',
}
ALIASES = {
    'kennygainwell': 'kennethgainwell', 'kenwalker': 'kennethwalker', 'dwayneeskridge': 'deeeskridge',
    'nathanieldell': 'tankdell', 'jalenmorenocropper': 'jalencropper', 'markeiseirving': 'buckyirving',
    'cameronward': 'camward', 'cameronskattebo': 'camskattebo', 'joquaviousmarks': 'woodymarks',
    'kevinconcepcion': 'kcconcepcion', 'nicholassingleton': 'nicksingleton', 'jamarionmiller': 'jammiller',
}


def key(name):
    bare = re.sub('[^a-z]', '', re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', name.lower()))
    return ALIASES.get(bare, bare)


def download(cache):
    cache.mkdir(parents=True, exist_ok=True)
    for file, url in SOURCES.items():
        if not (cache / file).is_file():
            response = requests.get(url, timeout=90)
            response.raise_for_status()
            (cache / file).write_bytes(response.content)
    fp = pd.read_parquet(cache / 'fp.parquet', columns=['ecr_type', 'player', 'pos', 'ecr', 'scrape_date'])
    fp = fp[fp.ecr_type.isin(['drk', 'dsf']) & fp.pos.isin(['QB', 'RB', 'WR', 'TE'])].copy()
    return fp, pd.read_csv(cache / 'mdd.csv'), pd.read_csv(cache / 'nfl.csv', low_memory=False)


def ranking(fp, year, cutoff):
    """Use the FantasyPros rookie list for membership and its superflex dynasty list for SF order."""
    x = fp[fp.scrape_date.between(f'{year}-01-01', f'{year}-{cutoff}')]
    x = x[x.scrape_date == x.groupby('ecr_type').scrape_date.transform('max')].sort_values('ecr', kind='stable').copy()
    x['id'] = x.player.map(key)
    rookies = x[x.ecr_type == 'drk'].drop_duplicates('id').copy()
    sf = x[x.ecr_type == 'dsf'].drop_duplicates('id').set_index('id').ecr
    rookies['rank_1qb'] = np.arange(len(rookies)) + 1
    # Rookies missing from the SF list come last in one-QB order, as in the live consensus.
    rookies['rank_sf'] = rookies.id.map(sf).rank(method='first', na_option='bottom').astype(int)
    return rookies[['id', 'player', 'pos', 'rank_sf', 'rank_1qb', 'scrape_date']].reset_index(drop=True)


def april_board(fp, cache):
    """2026 sensitivity only. Arif Hasan's April 22 board replaces the November snapshot."""
    spring = pd.read_csv(cache / 'april.csv', sep='\t').rename(columns={'Player': 'name', 'Rank': 'rank'})
    b = board(fp, spring.assign(year=2026), 2026)
    b['source'] = 'FantasyPros through ' + b.scrape_date + ' and Wide Left April 22'
    return b


def board(fp, mdd, year):
    """March fantasy ranks define the pool. Archived NFL boards have separate, sometimes unknown dates."""
    b = ranking(fp, year, '03-15')
    archive = mdd[mdd.year == year].copy()
    archive['id'] = archive.name.map(key)
    b['proj_pick'] = b.id.map(archive.drop_duplicates('id').set_index('id')['rank']).clip(upper=300)
    b['nfl_slot'] = np.where(b.proj_pick.notna(), 'prospect model', 'estimated')
    # As on the live board, fill holes using log position rank among players who do have a projection.
    for _, rows in b.groupby('pos'):
        order = rows[['rank_sf', 'rank_1qb']].rank().mean(axis=1)
        ok = rows.proj_pick.notna()
        slope, intercept = np.polyfit(np.log(order[ok]), np.log(rows.proj_pick[ok]), 1)
        b.loc[rows.index[~ok], 'proj_pick'] = np.exp(intercept + slope * np.log(order[~ok])).round().clip(1, 260)
    b['source'] = 'FantasyPros through ' + b.scrape_date + ' and archived NFL Mock Draft Database'
    return b


def anchor_table(nfl):
    """Smoothed league ADP of earlier classes by NFL slot. Undrafted by #80 costs rank 95."""
    mfl = pd.read_csv(ROOT / 'fit/ktc/rookie_classes/mfl_ranks.csv')
    past = nfl[nfl.season.between(2014, 2020) & nfl.position.isin(['QB', 'RB', 'WR', 'TE'])]
    anchors = {}
    for league in ('sf', '1qb'):
        data = past.merge(mfl[mfl.league == league], how='left', left_on=['gsis_id', 'season'],
                          right_on=['gsis_id', 'cls'], validate='many_to_one')
        anchors[league] = {}
        for pos, rows in data.groupby('position'):
            diff = np.log(rows.pick.to_numpy()[:, None] + 5) - np.log(np.array(SLOTS) + 5)
            w = np.exp(-.5 * (diff / .42) ** 2)
            adp = np.exp(np.log(rows['rank'].fillna(95)) @ w / w.sum(axis=0))
            anchors[league][pos] = np.round(adp, 1).tolist()
    return anchors


def league_picks(cache):
    """Only the public player name and overall pick number enter the replay."""
    from maxpf.desk_names import LEAGUES

    def read(path):
        response = requests.get('https://api.sleeper.app/v1/' + path, timeout=30)
        response.raise_for_status()
        return response.json()

    path = cache / 'league_picks.json'
    if not path.is_file():
        picks = {}
        for lid, fmt in LEAGUES.items():
            while lid:
                league = read(f'league/{lid}')
                year = int(league['season'])
                if year < 2024:
                    break
                for d in read(f'league/{lid}/drafts'):
                    if d['settings']['rounds'] != 5 or d['status'] != 'complete' or year > 2026:
                        continue
                    rows = read(f"draft/{d['draft_id']}/picks")
                    ranks = {key(p['metadata']['first_name'] + ' ' + p['metadata']['last_name']): int(p['pick_no'])
                             for p in rows}
                    if sorted(ranks.values()) != list(range(1, 61)):
                        raise ValueError('Expected 60 distinct rookie picks')
                    picks[f'{year}-{fmt}'] = ranks
                lid = league['previous_league_id']
        path.write_text(json.dumps(picks))
    return json.loads(path.read_text())


def score(predicted, selection, ids):
    """Mean squared probability error summed over names at each pick cutoff.

    A prospect missing from the forecast has zero probability at every cutoff.
    His error counts in both methods. No draft outcomes determine who is ranked.
    """
    cuts = (6, 12, 18, 24, 36, 48, 60)
    if len(ids) < 60 or not ids.is_unique or not set(range(1, 61)).issubset(selection.values()):
        raise ValueError('Both boards must cover the first 60 picks')
    actual = ids.map(selection).fillna(61).to_numpy()
    errors = []
    for k in cuts:
        forecast = (predicted <= k).mean(axis=0)
        absent = k - (actual <= k).sum()
        errors.append(float(np.square(forecast - (actual <= k)).sum() + absent))
    # The same unknown entrants contribute 61 - draft spot in the absolute error.
    rank = np.minimum(61, predicted).mean(axis=0)
    known = set(ids)
    missed = sum(61 - k for name, k in selection.items() if name not in known and k <= 60)
    absolute = np.abs(rank - actual)[actual <= 60].sum() + missed
    return dict(error=np.mean(errors), top24=np.mean(errors[:4]), mean_rank_error=absolute / 60,
                covered=int((actual <= 60).sum()))


def run(cache):
    fp, mdd, nfl = download(cache)
    if anchor_table(nfl) != RANKS:
        raise ValueError('Training archive changed. Inspect the 2014–20 rank table before running.')
    real = league_picks(cache)
    if len(real) != 4:
        raise ValueError('Expected four five-round rookie drafts in 2024–26.')
    results = []
    for year in range(2021, 2027):
        early = board(fp, mdd, year)
        early.to_csv(cache / f'board_{year}.csv', index=False)
        late = ranking(fp, year, '06-01').set_index('id')
        d = nfl[nfl.season == year].copy()
        d['id'] = d.pfr_player_name.map(key)
        known_pick = d.drop_duplicates('id').set_index('id').pick
        for fmt in ('sf', '1qb'):
            b = early.sort_values('rank_' + fmt).copy()
            targets = {'June': late['rank_' + fmt].to_dict()}
            if f'{year}-{fmt}' in real:
                targets['Sleeper'] = real[f'{year}-{fmt}']
            # Each player gets the same normal deviates in the baseline and every challenger.
            z = np.random.default_rng(year).standard_normal((4000, len(b)))
            stages = [('projected', PROJECTED_WEIGHT), ('actual', ACTUAL_WEIGHT)]
            if year == 2026:
                stages.append(('april', PROJECTED_WEIGHT))
            for stage, chosen in stages:
                if stage == 'april':
                    b = april_board(fp, cache)
                    b.to_csv(cache / 'board_2026_april.csv', index=False)
                    b = b.sort_values('rank_' + fmt)
                if stage == 'actual':
                    b['proj_pick'] = b.id.map(known_pick).fillna(300)
                    b['nfl_slot'] = 'actual'
                weights = [0, .15, .25, .35, .50, .65, .80, 1] if year <= 2023 else [0, chosen]
                for weight in weights:
                    rank = opponent_ranks(b, {'superflex': fmt == 'sf'}, projected=weight, actual=weight)
                    noisy = rank + z * (1.5 + .2 * rank)
                    picks = np.argsort(np.argsort(noisy, axis=1), axis=1) + 1
                    for target, selection in targets.items():
                        results.append(dict(year=year, format=fmt, target=target, stage=stage, weight=weight,
                                            **score(picks, selection, b.id)))
    df = pd.DataFrame(results)
    df.to_csv(cache / 'metrics.csv', index=False)
    print('2021–23 grid, lower is better')
    print(df[df.year <= 2023].groupby(['stage', 'weight'])[['error', 'top24']].mean().round(3))
    later = df[df.year >= 2024].copy()
    later['method'] = np.where(later.weight == 0, 'consensus', 'blend')
    print(later.groupby(['target', 'stage', 'format', 'method'])[
        ['error', 'top24', 'mean_rank_error', 'covered']].mean().round(3).to_string())
    print(later.pivot(index=['target', 'stage', 'year', 'format'], columns='method', values='error').round(3))

    print('Sleeper mean by scenario')
    drafts = later[later.target == 'Sleeper']
    for label, rows in [
        ('consensus', drafts[(drafts.stage == 'projected') & (drafts.method == 'consensus')]),
        ('archived', drafts[(drafts.stage == 'projected') & (drafts.method == 'blend')]),
        ('spring', drafts[(drafts.method == 'blend') &
                          (drafts.stage == np.where(drafts.year == 2026, 'april', 'projected'))]),
        ('actual', drafts[(drafts.stage == 'actual') & (drafts.method == 'blend')]),
    ]:
        print(label, rows[['error', 'top24', 'mean_rank_error']].mean().round(3).to_dict())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache', type=Path)
    run(parser.parse_args().cache)
