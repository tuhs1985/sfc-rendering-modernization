import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
try:
    import damage_exterior as e
    import qualify_wrap_skin as fixtures
except ModuleNotFoundError as exc:
    if exc.name!='shapely':
        raise
    raise unittest.SkipTest('Optional offline Shapely benchmark dependency unavailable') from exc


class ExteriorTests(unittest.TestCase):
    def test_partition(self):
        t = np.array([[0.,0,0],[3,0,0],[0,3,0]])
        lines = np.array([[[1,0,0],[1,2,0]],[[0,1,0],[2,1,0]]])
        pieces = e.split(t,lines)
        self.assertGreater(len(pieces),4)
        self.assertTrue((pieces>=-1e-7).all())
        np.testing.assert_allclose(pieces.sum(2),1)
        self.assertTrue((np.linalg.det(pieces)>0).all())
        self.assertAlmostEqual(np.linalg.det(pieces).sum(),1)

    def test_boxes(self):
        for name,p,f in fixtures.controls():
            if name not in ('overlap','gap'):
                continue
            skin = e.skin(e.b.rc.Mesh(p,f))
            self.assertEqual(bool(skin.joins),name=='overlap')
            if name=='overlap':
                self.assertEqual(skin.open_edges,0)
                area = e.b.areas(skin.xyz).sum()/e.b.rc.w.METRES_PER_UNIT**2
                self.assertAlmostEqual(area,12-2*(.6*.7+.6*.8+.7*.8),places=5)
                np.testing.assert_allclose(skin.xyz,skin.bary@e.b.xyz_m(e.b.rc.Mesh(p,f))[skin.parent])

    def test_buried(self):
        p,f = fixtures.box((0,)*3,(1,)*3)
        q,g = fixtures.box((.25,)*3,(.75,)*3)
        skin = e.skin(e.b.rc.Mesh(p+q,f+[[j+8 for j in t] for t in g]))
        self.assertTrue((skin.parent<12).all())


    def test_folded_strip(self):
        xyz = np.array([[[0.,0,0],[1,0,0],[0,1,0]],[[0.,0,0],[1,0,0],[0,0,1]]])
        tri = np.array([[0,1,2],[0,1,3]])
        uv = {0:xyz[0,:,:2],1:np.array([[0.,0],[1,0],[0,-1]])}
        fit = e.fit(tri,xyz,uv,{0:uv[0]})
        for i in uv:
            np.testing.assert_allclose(fit[i],uv[i],atol=1e-8)


    def test_dangling_cut_still_partitions(self):
        t = np.array([[0.,0,0],[3,0,0],[0,3,0]])
        pieces = e.split(t,[[[1,0,0],[1,1,0]]])
        self.assertTrue(np.any(np.linalg.norm(pieces@t-[1,1,0],axis=2)<1e-8))
        self.assertAlmostEqual(np.linalg.det(pieces).sum(),1)


    def test_t_junction(self):
        xyz = np.array([[[0.,0,0],[2,0,0],[0,1,0]],[[0.,0,0],[1,0,0],[0,0,1]],
                        [[1.,0,0],[2,0,0],[0,0,1]]])
        parent,bary = e.conform(xyz,np.arange(3),np.tile(np.eye(3),(3,1,1)),{(0,1),(0,2)})
        self.assertEqual(list(parent).count(0),2)
        np.testing.assert_allclose(e.b.areas(bary@xyz[parent]).sum(),e.b.areas(xyz).sum())


    def test_vertex_contact_is_not_a_weld(self):
        mesh = e.b.rc.Mesh([(0,0,0),(1,0,0),(0,1,0),(0,0,0),(-1,0,0),(0,-1,0)],
                           [(0,1,2),(3,4,5)])
        skin = e.skin(mesh)
        self.assertFalse(set(skin.tri[0])&set(skin.tri[1]))
