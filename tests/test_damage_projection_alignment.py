import copy
import unittest

from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/rendering/ue'))
from damage_projection_alignment import Mesh, qualify_alignment, qualify_piece_alignment


POINTS = ((0., 0., 0.), (2., 0., 0.), (0., 3., 0.), (0., 0., 4.))
FACES = ((0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3))


class AlignmentTests(unittest.TestCase):
    def mesh(self, points=POINTS, faces=FACES, normals=None):
        return Mesh(points, faces, normals)

    def test_reordered_vertices_faces_scale_translation_and_partitions(self):
        order = (3, 1, 0, 2)
        points = tuple(tuple((v - (5, -2, 7)[i]) / 1.25 for i, v in enumerate(POINTS[j])) for j in order)
        inverse = {j: i for i, j in enumerate(order)}
        faces = tuple(tuple(inverse[j] for j in face[1:] + face[:1]) for face in reversed(FACES))
        pieces = (self.mesh(points, faces[:2]), self.mesh(points, faces[2:]))
        before = copy.deepcopy(pieces)
        result = qualify_alignment(self.mesh(), pieces)
        self.assertTrue(result.qualified, result)
        self.assertAlmostEqual(result.scale, 1.25)
        for a, b in zip(result.translation, (5, -2, 7)):
            self.assertAlmostEqual(a, b)
        self.assertEqual(result.vertex_maps[0], order)
        self.assertEqual(result.affine, ((1.25, 0., 0., 5.), (0., 1.25, 0., -2.), (0., 0., 1.25, 7.)))
        self.assertIn('stored normals unavailable', result.limitations)
        self.assertEqual(pieces, before)

    def test_same_bounds_different_shape_rejected(self):
        extra = POINTS + ((.3, .4, .5),)
        changed = POINTS + ((.4, .4, .5),)
        self.assertFalse(qualify_alignment(self.mesh(extra), (self.mesh(changed),)).qualified)

    def test_incomplete_partition_and_duplicate_triangles_rejected(self):
        for faces in (FACES[:-1], FACES + FACES[:1]):
            self.assertEqual(qualify_alignment(self.mesh(), (self.mesh(faces=faces),)).status, 'topology_mismatch')

    def test_reversed_winding_rejected(self):
        faces = ((0, 1, 2),) + FACES[1:]
        self.assertEqual(qualify_alignment(self.mesh(), (self.mesh(faces=faces),)).status, 'winding_mismatch')

    def test_stored_normals_match_and_mismatch(self):
        normals = ((0, 0, 1),) * 4
        intact = self.mesh(normals=normals)
        self.assertTrue(qualify_alignment(intact, (intact,)).normals_verified)
        result = qualify_alignment(intact, (self.mesh(normals=((0, 0, -1),) * 4),))
        self.assertEqual(result.status, 'normal_mismatch')

    def test_invalid_nonfinite_degenerate_and_indices(self):
        cases = (self.mesh(((float('nan'), 0, 0),) + POINTS[1:]),
                 self.mesh(faces=((0, 0, 1),)), self.mesh(faces=((0, 1, 9),)),
                 self.mesh(normals=((0, 0, 0),) * 4), self.mesh((), ()))
        for mesh in cases:
            self.assertEqual(qualify_alignment(mesh, (self.mesh(),)).status, 'invalid_input')

    def test_missing_partitions_and_bad_tolerance(self):
        self.assertEqual(qualify_alignment(self.mesh(), ()).status, 'missing_relationship')
        self.assertEqual(qualify_alignment(self.mesh(), (self.mesh(),), position_tolerance=float('inf')).status, 'invalid_input')

    def test_distinct_nearby_vertices_ambiguous(self):
        points = POINTS + ((0.0000001, 0, 0),)
        result = qualify_alignment(self.mesh(points), (self.mesh(points),), position_tolerance=1e-6)
        self.assertEqual(result.status, 'ambiguous_positions')

    def test_exact_duplicate_positions_allowed(self):
        points = POINTS + (POINTS[0],)
        faces = ((4, 2, 1),) + FACES[1:]
        self.assertTrue(qualify_alignment(self.mesh(), (self.mesh(points, faces),)).qualified)

    def test_nonuniform_scale_and_rotation_explicitly_unsupported(self):
        scaled = tuple((p[0]*2, p[1], p[2]) for p in POINTS)
        rotated = tuple((-p[1], p[0], p[2]) for p in POINTS)
        for points in (scaled, rotated):
            result = qualify_alignment(self.mesh(), (self.mesh(points),))
            self.assertEqual(result.status, 'unsupported_transform')
            self.assertFalse(result.qualified)

    def test_flat_geometry_and_partial_normal_evidence(self):
        flat = self.mesh(((0, 0, 0), (1, 0, 0), (0, 1, 0)), ((0, 1, 2),))
        self.assertEqual(qualify_alignment(flat, (flat,)).status, 'unsupported_geometry')
        result = qualify_alignment(self.mesh(normals=((0, 0, 1),)*4), (self.mesh(),))
        self.assertTrue(result.qualified)
        self.assertFalse(result.normals_verified)
        self.assertIn('stored normals unavailable', result.limitations)

    def test_piece_subset_qualifies_without_relaxing_complete_api(self):
        intact = self.mesh(normals=((0, 0, 1),)*4)
        piece = self.mesh(faces=FACES[:2], normals=((0, 0, 1),)*2)
        result = qualify_piece_alignment(intact, piece)
        self.assertTrue(result.qualified, result)
        self.assertTrue(result.normals_verified)
        self.assertIn('oriented triangle subset only; complete partition coverage not established', result.limitations)
        self.assertEqual(qualify_alignment(intact, (piece,)).status, 'topology_mismatch')

    def test_piece_subset_rejects_extra_duplicate_reversed_and_wrong_normal(self):
        intact = self.mesh(normals=((0, 0, 1),)*4)
        for faces, expected in ((((0, 1, 2),), 'winding_mismatch'),
                                (FACES[:1]*2, 'topology_mismatch'),
                                (((0, 1, 2), (0, 2, 3), (0, 1, 3), (0, 2, 1), (1, 2, 3)), 'topology_mismatch')):
            result = qualify_piece_alignment(intact, self.mesh(faces=faces))
            self.assertEqual(result.status, expected)
        self.assertEqual(qualify_piece_alignment(intact, self.mesh(faces=FACES[:1], normals=((0, 0, -1),))).status,
                         'normal_mismatch')
        points = POINTS + ((.2, .3, .4),)
        self.assertEqual(qualify_piece_alignment(self.mesh(points), self.mesh(points, ((0, 1, 4),))).status,
                         'topology_mismatch')

    def test_piece_still_requires_full_position_bijection(self):
        piece = self.mesh(POINTS[:3], FACES[:1])
        self.assertEqual(qualify_piece_alignment(self.mesh(), piece).status, 'point_set_mismatch')


if __name__ == '__main__':
    unittest.main()
