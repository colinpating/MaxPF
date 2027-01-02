"""The pick report and next year's rosters must play out the same draft, draw for draw."""
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch

import numpy as np
import pandas as pd

from maxpf import nextseason as ns
from maxpf.board import at_my_picks


def league(T=4, rounds=2):
    return NS(season=2026, teams=[NS(name=str(i), rid=i + 1) for i in range(T)], picks={},
              draft_rounds=rounds, format={}, raw=[], waiver_next={}, M_now={},
              M={pos: 10. for pos in ns.CORE}, reg_end=14, slots=None, playoff_teams=2,
              sim=NS(playoff_rounds=[[15], [16], [17]]))


def boards():
    names = list('ABCDEFGH')
    b = pd.DataFrame(dict(player=names, pos=['WR', 'RB', 'TE', 'QB'] * 2,
                          proj_pick=range(1, 9), rank_sf=range(1, 9), rank_1qb=range(1, 9)))
    # The old value policy wants A. The best title value depends on format.
    own = b.assign(value=10., value_tep=10., value_sf=10., value_1qb=10.,
                   title_1qb=[.01, .08, .03, .04, .05, .06, .07, .02],
                   title_tep_sf=[.01, .02, .08, .04, .05, .06, .07, .03])
    return b, own


class TestRookieDraft(TestCase):
    def test_public_board_requires_a_known_payout_column(self):
        _, legacy = boards()
        own = legacy.assign(price_unit='payout37')
        self.assertFalse(ns.payout_board(legacy, {}))
        self.assertFalse(ns.payout_board(own, {'superflex': True}))
        self.assertTrue(ns.payout_board(own, {}))
        fmt = {'superflex': True, 'tep': True}
        self.assertTrue(ns.payout_board(own, fmt))
        self.assertFalse(ns.payout_board(own.drop(columns='title_tep_sf'), fmt))
        self.assertFalse(ns.payout_board(own.iloc[:0], fmt))

    def test_report_and_projected_roster_agree_by_format_on_a_traded_pick(self):
        L = league()
        L.picks[2027, 1, 0] = 2
        slot = np.tile(np.arange(1, 5), (100, 1))
        b, own = boards()
        for fmt, name, pos in [({}, 'B', 'RB'), (dict(superflex=True, tep=True), 'C', 'TE')]:
            L.format = fmt
            first = at_my_picks(L, slot, b, own, 2)['picks'][0]
            self.assertEqual((first['fav'], first['fav_share']), (name, 1.))
            with patch.object(ns, 'next_inputs', return_value=({}, [])), \
                 patch.object(ns, 'rookie_level', side_effect=lambda pos, pick, M: (pick, 0.)):
                players, _, _ = ns.build(L, slot, b, me=2, own=own)
            group = [p for p in players if p.pid.startswith('pick2027.1.0.')]
            self.assertEqual([(p.owner, p.pos) for p in group], [(2, pos)])
            np.testing.assert_array_equal(group[0].draws, b.player.tolist().index(name) + 1)

    def test_snake_ownership_no_repeats_and_unrated_players(self):
        L = league()
        L.draft_type = 'snake'
        L.picks[2027, 2, 3] = 1
        slot = np.array([[1, 2, 3, 4], [4, 3, 2, 1]])
        b, own = boards()
        for model in [None, own.iloc[:2]]:
            draft = ns.RookieDraft(L, slot, b, model, 1, np.random.default_rng(7))
            picks = list(draft.picks())
            np.testing.assert_array_equal(picks[4][1], [3, 0])
            np.testing.assert_array_equal(picks[4][2], [1, 0])
            chosen = np.stack([pick[3] for pick in picks])
            np.testing.assert_array_equal(np.sort(chosen, axis=0), np.tile(np.arange(8)[:, None], (1, 2)))
            if model is None:
                np.testing.assert_array_equal(chosen.T, np.argsort(draft.noisy, axis=1))

    def test_trade_back_conditions_on_availability_and_keeps_earlier_picks(self):
        L = league()
        L.picks[2027, 1, 2] = 0
        b, own = boards()
        # Our first pick removes B. At 1.03, H is gone once, goes immediately once,
        # and survives two more selections twice. Everyone drafting by consensus
        # from the start would leave a different board.
        own['title_1qb'] = [.01, .09, .03, .04, .05, .06, .07, .08]
        orders = ['HACDEFBG', 'AHCDEFBG', 'ACDHEFBG', 'ACDEHFBG']
        noisy = np.array([[s.index(name) for name in b.player] for s in orders])
        ranks = np.arange(1, 9)
        slot = np.tile(np.arange(1, 5), (len(orders), 1))
        with patch.object(ns.np.random, 'default_rng') as rng:
            rng.return_value.standard_normal.return_value = (noisy - ranks) / (1.5 + .2 * ranks)
            picks = at_my_picks(L, slot, b, own, 0)['picks']
        self.assertEqual(picks[1]['fav'], 'H')
        self.assertEqual(picks[1]['fav_if_available']['2'], {'p': .667, 'n': 3})
        self.assertEqual(picks[1]['fav_if_available']['4'], {'p': 0., 'n': 3})
        self.assertNotIn('4', picks[-1]['fav_if_available'])

    def test_bye_by_pick_with_same_schedule_for_rookie_comparison(self):
        L = league()
        b, own = boards()
        slot = np.tile(np.arange(1, 5), (80, 1))
        with patch.object(ns, 'next_inputs', return_value=({}, [])):
            players, _, _ = ns.build(L, slot, b, me=1, own=own)
        keys = {p.nfl_team for p in players if p.draws is not None}
        self.assertEqual(len(keys), 8)
        seen = []

        def capture(ps, teams, slots, season, n_sims, seed):
            self.assertTrue(season.learn_starters)
            seen.append((season.byes, season.schedule))
            raise StopIteration

        with patch.object(ns, 'simulate', capture):
            for without in [False, True]:
                with self.assertRaises(StopIteration):
                    ns.simulate_next(L, players, 80, without_rookies=without)
        self.assertEqual(seen[0], seen[1])
        self.assertGreater(len(set.union(*(seen[0][0][key] for key in keys))), 1)


