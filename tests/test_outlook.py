"""No network or player data required for the winter forecast checks."""
from types import SimpleNamespace

import pytest


@pytest.fixture
def sample(tmp_path, monkeypatch):
    monkeypatch.setenv('C', str(tmp_path / 'anonymous'))
    monkeypatch.setenv('S', str(tmp_path / 'source'))
    from fit.outlook import sample
    return sample


def league(i, prev, yr, sf=True):
    roles = ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX']
    slots = roles + (['FLEX', 'SUPER_FLEX'] if sf else ['K', 'DEF']) + ['BN'] * 10
    return dict(league_id=i, previous_league_id=prev, total_rosters=12, season=str(yr),
                roster_positions=slots, scoring_settings=dict(rec=.5, pass_td=4),
                settings=dict(type=2, playoff_teams=6, draft_rounds=5, playoff_week_start=15))


def test_split_before_scores_keeps_repeated_histories_together(sample):
    d = {}
    for j in range(40):
        i = str(j)
        for y in (2023, 2024, 2025):
            k = f'{i}-{y}'
            d[k] = league(k, f'{i}-{y-1}', y, j % 2)
    original = ['1-2024']
    split = sample.cohorts(d, original, ['2-2024'])
    assert '1-2024' in split['development'] and '1-2025' in split['development']
    roots = [{sample.history(i, d) for i in ids} for ids in split.values()]
    assert all(roots) and not roots[0].intersection(roots[1])
    assert '2-2022' not in set.union(*roots)
    for a in d.values():
        a.update(status='abandoned', wins=0, settings={**a['settings'], 'last_scored_leg': 0})
    assert split == sample.cohorts(dict(reversed(list(d.items()))), original, ['2-2024'])


def test_format_requires_playable_roles(sample):
    sf, one = league('a', 'b', 2026), league('c', 'd', 2026, False)
    assert sample.style(sf) == 'sf' and sample.style(one) == '1qb'
    sf['settings']['playoff_week_start'] = 14
    one['roster_positions'].remove('K')
    assert sample.style(sf) is None and sample.style(one) is None


def test_prior_specialist_pool_uses_common_scoring_and_rostered_zeros(sample, monkeypatch):
    from fit.outlook import panel
    L = SimpleNamespace(format={'superflex': True})
    assert panel.specialists(L, 'unread') is L
    from dataclasses import make_dataclass
    L = make_dataclass('Template', ['format', 'M_now', 'season', 'scoring'])(
        {'superflex': False}, dict(K=8., DEF=7.), 2025, dict(fgm=3))
    monkeypatch.setattr(panel.peer, 'positions', lambda: {'A': 'K'})
    monkeypatch.setattr(panel.peer, 'stats', lambda y: {w: {'A': {'fgm': w % 2}} for w in range(1, 15)})
    monkeypatch.setattr(panel.peer, 'week', lambda i, w: [{'players_points': {'A': 42}}])
    scored = panel.specialists(L, 'source')
    assert scored.M_now == {'K': 1.5, 'DEF': 7.}
    assert L.M_now['K'] == 8.
