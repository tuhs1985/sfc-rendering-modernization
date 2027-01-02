"""Unknown or failed source operations invalidate attribution, never the game draw."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import accepted_operations as src


class AcceptedTests(unittest.TestCase):
    def row(self,**replace):
        r=src.Return(2,1,3,16,1,0,12,12,6,2,6,1,0,100,200)
        return r._replace(**replace)

    def test_inverse_order(self):
        self.assertEqual(src.selection(self.row(),1),[(2,6),(1,6)])
        self.assertEqual(src.selection(self.row(r0=1,r1=2),1),[(1,6),(2,6)])
        self.assertEqual(src.selection(self.row(start=6,count=6),1),[(1,6)])
        self.assertEqual(src.selection(self.row(count=6),1),[(2,6)])

    def test_incomplete_call(self):
        for patch in (dict(status=-1),dict(n1=0),dict(r0=0),dict(r0=3),dict(n0=4),
                      dict(start=3,count=12),dict(n0=0),dict(end=99),dict(first=0),
                      dict(seq=2),dict(capacity=15),dict(parts=1),dict(count=0)):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                src.selection(self.row(**patch),1)

    def test_exact_returns_per_packet(self):
        # Even with the same total, a different order or shifted cut is a different trial.
        owners=[{'vertices':222},{'vertices':6}]
        parts=src.plan(owners,False,False)
        self.assertEqual(parts,[[(1,216)],[(1,6)],[(1,6),(2,6)],[(1,6)],[(2,6)],[(2,6)]])
        self.assertEqual(src.plan(owners,False,True)[2],[(2,6),(1,6)])
        self.assertEqual(src.plan(owners,True,False)[0],[(2,6),(1,216)])
        self.assertEqual(src.plan(owners,True,True)[0],[(1,216),(2,6)])
        self.assertEqual(src.issued(parts,2),[(3,6,6),(5,0,6),(6,0,6)])
        for role in (0,3,4):
            self.assertEqual(src.issued(parts,role),[(1,0,216),(2,0,6),(3,0,12),(4,0,6),(5,0,6),(6,0,6)])
        self.assertEqual(src.issued(parts,1),[(1,0,6),(2,0,6),(3,0,6)])

    def test_missing_or_unordered_calls(self):
        for data in (b'',b'SFCBAPI1'+bytes(8),b'SFCBAPI1'+bytes([1,0,0,0,1,0,0,0])+bytes(src.ROW.size)):
            with self.assertRaises(ValueError):
                src.groups(data)

    def test_split_and_coalesced_roles(self):
        self.assertEqual(src.normalized([(2,3),(2,3),(1,9)]),[(2,6),(1,9)])
        self.assertNotEqual(src.normalized([(1,6),(2,6)]),src.normalized([(2,6),(1,6)]))
        with self.assertRaises(ValueError):
            src.normalized([(2,5)])


if __name__=='__main__':
    unittest.main()
