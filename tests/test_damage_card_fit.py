import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
from damage_card_fit import fit,score_stamp
from damage_cards import Stamp


class CardFitTests(unittest.TestCase):
    def setUp(self):
        # One metre square on the left of a four by two metre transparent card.
        self.local=np.array([[[-2.,-1.],[-1.,-1.],[-1.,0.]],
                             [[-2.,-1.],[-1.,0.],[-2.,0.]]])
        self.xyz=np.pad(self.local,((0,0),(0,0),(0,1)))
        tiers=[]
        for density in [1,2,3]:
            p=np.zeros((2*density,4*density,8))
            p[:density,:density,3]=1
            tiers.append(p)
        self.stamp=Stamp(4,2,tiers)

    def test_measures_paint_not_empty_rectangle(self):
        stats=score_stamp(self.stamp,self.xyz,self.local,[],1)
        np.testing.assert_allclose(stats,[[1,1,0]]*3)
        local,meta=fit(self.stamp,self.xyz,self.local,[],1)
        self.assertEqual(meta['angle'],0)
        np.testing.assert_allclose(local,self.local)

    def test_distinct_surface_does_not_inflate_coverage(self):
        stats=score_stamp(self.stamp,np.vstack([self.xyz,self.xyz+1]),
                          np.vstack([self.local,self.local]),[],1)
        np.testing.assert_allclose(stats,[[1,1,1]]*3)

    def test_reject_unusable_placement_and_empty_art(self):
        self.assertIsNone(fit(self.stamp,self.xyz,self.local,[],1,lambda local:False))
        for tier in self.stamp.tiers:
            tier[:]=0
        with self.assertRaises(ValueError):
            score_stamp(self.stamp,self.xyz,self.local,[],1)
