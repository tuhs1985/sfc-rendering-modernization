"""Counts, offsets and even an entire ordered callback trace are not labels."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import boundary_operations as b


class BoundaryTests(unittest.TestCase):
    def test_flip_same_source_call(self):
        owners=[dict(owner=7,revision=2,vertices=222),dict(owner=8,revision=9,vertices=231)]
        for first,index in ((False,438),(True,0)):
            at=[b.insert(owners,first,flip) for flip in (False,True)]
            self.assertEqual(sorted(at),[index,index+(216 if first else 15)])
            self.assertEqual(b.insert([dict(owner=3,revision=1,vertices=216)],first,first),216)

    def test_every_triangle_accounted_for(self):
        source=[('hull',12),('icon',6),('shield',6),('button',6)]
        self.assertEqual(b.spans(source,[9,12,9]),
                         [('hull',),('hull','icon','shield'),('shield','button')])
        for bad in ([9,12,12],[9,12,6],[9,0,12,9],[9,11,10]):
            with self.assertRaises(ValueError):
                b.spans(source,bad)
        with self.assertRaises(ValueError):
            b.spans([('hull',7),('icon',5)],[12])

    def test_read_from_actual_binding(self):
        row=b.vertices.HEADER.pack(1,3,32,2,0,0,715,-10,10)
        blob=row+bytes(range(96))
        self.assertEqual(list(b.expanded(blob)),[(3,715,-10,blob[36:])])
        for bad in (row+blob[37:],blob+b'!',b'',blob+blob,
                    b.vertices.HEADER.pack(1,3,32,2,0,0,0,-1,0)+blob[36:]):
            with self.assertRaises(ValueError):
                list(b.expanded(bad))

    def test_trusted_order_before_removal(self):
        icon=b'X'*192
        hull=b'Y'*288
        self.assertEqual(b.verify_cut(hull+icon,hull,icon,len(hull)//32),hull)
        for offset in (0,1,8,12):
            with self.assertRaises(ValueError):
                b.verify_cut(hull+icon,hull,icon,offset)
        with self.assertRaises(ValueError):
            b.verify_cut(hull+icon,hull,b'Z'*192,9)


if __name__=='__main__':
    unittest.main()
