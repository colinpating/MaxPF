"""KTC's own scores, both value sources and both formats, straight from KTC.

KTC's president told Colin (December 2026, by phone, not in writing) that automated downloads are fine within reason:
no more than two bulk downloads a week. LIMIT enforces that from history/downloads.csv. Commit that log with each
refresh or the next run can't see it. A refused request transfers nothing, isn't logged and is never retried.

One download holds every player and pick, so nothing here loops over pages.

- crowd: from the Keep/Trade/Cut votes. The main market price everywhere.
- trade: worked out by KTC from completed league trades. Slower on news and rookies. Kept beside the crowd score.

Standard scoring, no TE premium, as before. Writes the same columns ktc_lists.py did, plus sf_trade and oneqb_trade,
and a dated copy in history/sources/ so the two scores can be compared against results later.

usage: python3 ktc_download.py <out.csv>
"""
import csv
import json
import re
import sys
import urllib.request
from http.cookiejar import CookieJar
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
LOG = HERE / 'history/downloads.csv'
SOURCES = HERE / 'history/sources'
SITE = 'https://keeptradecut.com'
LIMIT, WINDOW = 2, timedelta(days=7)
AGENT = 'MaxPF weekly refresh (github.com/colinpating/MaxPF)'
COLUMNS = ['name', 'pos', 'team', 'age', 'rookie', 'sf', 'oneqb', 'sf_rank', 'oneqb_rank', 'season', 'tier', 'round',
           'sf_trade', 'oneqb_trade', 'scraped']


def allowed(times, now):
    """True while fewer than LIMIT downloads fall in the seven days before now."""
    return sum(now - WINDOW < t <= now for t in times) < LIMIT


def downloads(log=LOG):
    return [datetime.fromisoformat(r['time']) for r in csv.DictReader(log.open())] if log.exists() else []


def record(now, log=LOG):
    log.parent.mkdir(parents=True, exist_ok=True)
    new = not log.exists()
    with log.open('a', newline='') as f:
        f.write(('time\n' if new else '') + now.isoformat(timespec='seconds') + '\n')


def fetch():
    """The page, then its score file, in one session as KTC's own page does it."""
    session = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    session.addheaders = [('User-Agent', AGENT)]
    page = session.open(SITE + '/dynasty-rankings', timeout=60).read().decode()
    version = re.search(r"playersVersion = '([^']+)'", page)[1]
    return session.open(f'{SITE}/dynasty-rankings/player-pool?v={version}&sr=2', timeout=60).read().decode()


def table(pool, now):
    rows = []
    for p in pool:
        sf, q = p['superflexValues'], p['oneQBValues']
        pick = p['position'] in ('RDP', 'PICK', 'PI')
        if not pick and p['position'] not in ('QB', 'RB', 'WR', 'TE'):
            continue
        if not (sf.get('value') and q.get('value')):
            continue
        m = re.fullmatch(r'(20\d\d) (Early|Mid|Late) (\d)(?:st|nd|rd|th)', p['playerName']) if pick else None
        if pick and not m:
            raise ValueError(f"Unfamiliar pick name {p['playerName']}")
        rows.append(dict(name=p['playerName'], pos='PICK' if pick else p['position'], team=None if pick else p['team'],
                         age=None if pick else p['age'], rookie=bool(p['rookie']) and not pick, sf=int(sf['value']),
                         oneqb=int(q['value']), season=int(m[1]) if m else None, tier=m[2] if m else None,
                         round=int(m[3]) if m else None, sf_trade=sf.get('vftValue') or None,
                         oneqb_trade=q.get('vftValue') or None))
    d = pd.DataFrame(rows)
    for c in ('season', 'round', 'sf_trade', 'oneqb_trade'):
        d[c] = d[c].astype('Int64')
    for c in ('sf', 'oneqb'):
        d[c + '_rank'] = d[c].rank(ascending=False, method='first').astype(int)
    d['scraped'] = now.strftime('%Y-%m-%dT%H:%MZ')
    # The same checks the old list had to pass, so a broken download can't reach the page.
    if len(d) < 400 or (d.pos == 'PICK').sum() != 36 or d.duplicated(['name', 'pos']).any():
        raise ValueError(f'Short or broken KTC list: {len(d)} rows')
    return d.sort_values('sf', ascending=False)[COLUMNS]


def main():
    out = Path(sys.argv[1])
    now = datetime.now(timezone.utc)
    if not allowed(downloads(), now):
        raise SystemExit(f'KTC allows {LIMIT} bulk downloads a week and both are used. Reuse the last list.')
    text = fetch()
    record(now)
    out.with_suffix('.raw.json').write_text(text)  # scratch copy, so a parsing fix never needs a second download
    d = table(json.loads(text), now)
    d.to_csv(out, index=False)
    SOURCES.mkdir(parents=True, exist_ok=True)
    d[['name', 'pos', 'sf', 'sf_trade', 'oneqb', 'oneqb_trade', 'scraped']].to_csv(SOURCES / f'{now:%Y-%m-%d}.csv', index=False)
    print(f'{len(d)} KTC rows, {d.pos.value_counts().to_dict()}, trade scores for {int(d.sf_trade.notna().sum())}')


if __name__ == '__main__':
    main()
