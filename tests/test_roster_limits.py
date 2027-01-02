"""Roster decisions are made on information available before weekly results."""
from types import SimpleNamespace

import numpy as np

from maxpf import sim
from maxpf.lineup import parse_slots
from maxpf.roster import Limits, cut, roster_masks
from maxpf.tank import gone
from tools.publish import rows_next


def player(pid, pos='WR', level=10, team='NYG', **kw):
    return sim.Player(pid, pid, pos, team, 0, level, 0, 0, miss=0., **kw)


def settings(limits, weeks, byes=None):
    return sim.Season(weeks, weeks, {}, byes or {}, 0, [], roster_limits=limits,
                      pool={pos: 10. for pos in sim.model.SUPPORTED})


def masks(players, limits, played=None, slots=('WR',), byes=None):
    if played is None:
        played = np.ones((1, len(players)), bool)
    active = np.asarray(played, bool)[None]
    s = settings(limits, list(range(1, active.shape[1] + 1)), byes)
    base = sim._base_levels(players, 0, 1)
    lost = np.array([[p.p_lost == 1 for p in players]])
    return roster_masks(players, parse_slots(slots), s, base, lost, active)


def test_real_league_limits_include_only_legal_slots():
    data = dict(roster_positions=['QB', 'WR', 'BN', 'BE', 'IR', 'TAXI'],
                settings=dict(taxi_slots=2, reserve_slots=1, taxi_years=1, reserve_allow_out=1))
    def limits():
        return Limits.from_league(data, parse_slots(data['roster_positions']))

    assert limits() == Limits(4, 2, 1, 1)
    assert limits().carry(dict(taxi=True, yexp=0))
    assert not limits().carry(dict(taxi=True, yexp=1))
    assert not limits().carry(dict(taxi=False, yexp=0))
    data['settings']['reserve_allow_out'] = 0
    assert not limits().reserve
    data['roster_positions'].append('IDP_FLEX')
    assert limits() is None


def test_cuts_respect_eligibility_exits_and_one_column_per_pick():
    # The final two columns are alternative positions of a single rookie pick.
    values = np.array([[9, 8, 7, 6, 0], [0, 8, 7, 0, 6], [0, 8, 0, 0, 0]])
    eligible = np.array([0, 0, 0, 1, 1], bool)
    active, taxi = cut(values, eligible, Limits(2, 1, 0))
    np.testing.assert_array_equal(active, [[1, 1, 0, 0, 0], [0, 1, 1, 0, 0], [0, 1, 0, 0, 0]])
    np.testing.assert_array_equal(taxi, [[0, 0, 0, 1, 0], [0, 0, 0, 0, 1], [0]*5])
    assert not (active & taxi).any()


def test_keep_dedicated_starters_and_replace_a_sale_before_using_waivers():
    ps = [player('a'), player('b', level=9), player('c', 'TE', 3), player('w', team='WAIVER')]
    for idx, want in [(None, [1, 0, 1, 0]), (0, [0, 1, 1, 0])]:
        roster = [gone(p) if i == idx else p for i, p in enumerate(ps)]
        held, _, claims = masks(roster, Limits(2, 0, 0), slots=('TE', 'WR'))
        assert held[:, 0].tolist() == [want] and not claims.any()
    held, _, claims = masks([gone(ps[0]), gone(ps[1]), *ps[2:]], Limits(2, 0, 0))
    assert held[:, 0].tolist() == [[0, 0, 1, 0]] and claims[0, 0, 3]


def test_waivers_require_room_prioritize_holes_and_end_on_return():
    ps = [player('a'), player('b', 'QB', 20, 'WAIVER'), player('c', 'WR', 4, 'WAIVER')]
    weeks = [[0, 1, 1], [0, 1, 1], [1, 1, 1], [0, 1, 1], [0, 1, 1]]
    _, _, claims = masks(ps, Limits(1, 0, 1), weeks, byes={'NYG': {4}})
    assert claims[0].tolist() == [[0, 0, 0], [0, 0, 1], [0, 0, 0], [0, 0, 0], [0, 0, 0]]
    assert not masks(ps, Limits(1, 0, 0), weeks)[2].any()
    assert not masks([ps[0], gone(ps[1]), gone(ps[2])], Limits(2, 0, 1), weeks)[2].any()


