import json
import pytest

from tools import desk


def test_no_discovery():
    desk.validate_config(dict(username='cpdodger', leagues=list(desk.LEAGUES)))
    for ids in ([], ['other', *desk.LEAGUES], [next(iter(desk.LEAGUES))] * 2):
        with pytest.raises(ValueError):
            desk.validate_config(dict(username='cpdodger', leagues=ids))


def test_quarantine_and_failure(tmp_path):
    reports = [dict(id=i, error='sensitive detail', updated='last good') for i in desk.LEAGUES]
    data = dict(generated='today', username='cpdodger', leagues=reports)
    with pytest.raises(ValueError):
        desk.public_run(data, {'other': []}, tmp_path)
    reports[0]['teams'] = ['1' * 19]
    with pytest.raises(ValueError):
        desk.public_run(data, {}, tmp_path)
    assert not list(tmp_path.iterdir())
    del reports[0]['teams']
    desk.public_run(data, {}, tmp_path)
    assert 'sensitive' not in (tmp_path / 'latest.json').read_text()
    for key in desk.LEAGUES.values():
        result = json.loads((tmp_path / f'desk-{key}.json').read_text())
        assert result['failed'] and result['run'] == 'last good'
        assert 'picks' not in result
