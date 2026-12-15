"""Independent coverage and filtering invariants for the UE probe."""
import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import atlas_probe as a
from check_atlas_probe import raster


class AtlasTest(unittest.TestCase):
    def test_metric_basis_preserves_all_edge_lengths(self):
        tri=np.array([[0.,1,2],[2,4,6],[3,2,1]])
        flat=a.flatten(tri)
        for t in (tri,tri[::-1]):
            np.testing.assert_allclose(np.linalg.norm(t-t[[1,2,0]],axis=1),
                                       np.linalg.norm(a.flatten(t)-a.flatten(t)[[1,2,0]],axis=1))
        self.assertEqual(flat.shape,(3,2))

    def test_guard_surrounds_bright_chart_beside_blank_chart(self):
        tri=np.array([[0.,0,0],[2,0,0],[0,2,0]])
        uv=np.array([[[.75,.5]]*3,[[.1,.1]]*3])
        tex,coords=a.charts(np.stack([tri,tri]),uv,2,[],a.b.TILE,np.ones((256,256,3)))
        for corners,expected in zip(coords,(1,0)):
            for x,y in np.floor(corners*tex.shape[1::-1]-.5).astype(int):
                self.assertTrue(np.allclose(tex[y:y+2,x:x+2],expected))

    def test_screen_centres_reconstruct_independent_of_mesh(self):
        for n in (1,4,32):
            corners=a.b.xyz_m(a.b.panel(n))[:,:,[0,2]]*a.SIZE/320
            ids,w=raster(corners)
            self.assertTrue(np.all(ids>=0))
            np.testing.assert_allclose(np.einsum('...i,...ij->...j',w,corners[ids]),a.grid(a.SIZE,a.SIZE))

    def test_conforming_cells_cover_exactly_once(self):
        from atlas_conforming import batches
        for n in (1,4,32):
            points=a.b.xyz_m(a.b.panel(n))[:,:,[0,2]]
            tris=np.array(list(batches(points)))
            area=abs(np.linalg.det(tris[:,1:,:2]-tris[:,:1,:2]))/2
            self.assertTrue(np.all(area>0))
            self.assertAlmostEqual(area.sum(),a.SIZE**2)
            ids,_=raster(tris[:,:,:2])
            self.assertTrue(np.all(ids>=0))

    def test_lookup_keeps_distinct_chart_tags_and_blank_guard(self):
        from atlas_lookup import pack
        chart=np.array([[[.25,.5,1,1],[1.01,.4,1,4],[0,0,0,0]]])
        packed=pack(chart)
        self.assertEqual(packed[0,:,2].tolist(),[65535,0,0])
        self.assertEqual(packed[0,:,3].tolist(),[1,4,0])
        self.assertEqual(packed.nbytes,24)

    def test_blank_skip_includes_bilinear_edge(self):
        from atlas_conforming import pigment_bounds,touches_pigment
        tex=np.zeros((256,256,3))
        tex[10,10,1]=1
        coords=np.array([[[9.6,10.5]]*3,[[8.3,10.5]]*3])/256
        self.assertEqual(touches_pigment(coords,pigment_bounds(tex)).tolist(),[True,False])

    def test_projection_control_is_two_disconnected_receivers(self):
        from atlas_mesh import projection
        hull,projected=projection()
        np.testing.assert_array_equal(hull[:,:,:4],projected[:,:,:4])
        self.assertGreater(hull[2:,:,2].min(),hull[:2,:,2].max())
        self.assertEqual(set(hull[:,0,3]),{1,2,3,4})

    def test_spatial_batch_inherits_each_parent_face(self):
        from atlas_conforming import feathered,pigment_bounds
        xyz=np.array([[[0.,0,0],[2,0,0],[0,2,0]]])
        data=dict(xyz=xyz,uv=xyz[:,:,:2]/2,screen=xyz[:,:,:2]*10,
                  tile=64,cuts=np.array([[[0.,0,0],[2.,0,0]]]))
        tri,ids=feathered(data,pigment_bounds(np.ones((256,256,3))),spatial=True)
        self.assertGreater(len(tri),1)
        self.assertTrue(np.all(ids==0))
        np.testing.assert_allclose(tri[:,:,:2],2*tri[:,:,3:5])
        self.assertEqual(tri[:,:,5].min(),0)
        self.assertEqual(tri[:,:,5].max(),1)

    def test_fleet_clock_units_and_invalid_samples(self):
        from atlas_fleet import timing
        samples=np.tile([9000,9125],(159,1)).astype('uint64')
        self.assertTrue(np.all(timing(samples)==.125))
        samples[-1,1]=10
        with self.assertRaises(ValueError):
            timing(samples)
        with self.assertRaises(ValueError):
            timing(samples[:-1])

    def test_fleet_owner_independent_of_returned_index(self):
        from atlas_fleet import verify_owners
        rows=np.array([[12,0]],dtype='f')
        mask=np.array([[True,False]])
        owner=np.array([[1001+17*12,0]],dtype='<u4').view('<f4')
        verify_owners(rows,mask,owner,6,3)
        # Both returned ID and index agree, but describe the wrong screen cell.
        with self.assertRaises(AssertionError):
            verify_owners(rows*0,mask,np.array([[1001,0]],dtype='<u4').view('<f4'),6,3)

    def test_byte_order(self):
        result=a.encode(np.array([[[1.,.5,0]]]))
        self.assertEqual(result.tolist(),[[[0,128,255,255]]])