def test_taxi_can_raise_maxpf_but_never_scores_in_an_empty_starter_slot(monkeypatch):
    ps = [player('regular', level=12), player('taxi', level=7, taxi_eligible=True)]
    # First game: regular misses, second game: taxi posts an unexpected spike.
    played = np.array([[[False, True], [True, True]]])
    def availability(*_, return_lost):
        assert return_lost
        return played, np.zeros((1, 2), bool)
    monkeypatch.setattr(sim, '_availability', availability)
    monkeypatch.setattr(sim, '_scatter', lambda *_: np.array([[[1., 1.], [1., 4.]]]))
    result = sim.simulate(ps, [sim.Team(0, 'A')], parse_slots(['WR']),
                          settings(Limits(1, 1, 0), [1, 2]), n_sims=1, seed=7)
    assert result.maxpf.item() == 35 and result.pf.item() == 12


def test_next_rows_export_regular_season_started_points():
    league_row = SimpleNamespace(teams=[sim.Team(1, 'A')], picks={}, season=2026)
    res = SimpleNamespace(pf=np.array([[7.], [12.]]), maxpf=np.array([[30.], [14.]]),
                          slot_probs=lambda: np.ones((1, 1)), slot=np.ones((2, 1)),
                          playoffs=np.ones((2, 1)), place=np.ones((2, 1)))
    rows, _ = rows_next(league_row, res, res, None)
    assert rows[0]['starter_pf'] == 9.5 and rows[0]['proj'] == 22


def test_full_roster_streams_for_a_hole_without_adding_a_free_player():
    ps = [player('te', 'TE'), player('wr', level=14), player('bench', level=.3),
          player('backup', 'TE', 5, 'WAIVER'), player('other', 'QB', 14, 'WAIVER')]
    weeks = [[1, 1, 1, 1, 1], [0, 1, 1, 1, 1], [1, 1, 1, 1, 1]]
    held, _, claims = masks(ps, Limits(3, 0, 0), weeks, slots=('WR', 'TE'))
    assert claims[0, :, 3].tolist() == [False, True, False]
    assert not claims[..., 4].any()
    assert held[0, :, 2].tolist() == [True, False, True]
    assert ((held | claims).sum(axis=2) == 3).all()


def test_promotion_fills_an_opening_no_demotion_or_lookahead():
    ps = [player('a', level=15), player('b', 'RB', 12), player('backup', 'RB', 11),
          player('rookie', level=8, taxi_eligible=True)]
    weeks = [[1, 1, 1, 1], [0, 1, 1, 1], [1, 1, 1, 1]]
    limits = Limits(3, 1, 0)
    held, parked, claims = masks(ps, limits, weeks, slots=('WR', 'RB'))
    assert not claims.any()
    assert parked[0, :, 3].tolist() == [True, False, False]
    assert held[0, :, 2].tolist() == [True, False, False]
    assert ((held & ~parked).sum(2) == 3).all()
    first, taxi, _ = masks(ps, limits, weeks[:1], slots=('WR', 'RB'))
    np.testing.assert_array_equal(held[:, :1], first)
    np.testing.assert_array_equal(parked[:, :1], taxi)


def test_solo_backups_do_not_crowd_out_flex_players_and_byes_are_covered():
    ps = [player('k', 'K', 8), player('d', 'DEF', 8), player('d2', 'DEF', 7),
          player('d3', 'DEF', 6), player('wr', level=13), player('rb', 'RB', 12),
          player('depth', 'WR', 6), player('wire', 'K', 7, 'WAIVER')]
    weeks = [[1]*8, [0]+[1]*7, [1]*8]
    held, _, claims = masks(ps, Limits(5, 0, 0), weeks, slots=('K', 'DEF', 'FLEX'))
    assert held[0, 0].tolist() == [True, True, False, False, True, True, True, False]
    assert claims[0, :, 7].tolist() == [False, True, False]
    assert ((held | claims).sum(2) == 5).all()
