import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import damage_retry as dr


class RetryTests(unittest.TestCase):
    def test_visible_ink_weight(self):
        self.assertEqual(dr.score([1,100],[100,0]),0)
        self.assertAlmostEqual(dr.score([1,10],[97,3]),.03)
        self.assertAlmostEqual(dr.score([1,10,10],[97,1,2]),.03)

    def test_no_paint_is_not_success(self):
        self.assertEqual(dr.score([1],[0]),1)

    def test_rigid_rotation_keeps_size(self):
        xy = np.array([[0.,0],[1.,0],[.3,1.]])
        after = dr.pose({0:xy},[.1,.1],90,[.2,0])[0]
        np.testing.assert_allclose(np.linalg.norm(np.diff(after,axis=0),axis=1),
                                   np.linalg.norm(np.diff(xy,axis=0),axis=1))


    def test_decisions(self):
        self.assertFalse(dr.needs_retry(dict(bad=.003,severe=0)))
        self.assertTrue(dr.needs_retry(dict(bad=.29,severe=.26)))
        self.assertTrue(dr.needs_retry(dict(bad=.04,severe=.03)))

    def test_keeps_a_crossing_and_rejects_empty_art(self):
        good = dict(bad=0,severe=0,coverage=[.1,.2,.6],pairs=[(1,2)],jump=0,folds=0,open_ink=0)
        initial = dict(good,bad=.4,coverage=[.2,.4,1.])
        self.assertIsNotNone(dr.rank(initial,good,0))
        for patch in [dict(pairs=[]),dict(pairs=[(3,4)]),dict(coverage=[0,0,.01]),
                      dict(jump=1),dict(folds=3),dict(bad=.3)]:
            self.assertIsNone(dr.rank(initial,dict(good,**patch),0))


    def test_affected_part_cannot_be_abandoned(self):
        initial = dict(pairs=[(1,2),(2,3)],target=1,coverage=[0,0,1])
        candidate = dict(bad=0,severe=0,coverage=[0,0,.7],pairs=[(2,3)],
                         jump=0,folds=0,open_ink=0)
        self.assertIsNone(dr.rank(initial,candidate,0))
        candidate['pairs'] = [(1,2)]
        self.assertIsNotNone(dr.rank(initial,candidate,0))

    def test_overlap_distinguishes_opposite_side(self):
        a = {1:np.array([1.,.5])}
        self.assertEqual(dr.overlap(a,{2:a[1]}),0)
        self.assertEqual(dr.overlap(a,a),1)
        self.assertEqual(dr.overlap(a,{}),0)

    def test_no_acceptable_retry_retains_original(self):
        from unittest.mock import patch, Mock
        samples = Mock()
        samples.skin.joins = []
        samples.measure.return_value = dict(coverage=[0,0,1],bad=.4,severe=.3)
        mark = dict(region=0,uv={0:np.eye(3,2)})
        def rejected(*args,**kwargs):
            return dict(pairs=[],jump=0,folds=0,open_ink=0),mark['uv']
        with patch('damage_exterior.assess',side_effect=rejected):
            result,first,last = dr.retry(samples,mark,10.)
        self.assertFalse(result['changed'])
        self.assertIs(first,last)
        self.assertEqual(result['attempts'],15)
