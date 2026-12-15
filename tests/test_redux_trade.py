"""Offline checks for the optional Redux trade comparison."""
from types import SimpleNamespace
from unittest import TestCase

import numpy as np

from fit import five_seasons as f, redux_trade as trade


class ReduxTrade(TestCase):
    def setUp(self):
        names = ["A", "B", "C"]
        self.league = SimpleNamespace(teams=[SimpleNamespace(name=s) for s in names],
                                      picks={(2027, 2, 2): 0}, season=2026, draft_rounds=4)
        self.request = dict(version=1, league="sf", team=0, partner=1, teams=names,
                            years=list(range(2027, 2032)), give=[["PICK", 2027, 2, 2]],
                            get=[["WR", "Player"], ["PICK", 2028, 1, 1]])
        self.players = [f.sim.Player("pid", "Player", "WR", "SEA", 1, 10, .3, 1)]
        for pos in ("QB", "TE"):
            self.players.append(f.sim.Player(pos, "Pick", pos, "ROOKIE.2.2", 0, 10, .3, 1,
                                             draws=np.ones(2)))

    def test_two_for_one(self):
        league, roster = trade.apply(self.request, "sf", self.league, self.players)
        self.assertEqual([p.owner for p in self.players], [1, 0, 0])
        self.assertEqual([p.owner for p in roster], [0, 1, 1])
        self.assertEqual(self.league.picks, {(2027, 2, 2): 0})
        self.assertEqual(league.picks, {(2027, 2, 2): 1, (2028, 1, 1): 0})
        self.assertIs(roster[1].draws, self.players[1].draws)

    def test_reject_invalid_sides_and_changed_owners(self):
        for change in [dict(league="1qb"),dict(team=1),dict(get=[]),dict(give=[["WR","Player"]]),
                       dict(get=[["WR","Player"]]*2),dict(get=[["PICK",2027,2,2]]),
                       dict(give=[["PICK",2029,1,0]]),dict(get=[["WR","Unknown"]])]:
            with self.assertRaises(ValueError):
                trade.apply({**self.request, **change}, "sf", self.league, self.players)

    def test_path_probability_and_paired_error(self):
        def paths(wins):
            place = np.where(np.array(wins)[:, :, None], 1, 2)
            return f.Paths(None, place, place < 7, None)
        no = [0]*5
        repeat = [1,1,0,0,0]
        base = paths([repeat, no, no, no])
        alt = paths([repeat, repeat, no, no])
        result = trade.report(self.request, base, alt, 2, 1)
        self.assertEqual(result["before"], [.25,.25,0,0,0,.25])
        self.assertEqual(result["after"], [.5,.5,0,0,0,.5])
        self.assertAlmostEqual(result["se"][-1],.25)
        with self.assertRaises(ValueError):
            trade.report(self.request, base, alt, 3, 1)

    def test_selected_team_and_a_repeat_champion(self):
        # Team 1 wins twice on one path, then once on both in the alternative.
        def paths(winners):
            place = np.where(np.array(winners)[:, :, None] == np.arange(3), 1, 2)
            return f.Paths(None, place, place < 7, np.zeros_like(place))
        before = paths([[1,1,0,0,0], [2,2,0,0,0]])
        after = paths([[1,2,0,0,0], [2,1,0,0,0]])
        request = {**self.request, "team": 1, "partner": 0,
                   "give": self.request["get"], "get": self.request["give"]}
        result = trade.report(request, before, after, 2, 1)
        self.assertEqual(result["before"], [.5,.5,0,0,0,.5])
        self.assertEqual(result["after"], [.5,.5,0,0,0,1.])
        self.assertEqual(result["before"][:5], before.summary(1)["title_by_year"])
        self.assertEqual(result["after"][-1], after.summary(1)["at_least_one"])