def test_summary_and_export_pair_rounded_endpoints_and_keep_negative_starter_gains():
    from tools.publish import rows_next
    L = league()
    scores = lambda x: np.full((2, 4), x)
    full = NS(maxpf=scores(102.06), pf=scores(99.04), slot=scores(1), place=scores(2),
              slot_probs=lambda: np.full((4, 4), .25), playoffs=scores(.5))
    base = NS(maxpf=scores(100.04), pf=scores(99.16))
    rows, _ = rows_next(L, full, base, base)
    summary = ns.summary_next(L, full, base, base).iloc[0]
    assert rows[0]['rookies'] == summary['From rookies'] == 2.1
    assert rows[0]['rookie_starter_pf'] == summary['Starter PF from rookies'] == -.2
    assert rows[0]['starter_pf_no_rookies'] == summary['Starter PF without picks'] == 99.2
    assert rows[0]['maxpf_no_rookies'] == summary['MaxPF without picks'] == 100.0
    single, _ = rows_next(L, full, base, None)
    assert single[0]['starter_pf'] == 99 and single[0]['proj'] == 102.1
    assert all(single[0][k] is None for k in ('rookies', 'rookie_starter_pf', 'starter_pf_no_rookies', 'maxpf_no_rookies'))
    assert 'From rookies' not in ns.summary_next(L, full, base)


def test_selected_rookie_without_games_costs_a_spot_only_in_the_draft_run():
    from maxpf import lineup, sim
    from maxpf.roster import Limits

    L = league(rounds=1)
    L.slots = lineup.parse_slots(['WR', 'BN'])
    L.roster_limits = Limits(2, 0, 0)
    board, _ = boards()
    slot = np.tile(np.arange(1, 5), (25, 1))
    with patch.object(ns, 'rookie_level', return_value=(3., 1.)):
        picks, _, _ = ns.build(L, slot, board, inputs=({}, []))
    for t in range(len(L.teams)):
        selected = [p for p in picks if p.owner == t and p.draft_level is not None]
        np.testing.assert_array_equal(sum(p.draft_level > 0 for p in selected), np.ones(25))
        assert all(not p.draws.any() for p in selected)
    # Every veteran plays. The selected first-round pick displaces one
    # backup at camp, including in batches where his position changes.
    ps = [sim.Player(pid, pid, 'WR', 'FA', 0, level, 0., 0, p_first=1., miss=0.)
          for pid, level in [('starter', 15.), ('backup', 7.)]] + picks
    original = sim.roster_masks
    checks = []

    def inspect(players, *args, **kwargs):
        held, taxi, claims = original(players, *args, **kwargs)
        if players[0].owner == 0:
            checks.extend(held[:, 0, 1].tolist())
        return held, taxi, claims

    with patch.object(sim, 'roster_masks', inspect):
        for without in (False, True):
            ns.simulate_next(L, ps, 25, batches=3, without_rookies=without)
    assert checks == [False] * 25 + [True] * 25
