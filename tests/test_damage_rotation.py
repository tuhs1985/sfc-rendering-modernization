import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import unittest
import numpy as np
import damage_rotation as dr


class RotationTests(unittest.TestCase):
    def test_full_circle_repeatable_and_layout_specific(self):
        turns = [dr.turns(0,i)[0] for i in range(100)]
        self.assertEqual(set(int(a//45) for a in turns),set(range(8)))
        self.assertEqual(turns,[dr.turns(0,i)[0] for i in range(100)])
        self.assertNotEqual(turns,[dr.turns(1,i)[0] for i in range(100)])

    def test_layout_seeds(self):
        from damage_spacing import placement_seeds
        self.assertEqual(placement_seeds(0),(733,734))
        self.assertEqual(len(set(sum((placement_seeds(i) for i in range(5)),()))),10)

    def test_owner_stability(self):
        pool = dr.LayoutPool(3)
        ids = [pool.assign(12,i) for i in range(4)]
        self.assertEqual(len(set(ids[:3])),3)
        self.assertEqual(ids[0],pool.assign(12,0))
        pool.retire(12,1)
        self.assertEqual(pool.assign(12,6),ids[1])
        self.assertIsNone(dr.LayoutPool(0).assign(12,2))

    def test_local_repeat_includes_half_turn(self):
        x,y,z = np.eye(3)
        near = [(0,x,x)]
        self.assertGreater(dr.penalty(0,x,x,near,1),dr.penalty(0,x,y,near,1))
        self.assertGreater(dr.penalty(0,x,-x,near,1),dr.penalty(0,x,y,near,1))
        self.assertEqual(dr.penalty(1,x,x,near,1),0)
        self.assertEqual(dr.penalty(0,5*x,x,near,1),0)

if __name__ == '__main__':
    unittest.main()
