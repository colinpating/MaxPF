"""Rebuild a rookie release with the last published NFL week and roster odds.

python -I fit/ktc/sync_rookies.py PROSPECT_DIRECTORY ROSTER_JSON
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

K = Path(__file__).resolve().parent
ROOT = K.parents[1]
sys.path[:0] = [str(K), str(ROOT)]
import disagreement
import release
from tools import rookie_sync


def read(path):
    return json.loads(path.read_text())


def check_fixed(old, new):
    """Reject changes to odds, ownership, later drafts or the pricing horizon."""
    if set(old) != set(new) or set(old) != {'sf', '1qb'}:
        raise ValueError('Need both leagues')
    for key, prev in old.items():
        after = new[key]
        for curve in ('spots_2028', 'spots_2029'):
            if prev[curve] != after[curve]:
                raise ValueError('Historical pricing inputs changed. Run refresh.sh')
        for a, b in zip(prev['picks'], after['picks'], strict=True):
            fields = set(a) - {'t', 't5'} if a['season'] == 2027 else set(a)
            if any(a[field] != b[field] for field in fields):
                raise ValueError('Draft ownership, slot odds or future prices changed. Run refresh.sh')


def rebuild(work, latest, stamp):
    def run(*args, **options):
        subprocess.run(args, cwd=work, check=True, **options)

    current = K / 'current'
    shutil.copytree(current, work)
    roster, picks = work / 'roster_titles.json', work / 'pick_values.json'
    old = read(picks)
    run(sys.executable, '-I', K / 'pick_values.py', latest, K / 'rookie_ranks_2021-2025.csv', picks, '--frozen')
    check_fixed(old, read(picks))
    run(sys.executable, '-I', K / 'reprice_picks.py', latest)
    check_fixed(old, read(picks))
    doc = read(roster)
    # Display rows refer only to NFL players. Reuse them only on an unchanged NFL snapshot.
    display = read(work / 'display.json')
    if (display['week'], display['built']) != (doc['week'], doc['built']):
        raise ValueError('Display metadata is stale. Run refresh.sh')
    for before, after in zip(read(current / roster.name)['leagues'], doc['leagues'], strict=True):
        if ([p for p in before['players'] if p['p'] != 'PICK']
                != [p for p in after['players'] if p['p'] != 'PICK']):
            raise ValueError('NFL player rows changed. Run refresh.sh')
    display['built'] = doc['built'] = stamp.astimezone(ZoneInfo('America/Phoenix')).date().isoformat()
    (work / 'display.json').write_text(json.dumps(display, allow_nan=False, separators=(',', ':')) + '\n')
    roster.write_text(json.dumps(doc, allow_nan=False, separators=(',', ':')))
    with (work / 'summary.txt').open('w') as summary:
        run(sys.executable, '-I', K / 'refresh_summary.py', current / roster.name, roster, stdout=summary)
    disagreement.run(work, latest, current / 'desk', frozen=True)
    for key in ('sf', '1qb'):
        (work / f'flags-{key}.json').replace(work / f'desk/flags-{key}.json')
    run('node', K / 'page/desk.cjs', roster, latest, work / 'desk')
    run(sys.executable, '-I', K / 'page/build.py', roster, work / 'index.html')


def main(source, latest):
    os.environ['PROSPECT_ROOT'] = str(source)
    current = K / 'current'
    stamp = datetime.now(timezone.utc)
    before = read(current / 'roster_titles.json')
    old = release.moves.previous(K / 'archive', current, dict(
        season=rookie_sync.YEAR - 1, week=before['week'], as_of=stamp.isoformat()))
    if (old['provider_utc']['rosters'] != release.asof.utc(read(latest)['generated'])
            or old['market_sha256'] != release.asof.digest(current / 'ktc.csv')):
        raise ValueError('Use the frozen rosters and KTC release or run refresh.sh')
    with tempfile.TemporaryDirectory(dir=K) as folder:
        tmp = Path(folder)
        work = tmp / 'current'
        # The pricer and archive read data/ directly. Restore it on any failed gate.
        shutil.copytree(ROOT / 'data', tmp / 'before')
        try:
            rookie_sync.sync(source, write=True)
            rebuild(work, latest, stamp)
            if (read(current / 'pick_values.json') == read(work / 'pick_values.json')
                    and old['model_hash'] == release.asof.model_hash()):
                print('Rookie prices already current.')
                return
            release.main(latest, current=work, root=K / 'archive', as_of=stamp.isoformat())
            current.rename(tmp / 'previous')
            try:
                work.rename(current)
            except BaseException:
                (tmp / 'previous').rename(current)
                raise
        except BaseException:
            for name in rookie_sync.FILES:
                shutil.copyfile(tmp / 'before' / name, ROOT / 'data' / name)
            raise


if __name__ == '__main__':
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
