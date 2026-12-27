"""The schedule comparison is paired and cannot change live prices."""
import json

import numpy as np
import pandas as pd
import pytest

from fit.ktc import schedule_shadow as shadow

om = shadow.om


def test_normalization_uses_the_outcome_season_and_excludes_first_appearance():
    # The same availability fraction corresponds to different game counts.
    seasons = np.array([2020, 2020, 2021, 2021, 2021, 2027])
    games = np.array([8, 15, 8, 16, 17, 1])
    np.testing.assert_allclose(shadow.participation_target(games, seasons),
                               [.5, 1, 7 / 15, 1, 1, 0])


def test_zero_floor_preserves_each_annual_pool_and_non_nfl_rows():
    # The opportunity correction for an NFL back has already taken him to zero.
    live = np.array([[0., 20.], [10., 30.], [20., 10.], [0., 0.]])
    old = np.array([[5., 10.], [10., 30.], [25., 10.], [0., 0.]])
    new = np.array([[4., 20.], [11., 25.], [35., 12.], [0., 0.]])
    result = shadow.fixed_pool(live, old, new)
    assert result[0, 0] == 0
    assert (result >= 0).all()
    np.testing.assert_allclose(result.sum(0), live.sum(0), rtol=0, atol=1e-10)
    np.testing.assert_allclose(result[-1], live[-1])
    np.testing.assert_allclose(shadow.fixed_pool(live, old, old), live)
    np.testing.assert_allclose(result[:, 1], live[:, 1] + new[:, 1] * 50 / 57 - old[:, 1])
    with pytest.raises(ValueError, match="Invalid"):
        shadow.fixed_pool(live, old, new * np.nan)


def test_draft_leg_uses_original_position_and_ends_after_last_prior_year():
    # A prospect drafted as a TE may now play RB. Prior dollars use draft TE.
    quote = pd.DataFrame(dict(pos=['RB', 'WR'], prior_weight=[.4, np.nan]), index=['a', 'b'])
    board = pd.DataFrame(dict(player_id=['a'], pos=['TE'], draft_class=[om.NOW - 3], title_sf=[10.]))
    nfl, draft = shadow.draft_terms('sf', quote, board)
    np.testing.assert_allclose(nfl, [[.6, .6, .6, 1, 1], [1, 1, 1, 1, 1]])
    shares = json.loads((shadow.K / 'rookie_shares_sf.json').read_text())['shares']['TE']['share']
    np.testing.assert_allclose(draft[0], 37 * .4 * 10 * np.array([*shares[4:], 0, 0]))
    np.testing.assert_allclose(draft[1], 0)
    with pytest.raises(ValueError, match="universe"):
        shadow.draft_terms('sf', quote, board.iloc[:0])


def fixture():
    rows = []
    for pos in om.POS:
        for i in range(32):
            t = 2011 + i % 10
            for h in range(1, 6):
                g = (i * 7 + h * 3) % 16
                rows.append((f'{pos}{i}', pos, t, h, g, g * (3 + i % 23)))
        for i in range(2):
            for h in range(1, 6):
                rows.append((f'{pos}{i}', pos, om.NOW, h, np.nan, np.nan))
    panel = pd.DataFrame(rows, columns=['player_id', 'pos', 't', 'h', 'games', 'total50'])
    panel['total100'] = panel.total50 + panel.games * panel.pos.eq('TE')
    panel = panel.assign(g=10, prev=8, rec=2., exp=2., age=25., career=23., avail=.8, pick=50., n=19.)
    for c in ('50', '100'):
        for stem in ('now', 'last', ''):
            panel[stem + c] = 12.
    q = panel[(panel.t == om.NOW) & (panel.h == 1)].copy()
    q = q[['player_id', 'pos']].assign(method='one', prior_weight=np.nan, career_games=23.)
    q[om.YEARS] = 10.
    q = q.iloc[::-1].reset_index(drop=True)
    q.loc[len(q)] = dict(player_id='legacy', method='old')
    board = pd.DataFrame(columns=['player_id', 'pos'])
    jobs = pd.DataFrame([
        dict(player_id=f'QB{i}', h=h, medical=bool(i), retained=10 - h)
        for i in range(2) for h in range(1, 6)
    ]).set_index(['player_id', 'h'])
    return panel, q, board, jobs


@pytest.mark.parametrize("league", ["sf", "1qb"])
def test_corrected_games_only_no_future_labels_and_no_change_to_csv(league):
    panel, q, board, jobs = fixture()
    original = q.copy(deep=True)
    beta = dict.fromkeys(om.POS, 0.)
    out = shadow.paired(league, 15, q, panel, .08, beta, jobs, board)
    pd.testing.assert_frame_equal(original, q)
    assert out['week'] == 15 and out['season'] == om.NOW and out['league'] == league
    assert out['years'] == list(range(om.NOW + 1, om.NOW + 6))
    p = out['players']
    assert len(p) == 8 and 'legacy' not in p
    assert json.loads(json.dumps(out, allow_nan=False)) == out
    base = om.project(panel, league, jobs=jobs)
    for pid, row in p.items():
        np.testing.assert_allclose(row['live'], [370] * 5)
        np.testing.assert_allclose(row['par'], base.loc[pid].to_numpy())
        np.testing.assert_allclose(np.divide(row['par'], row['games']),
                                   np.divide(row['schedule_par'], row['schedule_games']))
    np.testing.assert_allclose(np.sum([r['schedule'] for r in p.values()], axis=0), 8 * 370)
    np.testing.assert_allclose(p['QB0']['schedule_games'], [9, 8, 7, 6, 5])
    np.testing.assert_allclose(p['QB0']['schedule_games'], p['QB0']['games'])
    # A medically unavailable starter has no retained job override.
    assert not np.allclose(p['QB1']['schedule_games'], p['QB1']['games'])
    # Leaking a current target into the panel cannot affect either fit.
    panel.loc[panel.t == om.NOW, ['games', 'total50', 'total100']] = 999
    assert shadow.paired(league, 15, q, panel, .08, beta, jobs, board) == out
    with pytest.raises(ValueError, match="cutoff"):
        shadow.paired(league, 15, q.assign(career_games=99.), panel, .08, beta, jobs, board)
