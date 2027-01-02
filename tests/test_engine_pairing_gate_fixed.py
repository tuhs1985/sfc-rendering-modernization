from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
from review_gate_fixed import matches


class FixedDraw(unittest.TestCase):
    def test_identity_and_pairing(self):
        rows=[[i+1,i%2,7,15]+[0]*12 for i in range(96)]
        rows[48][12:]=[10,0,7,0]
        self.assertEqual(matches(rows)['textured_full'],[24,24,23])
        for field,value in [(0,2),(1,1),(2,0),(3,7),(4,2),(5,-1),(6,256),(8,22),(14,1)]:
            bad=[list(x) for x in rows]
            bad[0][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                matches(bad)
        with self.assertRaises(ValueError):
            matches(rows[:-1])
