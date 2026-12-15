import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import damage_adaptive as a


class AdaptiveTests(unittest.TestCase):
    def test_ceiling_never_enlarges(self):
        self.assertEqual(a.ceiling(610),1.)
        self.assertEqual(a.ceiling(305),1.)
        self.assertEqual(a.ceiling(61),.2)
        for span in [0,-1,np.nan]:
            with self.assertRaises(ValueError):
                a.ceiling(span)

    def test_move_paint_to_thin_region_without_inflating_total(self):
        def layer(i):
            return np.array([i]),np.tile([.24,.47,1.],(1,3)).astype(np.float32)
        labels = np.repeat([0,1],6)
        base = [layer(6),layer(7)]
        choices = [layer(1),layer(1),layer(7)]
        keep,add = a.balance(base,choices,labels,{0})
        self.assertEqual(keep,[0])
        self.assertEqual(add,[0])

    def test_no_donor_removed_when_replacement_impossible(self):
        ids = np.array([4,5])
        base = [(ids,np.full((2,9),.7))]
        self.assertEqual(a.balance(base,[],np.repeat([0,1],4),set()),([0],[]))

    def test_unmeasured_never_counts_as_thin(self):
        np.testing.assert_array_equal(a.classify([0.25,1.,np.inf],.5),[0,1,2])

    def test_full_collision_retries_an_alternate(self):
        def layer(i):
            return np.array([i]),np.tile([.24,.47,1.],(1,3)).astype(np.float32)
        labels = np.repeat([0,1],6)
        base = [layer(6),layer(7)]
        keep,add,rejected = a.checked_balance(base,[layer(1),layer(2)],labels,{0},
                                               base+[layer(6),layer(2)],12)
        self.assertEqual(keep,[0])
        self.assertEqual(add,[1])
        self.assertEqual(rejected,[0])

    def test_pixel_check_closes_heavy_shortfall_without_reusing_marks(self):
        canvas = np.zeros((100,9),np.float32)
        canvas[:15,2] = 1.
        def layer(i):
            return np.array([i]),np.ones((1,9),np.float32)
        self.assertEqual(a.top_up(canvas,[layer(1),layer(22),layer(30)],[0,1,2]),[1])
        self.assertEqual(a.top_up(canvas,[layer(1)],[]),[])
