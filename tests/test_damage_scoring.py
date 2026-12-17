import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
from score_damage_thresholds import footprint,measure,apply_visibility


class ScoreTests(unittest.TestCase):
    def test_full_coverage_and_duplicate_triangles(self):
        uv=np.array([[[0.,0],[1,0],[1,1]],[[0,0],[0,1],[1,1]]])
        uv=np.repeat(uv,2,axis=0)
        coverage=footprint(np.dstack([uv,np.zeros(uv.shape[:2])]),uv,1.)
        self.assertTrue(np.allclose(coverage,0))
        self.assertEqual(measure(coverage,np.ones_like(coverage),np.ones_like(coverage))['score'],100)

    def test_missing_bright_half_costs_more(self):
        alpha=np.ones((4,4))
        brightness=np.array([[0,0,1,1]]*4)
        field=brightness-1
        good=measure(field,alpha,brightness)
        bad=measure(field[:,::-1],alpha,brightness)
        self.assertEqual(good['lost'],.5)
        self.assertGreater(good['score'],bad['score'])
        self.assertGreater(good['cut'],0)

    def test_screen_penalty(self):
        a=dict(score=100,width=10)
        apply_visibility(a,[(2,10,[1,0,0]),(0,12,[0,1,0])])
        self.assertLess(a['score'],100)
        self.assertEqual(a['direction'],[1,0,0])

    def test_local_stretch_penalizes_painted_slivers_only(self):
        from damage_stretch import assess
        def penalty(weight,light):
            return assess(np.ones(2),np.array([1.,16.]),np.array([99.,weight]),
                          np.array([0.,light]))['penalty']
        self.assertEqual(penalty(0,0),0)
        self.assertGreater(penalty(1,0),25)
        self.assertGreater(penalty(.2,.2),penalty(.2,0))
        self.assertLess(penalty(.0001,0),.01)
        self.assertGreater(penalty(50,0),penalty(1,0))
