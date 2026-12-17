"""Asset-free topology, rejection and narrow-gap regression controls."""
import sys
from pathlib import Path
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/ue_wrapper'))
import qualify_wrap_skin as wrap


class WrapGeometry(unittest.TestCase):
    def test_split_preserves_order_coordinates_and_winding(self):
        v = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1]]
        t = [[0, 1, 2], [1, 0, 3], [0, 1, 4]]
        self.assertEqual(wrap.topology(v, t)['nonmanifold_edges'], [[0, 1]])
        points, faces, ids = wrap.split_fans(v, t)
        self.assertEqual([[ids[i] for i in face] for face in faces], t)
        np.testing.assert_array_equal(np.array(v)[t], np.array(points)[faces])
        self.assertEqual(wrap.topology(points, faces)['nonmanifold_edges'], [])

    def test_winding_conflict(self):
        v, t = wrap.box((0, 0, 0), (1, 1, 1))
        t[0].reverse()
        self.assertEqual(wrap.topology(v, t)['winding_conflicts'], 3)

    def test_controls(self):
        for name, v, t in wrap.controls():
            with self.subTest(name=name):
                data = wrap.topology(v, t)
                self.assertEqual(data['boundary_edges'], 4 if name == 'open' else 0)
                self.assertEqual(len(data['components']), 2 if name in ('gap', 'overlap') else 1)
                self.assertFalse(data['nonmanifold_edges'])
                self.assertFalse(data['winding_conflicts'])
                self.assertTrue(all(c['signed_volume'] < 0 for c in data['components']))
                for axis, u, w, expected in wrap.PROBES.get(name, []):
                    self.assertEqual(bool(wrap.line_hits(np.array(v)[t], axis, u, w)), expected)

    def test_removed_faces_must_be_inside_closed_surface(self):
        v, t = wrap.box((0, 0, 0), (1, 1, 1))
        sample = np.array([[.2, .2, .2], [.4, .2, .2], [.2, .3, .2]])
        values = wrap.missing_face_probes({'original_face_ids': [12, 34]}, {'source_face_ids': []},
                                          np.array([sample, sample + 2]), np.array(v)[t])
        np.testing.assert_allclose(values[12], 1)
        np.testing.assert_allclose(values[34], 0, atol=1e-10)

    def test_depth_retains_thin_foreground(self):
        points = np.array([[[0, 0, 1], [6, 0, 1], [0, 6, 1]],
                           [[0, 0, 3], [2, 0, 3], [0, 2, 3]]], float)
        depth = wrap.raster(points, 8)
        self.assertEqual(depth[1, 1], 3)
        self.assertEqual(depth[3, 1], 1)
        self.assertEqual(depth[7, 7], -np.inf)

    def test_success_return_does_not_waive_control_geometry(self):
        name, v, t = next(case for case in wrap.controls() if case[0] == 'gap')
        source = dict(units='sfc-native', metres_per_unit=wrap.METRES_PER_UNIT, packet_sha256='',
                      geometry_sha256='geom', input_sha256='source', positions=v, triangles=t,
                      **wrap.topology(v, t))
        proxy = dict(source, valid=True, compute_ok=True, error='', elapsed_seconds=.1,
                     created_boundary_edges=[], created_boundary_count=0, snap_tolerance=1e-6,
                     input_segments=[], source_face_ids=list(range(len(t))), new_edges=[],
                     coplanar_polygons=0, point_hits=0)
        self.assertTrue(wrap.qualify(name, source, proxy, None)['passed'])
        proxy['positions'] = [position[:] for position in v]
        for xyz in proxy['positions'][8:]:
            xyz[0] -= .00008
        result = wrap.qualify(name, source, proxy, None)
        self.assertFalse(result['passed'])
        self.assertFalse(result['probes'][1]['passed'])

    def test_actual_cross_part_adjacency_does_not_depend_on_engine_tracking(self):
        v=[[0,0,0],[1,0,0],[0,1,0],[1,1,0]];t=[[0,1,2],[1,3,2]]
        source=dict(units='sfc-native',metres_per_unit=wrap.METRES_PER_UNIT,
                    packet_sha256='',geometry_sha256='geom',input_sha256='source',
                    positions=v,triangles=t,**wrap.topology(v,t))
        source['component_ids']=[0,1]
        proxy=dict(source,valid=True,compute_ok=True,error='',elapsed_seconds=0,
                   created_boundary_edges=[],created_boundary_count=0,snap_tolerance=1e-6,
                   input_segments=[],source_face_ids=[0,1],new_edges=[],point_hits=0)
        report=wrap.qualify('adjacency-fixture',source,proxy,None)
        self.assertEqual(len(report['new_joins']['0-1']),1)
        self.assertEqual(report['engine_tracked_cross_joins'],{})

    def test_stale_or_invalid_output_fails_closed(self):
        source = dict(units='sfc-native', metres_per_unit=wrap.METRES_PER_UNIT, packet_sha256='',
                      geometry_sha256='geom', input_sha256='source')
        proxy = dict(source, valid=False, error='AppendTriangle face 2 returned -2')
        self.assertFalse(wrap.qualify('fixture', source, proxy, None)['passed'])
        proxy['input_sha256'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'stale proxy'):
            wrap.qualify('fixture', source, proxy, None)


if __name__ == '__main__':
    unittest.main()
