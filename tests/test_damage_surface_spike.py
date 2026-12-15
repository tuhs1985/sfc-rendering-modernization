import math
import unittest

from tools.ue_wrapper.damage_surface_spike import Surface, ink_crossings


class TestScar(unittest.TestCase):
    def test_fold_across_split_material_normals_and_uv(self):
        scene = dict(positions=[[0,0,0], [1,0,0], [0,1,0], [1,0,0], [0,0,0], [0,0,1]],
                     corners=[[i, [0,0,1], [0,0]] if i<3 else [i, [0,1,0], [1,1]]
                              for i in range(6)],
                     indices=list(range(6)), groups=[{'group':1}, {'group':2}])
        s = Surface.from_scene(scene, 2)
        stamp = s.unfold(0, 3, 90)
        a,b,c = stamp.uv[0]
        d,e,f = stamp.uv[1]
        self.assertEqual((a,b), (e,d))
        self.assertAlmostEqual(math.dist(c,f)*6, 4)
        self.assertAlmostEqual(b[1]-a[1], 1/3)
        self.assertTrue(stamp.continuous)
        self.assertEqual(len(stamp.boundaries), 4)
        self.assertFalse(ink_crossings(s, stamp, lambda u,v: 0))
        self.assertIn((0,(0,1)), ink_crossings(s, stamp, lambda u,v: 1))
        self.assertEqual(len(s.unfold(0, .1).uv), 1)

    def test_planar_cycle_with_reversed_face_and_degenerate(self):
        s = Surface([(0,0,0),(1,0,0),(0,1,0),(-1,0,0),(0,-1,0)],
                    [(2,1,0),(0,2,3),(0,3,4),(0,4,1),(0,1,3)], 1)
        stamp = s.unfold(0, 2)
        self.assertTrue(stamp.continuous)
        self.assertEqual(len(stamp.uv), 4)
        self.assertLess(stamp.max_length_error_m, 1e-12)
        self.assertEqual(s.degenerate, {4})
        with self.assertRaises(ValueError):
            s.unfold(4, 1)

    def test_nonmanifold_stop(self):
        s = Surface([(0,0,0),(1,0,0),(0,1,0),(0,-1,0),(0,0,1)],
                    [(0,1,2),(0,1,3),(0,1,4)], 1)
        stamp = s.unfold(0, 2)
        self.assertEqual(stamp.ambiguous, {(0,1)})
        self.assertEqual(len(stamp.uv), 1)
        self.assertFalse(stamp.continuous)

    def test_closed_tetrahedron(self):
        s = Surface([(0,0,0),(1,0,0),(0,1,0),(0,0,1)],
                    [(0,1,2),(1,2,3),(0,2,3),(0,1,3)], 1)
        stamp = s.unfold(0, 2)
        self.assertFalse(stamp.continuous)
        self.assertTrue(stamp.cuts)
        self.assertFalse(stamp.boundaries)
        self.assertLess(stamp.max_length_error_m, 1e-12)
        self.assertGreater(max(stamp.cuts.values()), 1)

    def test_reconciliation_preserves_shared_uv_but_reports_distortion(self):
        from tools.ue_wrapper.damage_surface_spike import reconcile
        s = Surface([(0,0,0),(1,0,0),(0,1,0),(0,0,1)],
                    [(0,1,2),(1,2,3),(0,2,3),(0,1,3)], 1)
        patch = reconcile(s, s.unfold(0, 2))
        self.assertEqual(patch.uv[1][2], patch.uv[2][2])
        self.assertEqual(patch.uv[1][2], patch.uv[3][2])
        self.assertLess(patch.area_ratio[0], 0)
        self.assertTrue(patch.flipped_or_collapsed)

    def test_gradient_fit_preserves_developable_surface(self):
        from tools.ue_wrapper.damage_surface_spike import reconcile
        s = Surface([(0,0,0),(1,0,0),(0,1,0),(0,0,1)], [(0,1,2),(0,1,3)], 1)
        patch = reconcile(s, s.unfold(0, 2, 37), fit_gradients=True)
        for ratio in (*patch.edge_ratio, *patch.area_ratio):
            self.assertAlmostEqual(ratio, 1)
        self.assertFalse(patch.uncovered)
        self.assertFalse(patch.flipped_or_collapsed)
