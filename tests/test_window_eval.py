"""Timing, weighting, lineup and scoring checks for the research replay."""
from unittest import TestCase
import numpy as np
import pandas as pd

from fit import window_eval as w, window_trades as trades
from maxpf.lineup import parse_slots


class WindowReplay(TestCase):
    def test_candidates_end_at_origin(self):
        data = pd.DataFrame([dict(player_id="x", season=t, position="RB", week=1, pts_lg=t)
                             for t in range(2012,2025)])
        meta = pd.DataFrame([dict(player_id="x",position="RB",rookie_season=2012,
                                  birth=1990,draft_pick=10)]).set_index("player_id")
        src, observed = w.history(data,meta,2019)
        self.assertEqual(src.season.max(),2014)
        changed = data.copy()
        changed.loc[changed.season>=2020,"pts_lg"] = 1e8
        _, after = w.history(changed,meta,2019)
        np.testing.assert_array_equal(observed,after)
        self.assertEqual(np.max(observed[:,:,0]),2019)

    def test_blend_preserves_uniform_when_already_matched(self):
        rng = np.random.default_rng(4)
        a = rng.random((3,10,5))
        np.testing.assert_allclose(w.blend_weights(a,a.mean(1)),.1)
        b = w.blend_weights(a,a[:,0])
        self.assertTrue((b>=0).all())
        np.testing.assert_allclose(b.sum(1),1)
        target = a[:,0]
        residual = (b[:,:,None]*a).sum(1)-target
        self.assertTrue((np.linalg.norm(residual,axis=1) < np.linalg.norm(a.mean(1)-target,axis=1)).all())

    def test_future_performance_does_not_change_earlier_starts(self):
        a = np.ones((2,17))
        active = np.ones_like(a,bool)
        baseline,_ = w.forecast(a,active,np.ones(2))
        a[:,7:] *= 99
        changed,_ = w.forecast(a,active,np.ones(2))
        np.testing.assert_array_equal(baseline[:,:8],changed[:,:8])
        self.assertTrue((changed[:,8]>baseline[:,8]).all())

    def test_ties_and_missed_points(self):
        self.assertEqual(w.agreement(np.ones(3),np.arange(3)),.5)
        s = trades.summarize(np.array([[1,-2,0],[0,-4,1],[1,2,3],[-1,1,0]],float))
        self.assertEqual(s["n"],2)
        np.testing.assert_allclose(s["accuracy"],[.75,.5,0])
        np.testing.assert_allclose(s["weighted"],[2.5/3,1/3,0])
        np.testing.assert_allclose(s["missed_points"],[.5/3,2/3,1])

    def test_best_lineup_matches_engine_in_both_formats(self):
        rng = np.random.default_rng(29)
        for sf in [False,True]:
            slots = parse_slots(["QB","RB","RB","WR","WR","TE","FLEX","FLEX"]+
                                (["FLEX","SUPER_FLEX"] if sf else []))
            pos = np.tile(np.repeat(range(4),[3,6,7,2]),(12,1))
            for team in pos:
                rng.shuffle(team)
            scores = rng.random((6,12,18,17))*24
            got = trades.best(scores,pos,sf)
            floor = np.broadcast_to(np.array([10. if sf else 13.,5.,5.,4.])[None,None,:,None],(6,12,4,17))
            all_scores = np.concatenate([scores,floor],axis=2).reshape(6,-1,17)
            owner = np.repeat(range(12),22)
            positions = np.concatenate([pos,np.tile(range(4),(12,1))],axis=1)
            expected,_ = w.fs.lineups(slots,owner,np.tile(positions.ravel(),(6,1)),all_scores,all_scores,12)
            np.testing.assert_allclose(got,expected.transpose(0,2,1),rtol=1e-6)

    def test_superflex_starter_and_four_bench_spots(self):
        pos = np.array(["QB","QB"] + ["RB"]*8+["WR"]*6+["TE"])
        values = np.array([2,.15]+[1.]*15)
        self.assertAlmostEqual(w.lineup_value(pos,values,True),2+8+.15+1)
        self.assertAlmostEqual(w.lineup_value(pos,values,False),2+7+1)
