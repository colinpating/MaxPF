"""No live feeds. The same simulated season must carry through to the right roster."""
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch

import numpy as np
import pandas as pd

from fit import five_seasons as f
from maxpf import nextseason as ns, sim
from maxpf.lineup import parse_slots


def league(sf=True):
    starters = ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "FLEX"]
    starters += ["FLEX", "SUPER_FLEX"] if sf else ["DEF", "K"]
    schedule = NS(playoff_rounds=[[15], [16], [17]], median_win=False,
                  division=None, fifth_winner_first=True)
    return NS(teams=[sim.Team(i+1, str(i)) for i in range(12)], sim=schedule, season=2026,
              picks={(2028, 1, 3): 1}, draft_rounds=5, draft_type="linear",
              reg_end=14, playoff_teams=6, slots=parse_slots(starters), raw=[],
              format={"superflex": sf, "tep": sf}, M_now={}, M=dict(QB=17., RB=10., WR=10., TE=8.),
              waiver_next=dict(QB=13., RB=7., WR=6., TE=5.))


class Synthetic:
    def __init__(self, sf):
        self.classes = f.class_templates("sf" if sf else "1qb")
        self.ppg = np.arange(1, 21).reshape(4, 5)
        self.games = np.full((4, 5), 12)

    def match(self, pos, source, level, games, attribute, random):
        return (random * 4).astype(int)


class FiveSeasons(TestCase):
    def test_year_one_is_identical_and_five_titles_are_awarded(self):
        board = pd.read_csv(f.ROOT / "data/rookies_2027.csv")
        own = pd.read_csv(f.ROOT / "data/prospect_model_2027.csv")
        slot = np.random.default_rng(13).permuted(np.tile(np.arange(1, 13), (18, 1)), axis=1)
        for sf in [False, True]:
            L = league(sf)
            with patch.object(ns, "next_inputs", return_value=({}, [])):
                players = ns.build(L, slot, board, seed=2, me=1, own=own)[0]
            ref = ns.simulate_next(L, players, len(slot), seed=2, batches=2)
            paths = f.roll(L, slot, board, own, 1, Synthetic(sf), 2, 2, players)
            for name in ["maxpf", "place", "playoffs", "slot"]:
                np.testing.assert_array_equal(getattr(ref, name), getattr(paths, name)[:, 0])
            self.assertEqual(paths.place.shape, (18, 5, 12))
            self.assertTrue((paths.playoffs.sum(axis=2) == 6).all())
            self.assertAlmostEqual(sum(paths.summary(i)["expected_titles"] for i in range(12)), 5)
            np.testing.assert_array_equal(f.compare(paths, paths, 1, 2)["change"], np.zeros(8))

    def test_multiple_titles_are_one_winning_path(self):
        place = np.array([[[1], [1], [1], [2], [2]], [[2], [2], [2], [2], [2]]])
        s = f.Paths(None, place, place < 7, np.zeros_like(place)).summary(0)
        self.assertEqual(s["at_least_one"], .5)
        self.assertEqual(s["expected_titles"], 1.5)

    def test_original_pick_follows_finish_then_traded_right(self):
        L = league()
        swap = np.arange(1, 13)
        slot = np.stack([swap, swap[::-1]])
        boards = (np.zeros((1, 60), int), np.arange(60)[None])
        class Ordered:
            def integers(self, high, size):
                return np.zeros(size, int)

            def standard_normal(self, shape):
                return np.zeros(shape)
        _, pick = f.future_draft(L, slot, boards, Ordered())
        np.testing.assert_array_equal(pick[:, 3], [3, 8])
        np.testing.assert_array_equal(pick[:, 15], [15, 20])
        self.assertEqual(f.rights(L, 2028)[3], 1)
        self.assertEqual(f.rights(L, 2029)[3], 3)
        with self.assertRaises(ValueError):
            f.future_draft(L, np.ones_like(slot), boards, Ordered())

    def test_trade_moves_both_assets_without_mutating_baseline(self):
        L = league()
        p = sim.Player("id", "Example", "WR", "X", 6, 12., .3, 1)
        other, players = f.offer(L, [p], 1, "id", 2028, 1, 3)
        self.assertEqual((players[0].owner, other.picks[2028, 1, 3]), (1, 6))
        self.assertEqual((p.owner, L.picks[2028, 1, 3]), (6, 1))
        for key in [(2027, 1, 1), (2028, 1, 0), (2032, 1, 1), (2028, 6, 1)]:
            with self.assertRaises(ValueError):
                f.offer(L, [p], 1, "id", *key)

    def test_week_one_cannot_see_realized_scoring(self):
        def run(rate):
            return f.weekly(np.array([[1]]), np.array([[rate]]), np.array([[16]]),
                            np.array([[9.]]), {"RB": 10}, np.random.default_rng(16), 17)
        low, before, _ = run(3.)
        high, after, _ = run(16.)
        i = np.flatnonzero(before[0, 0])[0]
        self.assertEqual(before[0, 0, i], 9.)
        self.assertEqual(after[0, 0, i], 9.)
        self.assertFalse(np.array_equal(low, high))

    def test_one_trajectory_includes_missed_season_and_return(self):
        history = Synthetic(True)
        history.games[2, 2] = 0
        path = f.Assets(np.array([0]), np.array([[2]]), np.array([[2]]), 1,
                        np.ones((1, 1)), np.zeros((1, 1)))
        self.assertEqual([path.levels(history, y)[1].item() for y in (2, 3, 4)], [12, 0, 12])
        self.assertEqual(path.levels(history, 4)[0].item(), 14)
