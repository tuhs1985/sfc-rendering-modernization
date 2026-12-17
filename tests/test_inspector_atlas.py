import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools/model_inspector'))
import prepared_atlas as atlas


class AtlasTest(unittest.TestCase):
    def test_halfway_black_white_filters_light_not_codes(self):
        # Halfway between texels 0 and 1. Alpha, relief and roughness are data.
        tex=np.array([[[256,0,17,1]]],np.uint16)
        sheets=np.zeros((1,3,2,2,4),np.uint8)
        sheets[0,0,0,:,3]=[64,192]
        sheets[0,:2,0,1,:3]=255
        sheets[0,2,0]=[[128,128,0,128],[128,128,255,128]]
        result=atlas.material(tex,sheets,np.zeros((1,1)),1)[0,0]
        self.assertEqual(result.tolist(),[188,188,188,128,188,188,188,128,128,128,255])

    def test_gpu_lookup_and_all_tiers(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        lookup=np.array([[[65535,129,17,1]],[[10,60000,4097,300]]],np.uint16)
        sheets=np.zeros((3,3,1024,1024,4),np.uint8)
        sheets[:,0,0,0]=[[3,2,1,255],[6,5,4,128],[9,8,7,64]]
        scene=dict(source_packet_sha256='abc',positions=[],corners=[])
        data=dict(atlas=lookup,corners=np.array([[-1,-1]]))
        binding=(dict(key='k',source='abc'),data,sheets,SimpleNamespace(points=[],corners=[]))
        request=dict(model='x',atlas=dict(key='k',stage=0))
        with patch.object(atlas,'resolve',return_value=binding):
            atlas.add_atlas(scene,None,request,lambda folder,image:np.asarray(image))
        maps=scene['inspector']
        restored=maps['AtlasLow']+256*maps['AtlasHigh'].astype(np.uint16)
        np.testing.assert_array_equal(restored[::-1],lookup)
        self.assertEqual(maps['DamageTexture0'][::-1][::1024,0].tolist(),
                         [[1,2,3,255],[4,5,6,128],[7,8,9,64]])
        self.assertEqual(scene['inspector_stage'],0)

    def test_transition_weights(self):
        self.assertEqual(atlas.weights(0), [])
        self.assertEqual(atlas.weights(1), [(0,1)])
        self.assertEqual(atlas.weights(2.25), [(1,.84375),(2,.15625)])
        self.assertEqual(atlas.weights(3), [(2,1)])
        for bad in (-1,3.1,float('nan')):
            with self.assertRaises(ValueError):
                atlas.weights(bad)

    def test_reject_wrong_cell_or_age(self):
        data=dict(ids=['a'],stamps={'a':None},metrics={'first':[1]})
        tex=np.array([[0,0,33,1]])
        atlas.check_codes(tex,data)
        for code in (17,34,65535):
            tex[0,2]=code
            with self.assertRaises(ValueError):
                atlas.check_codes(tex,data)

    def test_second_wave_relief_and_independent_emission(self):
        tex=np.array([[[0,0,33+48*128,1]]],np.uint16)
        planes=np.zeros((3,3,1024,1024,4),np.uint8)
        planes[0,:,0,0]=[[0,0,0,255],[0,0,255,0],[128,192,75,128]]
        def sample(stage):
            return atlas.material(tex,planes,np.zeros((1,1)),stage)[0,0]
        self.assertEqual(sample(1)[3],0)
        self.assertEqual(sample(1.5)[3],128)
        self.assertEqual(sample(2)[:10].tolist(),[0,0,0,255,255,0,0,75,128,192])
