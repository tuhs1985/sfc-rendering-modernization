import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import damage_benchmark as b


class BenchmarkTests(unittest.TestCase):
    def test_mesh_controls(self):
        mesh = b.panel(1)
        for _ in range(3):
            xyz = b.xyz_m(mesh)
            self.assertAlmostEqual(b.areas(xyz).sum(), 320**2)
            ids, weights = b.panel_hits(round((len(xyz)/2)**.5), 61)
            points = np.einsum('ij,ijk->ik', weights, xyz[ids])
            self.assertTrue(np.allclose(points[:,0], np.tile((np.arange(61)+.5)*320/61,61)))
            self.assertTrue(np.allclose(points[:,2], np.repeat((np.arange(61)+.5)*320/61,61)))
            # Regular grid indices are distinct from midpoint subdivision.
            refined = b.refine(mesh)
            self.assertAlmostEqual(b.areas(b.xyz_m(refined)).sum(), 320**2)
            mesh = b.panel(int((len(xyz)*2)**.5))

    def test_hidden_and_gap(self):
        result = b.controls()
        self.assertEqual(result['hidden'], 0)
        self.assertEqual(result['gap_crossings'], 0)
        self.assertGreater(result['shell'], 0)

    def test_weighted_view_uncertainty(self):
        rows = [[10, 1], [90, 0]]
        self.assertEqual(b.summary(rows)['percent'], [1.0])
        self.assertEqual(b.summary(rows), b.summary(rows))
        self.assertEqual(b.summary([[5,1]]*3)['interval'], [[20.0],[20.0]])

    def test_pins(self):
        with self.assertRaises(ValueError):
            b.check('profile', 'stale')
        with self.assertRaises(KeyError):
            b.check('kcl', 'held-out')


class SpacingTests(unittest.TestCase):
    def test_distance_does_not_cross_empty_space(self):
        import damage_spacing as s
        pts = [[0,0,0],[4,0,0],[4,4,0],[0,4,0]]
        mesh = b.rc.Mesh(pts+[[x,y,.001] for x,y,_ in pts],[(0,1,2),(0,2,3),(4,5,6)])
        graph = s.Portals(b.Surface(mesh.positions,mesh.triangles,1),1)
        p = (3,1,0)
        self.assertAlmostEqual(graph.distance(0,p,1,(1,3,0),4),8**.5)
        self.assertEqual(graph.distance(0,p,2,(3,1,.001),4),np.inf)

    def test_pilot_budget(self):
        import damage_spacing as s
        self.assertEqual(s.budget(np.array([2.,4.,8.]),np.array([1,2,4])),2)
        self.assertIsNone(s.budget(np.array([2.,4.,8.]),np.zeros(3)))

    def test_composite(self):
        import damage_spacing as s
        layers = [(np.array([0,1]),np.array([[.5],[1.]])),(np.array([0]),np.array([[.5]]))]
        self.assertTrue(np.allclose(s.composite(layers,[0,1],2,1),[[.75],[1.]]))


    def test_policy_stops_at_visible_target(self):
        import damage_policy as policy
        layers = [(np.array([i]),np.ones((1,9))) for i in range(3)]
        target = np.full(9,20.)
        self.assertEqual(policy.choose(layers,[0,1,2],10,target)[0],[0,1])
        self.assertEqual(policy.choose(layers,[0,0,1,2],10,target)[0],[0,1])

    def test_shared_area_across_subdivision(self):
        import damage_policy as policy
        ids = np.array([0,0,1,1])
        bary = np.array([[.1,.6,.3],[.2,.6,.2],[.1,.3,.6],[.2,.4,.4]])
        mesh = b.panel(1)
        parent,coords = policy.coarsen(ids,bary)
        xyz = b.xyz_m(b.refine(mesh))
        np.testing.assert_allclose(np.einsum('ij,ijk->ik',bary,xyz[ids]),
                                   np.einsum('ij,ijk->ik',coords,b.xyz_m(mesh)[parent]))


