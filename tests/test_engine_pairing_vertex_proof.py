"""Check the expanded triangle stream independently of its draw count."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))


class TestTranslatedGeometry(unittest.TestCase):
    def setUp(self):
        import review_vertices as rv
        self.r=rv
        self.a=rv.quad(2,2,50,41,.85,0xff306018)
        self.b=rv.quad(5.25,5.5,36,36,.5,0xffc82020)

    def test_same_triangle_count_and_duplicate_hulls_need_actual_primitive_order(self):
        from review_vertex_ships import match
        stream=[self.a[:3],self.a[3:]+self.b,self.a]
        spans=[self.a,self.b,self.a]
        result=match(stream,spans)
        self.assertEqual(result['joined_boundaries'],1)
        self.assertEqual(result['split_spans'],1)
        self.assertEqual(result['repeated_spans'],1)
        self.assertFalse(result['ownership_proven'])
        for broken in ([self.b,self.a,self.a],[self.a,self.b],[self.a,self.b,self.a,self.a]):
            with self.assertRaises(ValueError):
                match(stream,broken)

    def test_first_last_and_merged(self):
        for seq,mode in ((self.a+self.b,8),(self.b+self.a,9)):
            self.assertEqual(self.r.scene(0,mode)[:12],seq)
            self.r.compare([seq],seq)
            self.r.compare([seq[:6],seq[6:]],seq)

    def test_equal_count_wrong_order_position_or_colour_fails(self):
        for changed in (self.b+self.a,self.a+self.a,
                        self.a+self.r.quad(5.5,5.5,36,36,.5,0xffc82020),
                        self.a+self.r.quad(5.25,5.5,36,36,.5,0xffc82021)):
            with self.assertRaises(ValueError):
                self.r.compare([changed],self.a+self.b)
        with self.assertRaises(ValueError):
            self.r.compare([self.a],self.a+self.b)

    def test_source_receipts_must_fit_the_actual_frame_and_every_owner_range(self):
        from review_vertex_ships import route
        tags=[(42,1,3,0,6),(42,2,3,6,6),(50,1,3,0,6)]
        receipts=[(*t,0) for t in tags]
        receipts[1]=(*tags[1],1)
        receipts[2]=(*tags[2],3)
        observed=[self.a+self.a,self.a[:3],self.a[3:]]
        intervals=route(observed,tags,receipts)
        self.assertEqual(intervals,[(0,0,6,42,1,3),(0,6,6,42,2,3),
                                    (1,0,3,50,1,3),(2,0,3,50,1,3)])
        for index,field,val in [(0,0,41),(0,1,2),(1,2,4),(0,3,3),(0,4,3),(1,5,2),(1,5,0),(2,5,2)]:
            bad=[list(r) for r in receipts]
            bad[index][field]=val
            with self.assertRaises(ValueError):
                route(observed,tags,bad)
        for bad in (receipts[:-1],receipts+receipts[-1:],receipts[::-1]):
            with self.assertRaises(ValueError):
                route(observed,tags,bad)
