"""Offline checks for the anonymous Sleeper comparison."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from fit.peer_results import calibrate, prior_offset, table
from fit.peer_vintage import earlier
from maxpf import lineup


@pytest.fixture
def peer(tmp_path, monkeypatch):
    monkeypatch.setenv('C', str(tmp_path / 'external'))
    monkeypatch.setenv('S', str(tmp_path / 'base'))
    from fit import peer_replay
    return peer_replay


def test_peer_panel_only_uses_linked_formats_and_never_target_performance(peer):
    from fit.peer_sample import panel
    slots = ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX', 'FLEX', 'SUPER_FLEX'] + 10 * ['BN']
    def league(i, prev, year, ppr=.5, **settings):
        return dict(league_id=i, season=str(year), previous_league_id=prev, total_rosters=12,
                    roster_positions=slots, scoring_settings=dict(rec=ppr, bonus_rec_te=.5, pass_td=4),
                    settings=dict(type=2, playoff_teams=6, draft_rounds=5, playoff_week_start=15, **settings))
    d = {r['league_id']: r for r in [league('base', None, 2025), league('next', 'base', 2026),
                                     league('other', None, 2025), league('ppr', 'other', 2026, 1.),
                                     league('wrong', 'other', 2026, best_ball=1),
                                     league('unlinked', 'absent', 2026)]}
    assert panel(d, 1) == ['next']
    d['next'].update(status='abandoned', wins=0)
    d['ppr'].update(status='complete', wins=14)
    assert panel(d, 2) == ['next', 'ppr']


def test_prior_activity_distinguishes_lineup_holes_and_unique_arrivals(peer):
    weekly, stats = {}, {}
    for w in peer.WEEKS:
        weekly[w] = []
        stats[w] = {}
        for rid in range(12):
            starters = [f'{rid}-{j}' for j in range(10)]
            stats[w].update({p: {'gp': 1} for p in starters})
            bench = [f'bench{(rid + w) % 12}', f'depth{rid}-{min(w, 3)}']
            weekly[w].append(dict(roster_id=rid + 1, starters=starters, players=starters + bench))
    rows = [dict(owner_id=str(t)) for t in range(12)]
    flags = peer.activity(weekly, rows, stats, 10)
    assert flags['active'] and flags['new'] == 24 and flags['moved'] == 12
    rows[1]['owner_id'] = None
    assert not peer.activity(weekly, rows, stats, 10)['active']
    rows[1]['owner_id'] = 'replacement'
    for week in weekly.values():
        week[0]['starters'] = ['0'] * 10
    assert not peer.activity(weekly, rows, stats, 10)['managed']


def test_peer_rescoring_reoptimizes_flex_and_preserves_submitted_lineup(peer, monkeypatch):
    # Both get 1 PPR natively. At half PPR with the TE bonus the TE takes the flex.
    game = dict(players=['wr', 'te'], players_points={'wr': 4., 'te': 3.},
                starters=['wr'], points=4.)
    games = [dict(game, roster_id=t) for t in range(1, 13)]
    monkeypatch.setattr(peer, 'week', lambda i, w: games)
    monkeypatch.setattr(peer, 'positions', lambda: {'wr': 'WR', 'te': 'TE'})
    monkeypatch.setattr(peer, 'stats', lambda y: {w: {'wr': {'rec': 4}, 'te': {'rec': 3}} for w in peer.WEEKS})
    monkeypatch.setattr(peer, 'rosters', lambda i: [dict(settings=dict(ppts=56, ppts_decimal=0,
                                                                        fpts=56, fpts_decimal=0))] * 12)
    target = dict(league_id='peer', season='2025', roster_positions=['FLEX'])
    L = SimpleNamespace(season=2024, slots=lineup.parse_slots(['FLEX']), scoring=dict(rec=.5, bonus_rec_te=.5))
    result = peer.actual(target, L, [dict(players=['wr'])] * 12)
    assert np.all(result['ppts_gap'] == 0)
    assert np.all(result['starter'] == 28)
    assert np.all(result['actual'] == 42)
    assert np.all(result['winter'] == 28)


def test_offsets_are_year_balanced_and_use_neither_current_nor_same_history():
    rows = pd.DataFrame(dict(season=[2024, 2024, 2024, 2025, 2025, 2025, 2026],
                             history=[0, 0, 1, 2, 3, 4, 3], active=[True]*5 + [False, True],
                             actual=[10., 10., 30., 60., 400., 1000., 6000.],
                             variant='revised', pred=0., lo=-5., hi=5.))
    assert prior_offset(rows, 2026, omit=3) == 40
    g = calibrate(rows)
    corrected = g[(g.variant == 'offset') & (g.season == 2026)].iloc[0]
    assert (corrected.pred, corrected.lo, corrected.hi) == (40., 35., 45.)


def test_metrics_weight_histories_equally_even_with_one_missing_team():
    rows = pd.DataFrame(dict(season=2025, history=[1, 1, 2, 2, 2], variant='revised',
                             target=[10, 11, 10, 11, 12], pred=[0, 1, 10, 11, 12],
                             pferr=0., lo=0., hi=20., dispersion=3.))
    report = table(rows).iloc[0]
    assert report.err == -5. and report.rmse == 7.071 and report['rank'] == 1.


def test_earlier_inputs_do_not_use_target_scores_or_modify_base_forecast():
    L = SimpleNamespace(season=2024, M_now={'TE': 10.})
    rows = {'a': dict(gsis='x', pos='TE', n=10, hist=[]), 'b': dict(gsis='x', pos='TE', n=0, hist=[])}
    base = ({'a': dict(level=3.), 'b': dict(level=4.)}, [])
    forecast = pd.DataFrame([dict(player_id='x', season=2025, position='TE', M=8., level=8.,
                                  p_lost=.1, availability=.72)])
    (prod, _), counts = earlier(L, base, rows, forecast)
    assert earlier(L, base, rows, forecast.assign(pts_y=9000))[0][0] == prod
    assert prod['a']['level'] == 10. and prod['b']['level'] == 4.
    assert base[0]['a']['level'] == 3. and counts['matched'] == 1
