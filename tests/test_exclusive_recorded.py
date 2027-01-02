"""Use recorded pose identities and checked source intervals at full resolution."""
import struct
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import recorded_operations as r


class Recorded(unittest.TestCase):
    def test_source_requires_one_then_both_and_a_real_turnover(self):
        batch=[(6,[1]),(16,[1,2]),(964,[1,2]),(1922,[1,2]),(2292,[3]),
               (2394,[3,4]),(2960,[3,4]),(3628,[3,4])]
        self.assertEqual(batch,r.selection(batch,1922,2))
        for exchange in [[(16,[1,2])]+batch[1:],batch[:4]+[(2292,[2])]+batch[5:],
                         batch[:5]+[(2394,[4,4])]+batch[6:],batch[:6],batch[::-1]]:
            with self.assertRaises(ValueError):
                r.selection(exchange,1922,2)

    def test_each_projection_must_match_a_visible_typed_mesh(self):
        vertices=[struct.pack('<4fII2f',1.,2.,.8,1.,0xff112233,0,1.,1.)]*3
        self.assertEqual(96,len(r.serialize(vertices)))
        for bad in [vertices[:2],[],[b'b']*3,[b'\xff'*32]*3]:
            with self.assertRaises(ValueError):
                r.serialize(bad)

    def test_pixel_difference_is_ordered_and_must_include_depth(self):
        r.compare('full',(0,0,0,0),(0,0,0,0))
        r.compare('plain',(20,10,0,0),(5,10,0,0))
        r.compare('selective',(20,10,0,0),(5,10,0,0))
        r.compare('after',(0,0,10,5),(0,0,10,5))
        for case in [('selective',(0,0,0,0)),('plain',(1,0,0,0)),
                     ('selective',(5,1,0,1)),('after',(0,1,12,12))]:
            with self.assertRaises(ValueError):
                r.compare(*case,(0,0,1,1))


if __name__=='__main__':
    unittest.main()
