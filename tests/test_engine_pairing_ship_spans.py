"""Offline geometry consistency is weaker than identity."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))


class TestShipSpans(unittest.TestCase):
    def setUp(self):
        import review_ship_spans as spans
        self.s=spans
        self.a=spans.Signature(12,frozenset((6,)),frozenset((3,6)))
        self.b=spans.Signature(15,frozenset(),frozenset((6,)))
        self.draws=[(6,0x18000),(6,0x438001),(6,0x538001),
                    (3,0x539187),(3,0x539187),(3,0x539187),(3,0x539187),
                    (15,0x18001),(6,0x19187),(9,0x19187),(6,0x53110b)]

    def test_order_independent_and_extra_translator_splits_allowed(self):
        observed=self.s.pairs(self.draws)
        self.assertEqual(observed[0].primary,frozenset((3,6,9)))
        self.assertEqual(self.s.compare({7:self.b,3:self.a},observed),
                         ('consistent',{3:0,7:1}))
        self.assertEqual(self.s.compare({3:self.a},observed),('unmatched',{3:0}))

    def test_wrong_material_boundary_with_correct_totals_is_rejected(self):
        self.draws[3:5]=[(6,0x539187)]
        observed=self.s.pairs(self.draws)
        self.assertEqual(self.s.compare({3:self.a,7:self.b},observed),('unmatched',{7:1}))

    def test_ambiguous_owners_and_repeated_blocks_never_resolved_by_order(self):
        for observed in ([self.a],[self.a,self.a]):
            self.assertEqual(self.s.compare({2:self.a,4:self.a},observed),('ambiguous',{}))
        self.assertEqual(self.s.compare({2:self.a},[self.a,self.a]),('ambiguous',{}))

    def test_reject_interleaving_truncation_bad_counts_and_wrong_roles(self):
        for draws in (self.draws[:3],self.draws[:3]+[(6,0x53110b)]+self.draws[3:],
                      self.draws[:2]+[(7,0x18001)]+self.draws[3:],
                      self.draws[:2]+[(9,0x18001)]+self.draws[3:],
                      self.draws[:2]+[(6,0x80018001)]+self.draws[3:],
                      self.draws[3:],[],[(6,0x18000)]):
            with self.assertRaises(ValueError):
                self.s.pairs(draws)

    def test_facing_uses_local_eye_and_culls_before_material_changes(self):
        a=np.array([[0.,0,1]]*4)
        normals=np.array([[0.,0,-1],[0.,0,1],[0.,0,-1],[0.,0,-1]])
        layers=np.array([[7,8,7,10],[3,4,5,5]])
        self.assertEqual(self.s.predict((a,normals,layers),np.eye(4)),
                         self.s.Signature(9,frozenset((6,)),frozenset((3,))))
        translated=np.eye(4)
        translated[2,3]=-3
        self.assertEqual(self.s.predict((a,normals,layers),translated).count,3)
        for bad in (np.zeros((4,4)),np.full((4,4),np.nan)):
            with self.assertRaises(ValueError):
                self.s.predict((a,normals,layers),bad)

    def test_wrong_thread_or_late_asset_is_not_a_same_frame_candidate(self):
        mesh=dict(header=(0,0,0,0,31,90,8))
        for who,thread,frame in [(32,90,8),(31,90,7),(31,91,8)]:
            with self.assertRaises(ValueError):
                self.s.check_source(mesh,who,thread,frame)
        self.s.check_source(mesh,31,90,8)
