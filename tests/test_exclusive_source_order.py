"""Full vertex payload, never counts alone. No device needed."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import source_order as order


class Order(unittest.TestCase):
    def test_splits_and_merges(self):
        self.assertEqual([(0,0,0,3),(0,1,0,3),(1,1,3,3)],
                         order.correspond([[1,2,3,3,4,1],[3,5,1]],[[1,2,3],[3,4,1,3,5,1]]))

    def test_swapped_partial_missing_and_ambiguous(self):
        one=[[1,2,3],[4,5,6]]
        for source,translated in ((one,one[::-1]),(one,[[1,2,3,4,5,7]]),
                                   (one,[[1,2],[3,4,5,6]]),(one,one[:1]),(one[:1],one),
                                   (one,[]),([],[]),([[1,2,3],[1,2,3]],[[1,2,3,1,2,3]])):
            with self.subTest(translated=translated),self.assertRaises(ValueError):
                order.correspond(source,translated)
