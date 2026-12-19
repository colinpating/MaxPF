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


def test_reject_private_labels_even_when_retrying_previous_data(tmp_path):
    a, b = desk.LEAGUES
    history = {a: [{"at": "past", "now": {"Previous label": []}}]}
    data = dict(generated="today", username="cpdodger", leagues=[
        dict(id=a, error="failed"), dict(id=b, error="failed")])
    (tmp_path / "history.json").write_text(json.dumps(history))
    with pytest.raises(ValueError, match="Unknown manager"):
        desk.public_run(data, history, tmp_path)
    history[a][0]["now"] = {"Team 1": []}
    desk.public_run(data, history, tmp_path)
    data["leagues"][0]["teams"] = ["Current label"]
    with pytest.raises(ValueError, match="public team"):
        desk.public_run(data, history, tmp_path)
