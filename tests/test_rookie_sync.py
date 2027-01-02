"""Rookie prices, projected NFL picks and dynasty order come from the same release."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pandas as pd
import pytest

from fit.ktc import asof
from fit.ktc.sync_rookies import check_fixed
from tools import prospect_path
from tools import rookie_sync as sync
from tools.copy_redux import slots

DATA = sync.ROOT / 'data'
CURRENT = sync.ROOT / 'fit/ktc/current'


def book():
    return json.loads((CURRENT / 'pick_values.json').read_text())


@pytest.mark.parametrize('key', ['sf', '1qb'])
def test_annual_curves_require_their_actual_simulator_inputs(tmp_path, key):
    data = shutil.copytree(DATA, tmp_path / 'data')
    entry = book()[key]
    sync.check_curve(data, key, entry)
    for name in sync.FILES:
        path = data / name
        original = path.read_bytes()
        path.write_bytes(original + b'\n')
        with pytest.raises(ValueError, match='stale rookie curves'):
            sync.check_curve(data, key, entry)
        path.write_bytes(original)
    for name in ('spots_2027', 'spots_2027_now'):
        stale = deepcopy(entry)
        stale[name][0][0] += .01
        with pytest.raises(ValueError, match='stale rookie curves'):
            sync.check_curve(data, key, stale)


@pytest.mark.parametrize('key', ['sf', '1qb'])
def test_public_identifier_checks_nfl_pick_price_and_draft_order(key):
    players = pd.read_csv(DATA / sync.FILES[0])
    ranks = pd.read_csv(DATA / sync.FILES[1])
    prices = slots(CURRENT, key)
    rows = [dict(n=p.player, p=p.pos, nfl=p.proj_pick,
                 value=round(3700 * (p.title_tep_sf if key == 'sf' else p.title_1qb), 4))
            for p in players.itertuples()]
    order = ranks[ranks['lists_' + key] > 0].sort_values('rank_' + key)
    board = dict(league=key, season=2027, rankings=rows, board=order[['player', 'pos']].values.tolist())
    fingerprint = sync.draft_sync(DATA, key, board, prices)
    board['rankings'].reverse()
    assert fingerprint == sync.draft_sync(DATA, key, board, prices)
    prices[1] += .01
    assert fingerprint != sync.draft_sync(DATA, key, board, prices)
    for field in ('nfl', 'value'):
        bad = deepcopy(board)
        bad['rankings'][0][field] += 1
        with pytest.raises(ValueError, match='disagree'):
            sync.draft_sync(DATA, key, bad, prices)
    board['board'].reverse()
    with pytest.raises(ValueError, match='disagree'):
        sync.draft_sync(DATA, key, board, prices)


def test_frozen_release_cannot_change_ownership_or_later_drafts():
    old = book()
    updated = deepcopy(old)
    next(p for p in updated['sf']['picks'] if p['season'] == 2027)['t'][0] += 1
    check_fixed(old, updated)
    updated['1qb']['picks'][0]['owner'] += 1
    with pytest.raises(ValueError, match='ownership'):
        check_fixed(old, updated)
    updated = deepcopy(old)
    updated['sf']['spots_2028'][0][2] += 1
    with pytest.raises(ValueError, match='Historical'):
        check_fixed(old, updated)


def test_check_only_rejects_stale_exports_without_overwriting(tmp_path, monkeypatch):
    data = shutil.copytree(DATA, tmp_path / 'data')
    monkeypatch.setattr(sync, 'export', lambda src, dest: shutil.copytree(src, dest / 'data'))
    path = data / sync.FILES[0]
    stale = pd.read_csv(path)
    stale.loc[0, 'proj_pick'] += 1
    stale.to_csv(path, index=False)
    saved = path.read_bytes()
    with pytest.raises(ValueError, match='Stale'):
        sync.sync(DATA, data=data)
    assert path.read_bytes() == saved
    sync.sync(DATA, data=data, write=True)
    sync.sync(DATA, data=data)


def test_weekly_context_does_not_overwrite_during_adhoc_runs(tmp_path):
    from fit.ktc.pick_values import weekly_output
    recent = tmp_path / 'prospect_recent.csv'
    output = tmp_path / 'pick_values.json'
    assert not weekly_output(output, None)
    assert not weekly_output(output, recent)
    recent.touch()
    assert weekly_output(output, recent)
    assert not weekly_output(tmp_path / 'one-off.json', recent)
    assert not weekly_output(tmp_path / 'other' / output.name, recent)


@pytest.mark.parametrize('name', ['NFL-prospect-model', 'nfl-prospect-model', 'custom checkout'])
def test_weekly_job_pricing_and_archive_use_one_source(tmp_path, monkeypatch, name):
    engine = tmp_path / 'MaxPF'
    tools = engine / 'tools'
    tools.mkdir(parents=True)
    script = shutil.copy(prospect_path.__file__, tools)
    monkeypatch.setattr(prospect_path, 'ROOT', engine)
    monkeypatch.chdir(engine)
    monkeypatch.delenv('PROSPECT_ROOT', raising=False)
    if name == 'custom checkout':
        # The shell changes directories. A relative override must be resolved first.
        (tmp_path / 'nfl-prospect-model').mkdir()
        monkeypatch.setenv('PROSPECT_ROOT', '../custom checkout')
    source = tmp_path / name
    files = [source / 'outputs' / f'{p}_players.json' for p in ('qb', 'rb', 'wr', 'te')]
    files.append(source / 'data/nfl/draft_picks.csv')
    for file in files:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(file.name)
    selected = Path(subprocess.check_output([sys.executable, '-I', script], text=True).strip())
    assert selected.is_absolute() and selected.samefile(source)
    assert sync.source_dir() == selected
    assert asof.pick_inputs() == asof.fingerprint({f.name: asof.digest(f) for f in files})


def test_invalid_override_does_not_fall_back_to_a_different_board(tmp_path, monkeypatch):
    monkeypatch.setattr(prospect_path, 'ROOT', tmp_path / 'MaxPF')
    (tmp_path / 'NFL-prospect-model').mkdir()
    monkeypatch.setenv('PROSPECT_ROOT', str(tmp_path / 'missing'))
    assert sync.source_dir() == tmp_path / 'missing'


def test_cli_can_auto_detect_only_for_reads(tmp_path, monkeypatch):
    monkeypatch.setenv('PROSPECT_ROOT', str(tmp_path))
    seen = []
    monkeypatch.setattr(sync, 'sync', lambda source, write: seen.append((source, write)))
    sync.main([])
    with pytest.raises(SystemExit, match='2'):
        sync.main(['--write'])
    explicit = tmp_path / 'explicit'
    sync.main(['--write', str(explicit)])
    assert seen == [(tmp_path, False), (explicit, True)]


def test_multiple_distinct_checkouts_require_an_explicit_choice(tmp_path, monkeypatch):
    monkeypatch.setattr(prospect_path, 'ROOT', tmp_path / 'MaxPF')
    monkeypatch.delenv('PROSPECT_ROOT', raising=False)
    upper = tmp_path / 'NFL-prospect-model'
    lower = tmp_path / 'nfl-prospect-model'
    upper.mkdir()
    if lower.exists():  # Both spellings already refer to one checkout.
        assert sync.source_dir().samefile(upper)
        return
    lower.mkdir()
    with pytest.raises(ValueError, match='PROSPECT_ROOT'):
        sync.source_dir()
    monkeypatch.setenv('PROSPECT_ROOT', str(lower))
    assert sync.source_dir() == lower
