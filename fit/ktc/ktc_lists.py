"""KTC's full dynasty lists, superflex and 1QB, in one file for the trade check.

A page fetch of keeptradecut.com serves only the first page of its rankings (the top 47 players and three picks, in
superflex), and the shell can't reach the site. A public GitHub repo scrapes all ten pages of both formats twice a day
(flamjammy/dynastykit-ktc-scraper, docs/ktc_sf.csv and docs/ktc_1qb.csv; its scrape of Nov 30, 2026, 6:46 PM UTC is
the one used here). Its values are KTC's own, crowdsourced, .5 PPR, no TE premium,
nudged by a hundredth where two tie (rounded back here). Its list is KTC's 1QB top 500,
with each player's superflex value beside it: every player KTC ranks in 1QB, down to a value of about 200, and all 36
picks KTC lists (2027-29, rounds 1-4, early, mid and late). A quarterback only in KTC's superflex top 500 and not in its
1QB one would be missing. On Nov 30 six rostered players had no KTC value, all deep backups (Haynes King, a quarterback
with no NFL games, among them); roster_titles.py lists them.

The weekly refresh (refresh.sh) reruns it on the repo's latest scrape into current/ktc.csv, which compare_ktc.py reads;
ktc_2026-11-30.csv is the first, Nov 30 list.

usage: python3 ktc_lists.py <ktc_sf.csv> <ktc_1qb.csv> <out.csv>
"""
import re
import sys

import numpy as np
import pandas as pd


def scraped(path):
    """The scrape's time, from its first line ("Last updated: November 30, 2026 06:46 PM UTC"), as 2026-11-30T18:46Z."""
    from datetime import datetime
    line = open(path, encoding='utf-8').readline().strip().strip('"')
    return datetime.strptime(line.replace('Last updated:', '').replace('UTC', '').strip(), '%B %d, %Y %I:%M %p').strftime('%Y-%m-%dT%H:%MZ')


def read(path):
    K = pd.read_csv(path, skiprows=1)                    # first line: the scrape's timestamp
    K.columns = ['name'] + list(K.columns[1:])
    K['v'] = K.Value.round().astype(int)
    # One zero among the fringe players used to throw out the whole list (Dec 23, 2026: a week-old list went live).
    bad = K[K.v <= 0]
    assert len(bad) <= 5, f'{len(bad)} unpriced rows: a broken scrape'
    if len(bad):
        print(f'{path}: dropped without a price:', ', '.join(bad.name))
    return K[K.v > 0].drop_duplicates(['name', 'Position'])       # KTC can list a player twice for a day


def main():
    sf_path, q_path, out = sys.argv[1:4]
    S, Q = read(sf_path), read(q_path)
    both = set(S.name) & set(Q.name)
    assert len(both) >= max(len(S), len(Q)) - 5, 'the two files should list the same players and picks'
    S, Q = S[S.name.isin(both)], Q[Q.name.isin(both)]
    assert len(S) >= 400, f'a short or broken scrape: {len(S)} rows'
    K = S[['name', 'Position', 'Team', 'Age', 'Rookie', 'v']].rename(columns={'v': 'sf'}).merge(Q[['name', 'v']].rename(columns={'v': 'oneqb'}), on='name')
    K['pos'] = K.Position.replace({'PI': 'PICK'})
    for c in ('sf', 'oneqb'):                            # rank in each list, picks included, as KTC orders it
        K[c + '_rank'] = K[c].rank(ascending=False, method='first').astype(int)
    pk = K.name.str.extract(r'^(20\d\d) (Early|Mid|Late) (\d)(?:st|nd|rd|th)$')
    K['season'] = pd.to_numeric(pk[0], errors='coerce').astype('Int64')
    K['tier'] = pk[1]
    K['round'] = pd.to_numeric(pk[2], errors='coerce').astype('Int64')
    assert K[K.pos == 'PICK'].season.notna().all()
    K['team'] = K.Team.where(K.pos != 'PICK')
    K['age'] = K.Age.where(K.pos != 'PICK')
    K['rookie'] = (K.Rookie == 'Yes') & (K.pos != 'PICK')
    K['scraped'] = scraped(sf_path)
    K = K.sort_values('sf', ascending=False)[['name', 'pos', 'team', 'age', 'rookie', 'sf', 'oneqb', 'sf_rank', 'oneqb_rank', 'season', 'tier', 'round', 'scraped']]
    K.to_csv(out, index=False)
    print(f'{out}: {len(K)} rows, scraped {K.scraped.iloc[0]},', K.pos.value_counts().to_dict(), '| lowest superflex', K.sf.min(), ', lowest 1QB', K.oneqb.min())


if __name__ == '__main__':
    main()
