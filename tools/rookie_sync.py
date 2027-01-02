"""Keep the exported rookie inputs, both price curves and both public boards together."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import consensus_board
from tools.prospect_path import source_dir

YEAR = 2027
FILES = (f'prospect_model_{YEAR}.csv', f'rookies_{YEAR}.csv', f'rookies_{YEAR}_consensus_sources.csv')


def order(board, key):
    ranked = board[board[f'lists_{key}'] > 0].sort_values(f'rank_{key}')
    return ranked[['player', 'pos']].values.tolist()


def export(source, destination):
    """Rebuild both feeds together. The caller supplies an empty staging directory."""
    subprocess.run([sys.executable, '-I', str(ROOT / 'tools/export_rookies.py'),
                    str(source), str(YEAR), str(destination / 'data' / FILES[0]), '--strict'], check=True)
    board = consensus_board.main(YEAR, destination)
    mocks = json.loads((source / 'outputs/rookie_mocks.json').read_text())['rows']
    for key, fmt in [('sf', 'superflex'), ('1qb', '1qb')]:
        rows = sorted((r for r in mocks if r['cls'] == YEAR and r['format'] == fmt), key=lambda r: r['n'])
        if not rows or order(board, key) != [[r['player'], r['pos']] for r in rows]:
            raise ValueError(f'{key}: rookie order differs from the prospect model')


def sync(source, *, write=False, data=ROOT / 'data'):
    with tempfile.TemporaryDirectory() as tmp:
        export(source, Path(tmp))
        for name in FILES:
            rebuilt, current = Path(tmp) / 'data' / name, data / name
            if write:
                shutil.copyfile(rebuilt, current)
            elif not current.exists() or current.read_bytes() != rebuilt.read_bytes():
                raise ValueError(f'Stale {name}. Follow tools/ROOKIE_SYNC.md to rebuild inputs and pick prices together.')


def digest(payload):
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def curve_id(data, key, book):
    """Bind the actual ordered simulator inputs to the resulting annual slot vectors."""
    inputs = [hashlib.sha256((Path(data) / name).read_bytes()).hexdigest() for name in FILES]
    return digest([YEAR, key, inputs, book['spots_2027'], book['spots_2027_now']])


def check_curve(data, key, book):
    if book.get('rookie_curve') != curve_id(data, key, book):
        raise ValueError(f'{key}: stale rookie curves. Rebuild with fit/ktc/sync_rookies.py or refresh.sh.')


def draft_sync(data, key, board, slots):
    """Canonical identity shared with the hub. NFL pick, dollar value and dynasty order are distinct."""
    players = pd.read_csv(data / FILES[0])
    ranks = pd.read_csv(data / FILES[1])
    field = 'title_tep_sf' if key == 'sf' else 'title_1qb'
    expected = sorted([[r.player, r.pos, round(float(r.proj_pick) * 1000), round(getattr(r, field) * 3700 * 10000)]
                       for r in players.itertuples()])
    actual = sorted([[r['n'], r['p'], round(float(r['nfl']) * 1000), round(r['value'] * 10000)] for r in board['rankings']])
    sequence = [row[:2] for row in board['board']]
    if (board['league'] != key or board['season'] != YEAR or expected != actual
            or order(ranks, key) != sequence or len(slots) != 60):
        raise ValueError(f'{key}: public rookie board and MaxPF disagree. Rebuild both before publishing.')
    return digest([YEAR, actual, sequence, [round(v * 100) for v in slots]])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?', help='prospect checkout (default: PROSPECT_ROOT or sibling)')
    parser.add_argument('--write', action='store_true', help='replace CSV inputs using an explicit source')
    args = parser.parse_args(argv)
    if args.write and args.source is None:
        parser.error('--write requires an explicit source checkout')
    try:
        source = args.source.expanduser().resolve() if args.source is not None else source_dir()
    except ValueError as exc:
        parser.error(str(exc))
    sync(source, write=args.write)


if __name__ == '__main__':
    main()
