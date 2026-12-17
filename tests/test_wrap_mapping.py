import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
from wrap_mapping import qualify,fit_corner_field


def fixture():
    source=dict(units='sfc-native',input_sha256='fixture',positions=[[0,0,0],[1,0,0],[0,1,0]],triangles=[[0,1,2]])
    proxy=dict(units='sfc-native',input_sha256='fixture',compute_ok=True,valid=True,
               positions=source['positions']+[[.5,.5,0]],triangles=[[0,1,3],[0,3,2]],source_face_ids=[0,0])
    return source,proxy


class MappingTests(unittest.TestCase):
    def test_split_triangle_lineage_and_shared_boundary(self):
        c=qualify(*fixture())
        self.assertEqual(len(c.locate(0,[.5,.25,.25])),2)
        for cell,w in c.locate(0,[.6,.3,.1]):
            np.testing.assert_allclose(w@c.proxy_positions[c.proxy_triangles[cell]],[.3,.1,0])
        self.assertEqual(c.report['represented_faces'],1)

    def test_affine_field_returns_original_corners(self):
        c=qualify(*fixture());uv=c.proxy_positions[c.proxy_triangles][:,:,:2]
        result=fit_corner_field(c,uv,[0]*6)
        np.testing.assert_allclose(result['uv'],[[0,0],[1,0],[0,1]],atol=1e-12)
        self.assertLess(result['report']['max_uv_error'],1e-12)

    def test_piecewise_field_exposes_corner_storage_error(self):
        c=qualify(*fixture());uv=c.proxy_positions[c.proxy_triangles][:,:,:2].copy()
        uv[0,2]=uv[1,1]=[.65,.65]
        result=fit_corner_field(c,uv,[0]*6)
        self.assertGreater(result['report']['max_uv_error'],.05)
        result=fit_corner_field(c,uv,[0]*3+[1]*3)
        self.assertEqual(result['report']['multiple_stamp_faces'],[0])

    def test_rejects_wrong_surface_units_identity_and_failed_union(self):
        for change in ({'input_sha256':'wrong'},{'units':'metres'},{'compute_ok':False},{'valid':False}):
            a,b=fixture();b.update(change)
            with self.assertRaises(ValueError):qualify(a,b)
        a,b=fixture();b['positions']=[(x,y,z+1) for x,y,z in b['positions']]
        with self.assertRaisesRegex(ValueError,'left source'):qualify(a,b)

    def test_rejects_invalid_provenance_and_mirrored_face(self):
        a,b=fixture();b['source_face_ids']=[0,1]
        with self.assertRaisesRegex(ValueError,'provenance'):qualify(a,b)
        a,b=fixture();b['triangles'][0]=[0,3,1]
        with self.assertRaisesRegex(ValueError,'orientation'):qualify(a,b)

if __name__=='__main__':unittest.main()
