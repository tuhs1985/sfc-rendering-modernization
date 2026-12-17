from pathlib import Path
import sys
import unittest

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src/rendering/ue'),str(ROOT/'tools/ue_wrapper'),str(ROOT/'src/assets')]
import damage_lookup as lookup
import library_atlas as atlas


class AtlasTest(unittest.TestCase):
    def setUp(self):
        self.xyz=np.array([[[0.,0,0],[10,0,0],[0,10,0]]]*2)
        self.layout=dict(faces=2,charts=[
            dict(region=i,rows=[[0,np.eye(3),np.column_stack([np.eye(3)[:,1],np.full(3,y)])]])
            for i,y in enumerate((.1,.7))])
        def support(uv,region):
            return (uv[:,0]>.4)==bool(region)
        self.tex,self.corners=atlas.build(self.xyz,self.layout,8,support)
        self.raw=lookup.encode('1'*64,self.tex,self.corners)

    def test_multiple_marks_same_face_and_missing_neighbor(self):
        tex,corners=lookup.decode(self.raw,'1'*64,2)
        uv,region=atlas.sample(tex,corners,[0,0,1],np.array([[.7,.1,.2],[.1,.7,.2],[.1,.7,.2]]))
        np.testing.assert_array_equal(region,[0,1,-1])
        np.testing.assert_allclose(uv[:2],[[.1,.1],[.7,.7]],atol=.002)

    def test_bad_size_identity_and_address(self):
        bad=self.corners.copy()
        bad[1,0,0]=np.nan
        for raw,key,n in ((self.raw[:-1],'1',2),(self.raw,'2',2),(self.raw,'1',1),
                          (lookup.encode('1'*64,self.tex,bad),'1',2)):
            with self.assertRaises(ValueError):
                lookup.decode(raw,key*64,n)

    def test_empty_guard_never_displaces_paint(self):
        masks=np.zeros((32,32,3))
        masks[16,16,0]=.00001
        def sample(table,coords,region):
            return table[coords[:,0],coords[:,1]]
        fn=atlas.guarded_support(masks,sample)
        ink,near,far,empty=fn(np.array([[16,16],[16,17],[16,21],[16,29]]),0)
        self.assertGreater(ink,0)
        self.assertGreater(0,near)
        self.assertGreater(near,far)
        self.assertGreater(far,empty)

    def test_library_overflow_preserves_charts_and_tag_modes(self):
        for custom in (False,True):
            def support(uv,index):
                return (uv[:,0]>.4)==bool(index)
            with self.assertRaisesRegex(ValueError,'Oversized atlas face'):
                atlas.build(self.xyz,self.layout,8,support,90,64,by_chart=custom)
            fitted=atlas.build(self.xyz,self.layout,8,support,90,64,by_chart=custom,fit=True)
            rate=atlas.fit_density(self.xyz,self.layout,8,90,64)
            expected=atlas.build(self.xyz,self.layout,rate,support,90,64,by_chart=custom)
            for result,reference in zip(fitted,expected):
                np.testing.assert_array_equal(result,reference)
            with self.assertRaisesRegex(ValueError,'Atlas overflow'):
                atlas.build(self.xyz,self.layout,8,support,16,16,by_chart=custom,fit=True)

    def test_large_station_fits_without_moving_marks(self):
        density=atlas.fit_density(self.xyz,self.layout,8,width=90,height=64)
        self.assertLess(density,8)
        self.assertGreaterEqual(density,4)
        self.assertEqual(atlas.fit_density(self.xyz,self.layout,8),8)
        with self.assertRaisesRegex(ValueError,'Atlas overflow'):
            atlas.fit_density(self.xyz,self.layout,8,width=16,height=16)

    def test_oversized_page(self):
        with self.assertRaisesRegex(ValueError,'Oversized'):
            atlas.build(self.xyz,self.layout,1000,None)