class ContactTests(unittest.TestCase):
    def test_controls(self):
        import damage_contacts as c
        for name,points,faces in b.rc.w.controls():
            if name in ('gap','overlap'):
                result = c.detect(b.rc.Mesh(points,faces))
                self.assertEqual(bool(len(result[3])),name=='overlap')
        pts = [(0,0,0),(1,0,0),(0,1,0)]
        for extra in (pts,[(x,y,.00001) for x,y,z in pts],[(0,0,0),(1,0,0),(0,0,1)]):
            result = c.detect(b.rc.Mesh(pts+extra,[(0,1,2),(3,4,5)]))
            self.assertFalse(len(result[3]))
        fan = c.detect(b.rc.Mesh(pts+[(0,0,1),(0,0,-1)],[(0,1,2),(1,0,3),(0,1,4)]))
        self.assertFalse(len(fan[3]))

    def test_buried_crossing(self):
        import damage_contacts as c
        pts,faces = b.rc.w.box((-2,)*3,(2,)*3)
        a = [(0,0,0),(1,0,0),(0,1,0),(.2,.1,-1),(.2,.1,1),(.2,.8,0)]
        self.assertEqual(len(c.detect(b.rc.Mesh(a,[(0,1,2),(3,4,5)]))[3]),1)
        self.assertFalse(len(c.detect(b.rc.Mesh(pts+a,faces+[[8,9,10],[11,12,13]]))[3]))


    def test_crossing_continuation(self):
        import damage_contacts as c
        pts = [(0,0,0),(1,0,0),(0,1,0),(.2,.1,-1),(.2,.1,1),(.2,.8,0)]
        tri,xyz,_,ids,weights = c.detect(b.rc.Mesh(pts,[(0,1,2),(3,4,5)]))
        uv = xyz[0,:,:2]/b.TILE
        line = weights[0,0]@uv
        mapped = c.transfer(xyz[1],weights[0,1],line,b.TILE)
        np.testing.assert_allclose(weights[0,1]@mapped,line,atol=1e-9)
        self.assertAlmostEqual(np.linalg.norm(mapped[0]-mapped[1])*b.TILE,
                               np.linalg.norm(xyz[1,0]-xyz[1,1]))


    def test_cycle_fit(self):
        import damage_contacts as c
        tri = np.array([[0,1,2],[0,2,3]])
        xyz = np.array([[0.,0,0],[1,0,0],[1,1,0],[0,1,0]])[tri]
        uv = {0:xyz[0,:,:2],1:xyz[1,:,:2]+.1}
        graph = c.links(tri,[],[])
        fit = c.solve(tri,xyz,uv,graph,1)
        np.testing.assert_allclose(fit[0][[0,2]],fit[1][[0,1]])
        np.testing.assert_allclose(fit[0][1]-fit[0][0],[1,0],atol=1e-6)


    def test_projection_does_not_hide_perpendicular_fold(self):
        import damage_contacts as c
        xyz = np.array([[[0.,0,0],[1,0,0],[0,1,0]],[[0.,0,0],[1,0,0],[0,0,1]]])
        anchor = {'seed':0,'uv':{0:xyz[0,:,:2]},'anchor':np.array([.2,.4,.4])}
        projected = c.project(anchor,xyz,[0,1],1)
        np.testing.assert_allclose(projected[0],anchor['uv'][0])
        self.assertFalse(c.validate(projected,{0:[],1:[]},0,xyz,1)['accept'])


class FilteringTests(unittest.TestCase):
    def test_sparse_lookup_matches_reference_at_partition_and_wrap(self):
        import damage_policy as dp
        import damage_spacing as ds
        from unittest.mock import patch
        ids,wts = b.panel_hits(1,512)
        marks = [dict(uv={0:np.array([[0.,0],[1,0],[1,1]]),
                          1:np.array([[0.,0],[1,1],[0,1]])},region=i) for i in range(3)]
        masks = np.zeros((256,256,9))
        masks[0,1] = masks[245,24] = masks[100,240] = 1
        with patch.object(dp.rc,'masks',masks,create=True):
            for (ix,a),(jx,c) in zip(dp.sparse(ids,wts,marks),ds.layers_for_view(ids,wts,marks)):
                np.testing.assert_array_equal(ix,jx)
                np.testing.assert_array_equal(a,c)


    def test_split_preserves_cut_length_and_endpoints(self):
        import damage_contacts as c
        a = np.array([[.8,.1,.1],[.1,.8,.1]])
        d = np.array([[.05,.15,.80],[.15,.55,.30]])
        pieces = list(c.split_line(a,d))
        self.assertGreater(len(pieces),1)
        for side,parent in enumerate((a,d)):
            segments = [piece[side+2]@c.CHILD[piece[side]] for piece in pieces]
            np.testing.assert_allclose(segments[0][0],parent[0])
            np.testing.assert_allclose(segments[-1][-1],parent[1])
            for p,q in zip(segments,segments[1:]):
                np.testing.assert_allclose(p[1],q[0])
