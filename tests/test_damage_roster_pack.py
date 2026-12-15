import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import check_damage_roster_pack as roster


class ThicknessTests(unittest.TestCase):
    def test_nearest_hit_even_with_reversed_winding(self):
        a = np.array([[0.,0,0],[1,0,0],[0,1,0]])
        tri = np.stack([a,a+[0,0,3],a[::-1]+[0,0,1]])
        points = np.array([[.2,.2,0],[.2,.2,3],[.2,.2,1]])
        distances = roster.normal_distances(tri,np.arange(3),points)
        np.testing.assert_allclose(distances,[1,2,1])

    def test_open_and_coplanar_faces_are_not_thin(self):
        a = np.array([[0.,0,0],[1,0,0],[0,1,0]])
        tri = np.stack([a,a[::-1],a+[1,1,.1]])
        self.assertTrue(np.isinf(roster.normal_distances(tri,np.array([0]),a[:1])[0]))
