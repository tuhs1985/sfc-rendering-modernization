import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import json

from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image
from damage_cards import read_pack


class CardTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        pixels = np.zeros((32,64,4),np.uint8)
        pixels[:,:16] = (255,0,0,255)
        pixels[:,16:] = (0,255,0,255)
        pixels[16,8] = (0,0,0,0)
        Image.fromarray(pixels).save(self.root/'card.png')
        self.data = dict(version=1,alpha='authored',levels=[
            dict(color='card.png',illumination='card.png',roughness='card.png') for _ in range(3)],
            stamps=[dict(id=str(i),rect=[16*i,0,16,32-i],width_m=8) for i in range(4)])

    def load(self):
        p = self.root/'pack.json'
        p.write_text(json.dumps(self.data))
        return read_pack(p,(.01,.05))

    def test_four_patches_no_bleed(self):
        pack = self.load()
        self.assertEqual(len(pack),4)
        self.assertEqual(pack['3'].height_m,14.5)
        values = pack['0'].sample(np.array([[3.99,0],[4.1,0],[.25,.25]]),2)
        self.assertEqual(values[0,1],0)
        self.assertGreater(values[0,0],0)
        self.assertFalse(values[1:].any())
        self.data['alpha']='black-key'
        self.assertFalse(self.load()['0'].sample(np.array([[.25,.25]]),0).any())

    def test_surface_binding(self):
        from damage_cards import bind
        pack = self.load()
        marks = [dict(uv={0:np.array([[0.,0.],[.1,0.],[0.,.1]])}) for _ in range(8)]
        bound = bind(marks,pack,7,lambda m:np.zeros(2),lambda uv:10.)
        self.assertEqual(len({s.key for s in bound}),4)
        self.assertEqual([s.key for s in bound[:4]], [s.key for s in bound[4:]])
        np.testing.assert_allclose(bound[0].local[0],marks[0]['uv'][0]*10)
        for level in (0,1,2,1,0):
            self.assertEqual(bound[0].sample(0,np.eye(3),level).shape,(3,8))

    def test_refuse_invalid(self):
        for field,value in [('rect',[0,0,65,20]),('id','1'),('width_m',-1)]:
            original = self.data['stamps'][0].copy()
            self.data['stamps'][0][field]=value
            with self.assertRaises(ValueError):
                self.load()
            self.data['stamps'][0]=original
        self.data['levels'][0]['color']='../card.png'
        with self.assertRaises(ValueError):
            self.load()


    def test_named_tiers_repacked_rectangles_and_repair(self):
        levels = []
        rects = {}
        for i,name in enumerate(('light','medium','heavy'),1):
            h,w = 3*i,5*i
            x = 2*i
            art = np.zeros((h,w+x,4),np.uint8)
            art[:,x:] = (40*i,0,0,128)
            lamp = np.zeros_like(art)
            lamp[:,x:] = (0,20*i,0,255)
            Image.fromarray(art).save(self.root/f'{name}.png')
            Image.fromarray(lamp).save(self.root/f'{name}-si.png')
            Image.fromarray(lamp[...,1]).save(self.root/f'{name}-rough.png')
            levels.append(dict(tier=name,color=f'{name}.png',
                               illumination=f'{name}-si.png',roughness=f'{name}-rough.png'))
            rects[name] = [x,0,w,h]
        self.data.update(levels=levels[::-1],stamps=[dict(id='scar',rects=rects,width_m=10)])
        stamp = self.load()['scar']
        self.assertEqual(stamp.height_m,6)
        for tier in (0,1,2,1,0):
            v = 20*(tier+1)
            expected = np.array([2*v,0,0,255,0,v,0,v])/255*(128/255)
            np.testing.assert_allclose(stamp.sample([[0,0]],tier)[0],expected,atol=1e-7)
        for tier in (-1,3,True):
            with self.assertRaises(ValueError):
                stamp.sample([[0,0]],tier)
        rects['heavy'][2] -= 1
        with self.assertRaises(ValueError):
            self.load()
        del rects['heavy']
        with self.assertRaises(ValueError):
            self.load()

    def test_bad_associations_and_misaligned_companions(self):
        for labels in [('light','light','heavy'),('light','medium','other'),('heavy',None,None)]:
            for level,name in zip(self.data['levels'],labels):
                if name is not None:
                    level['tier'] = name
                else:
                    level.pop('tier',None)
            with self.assertRaises(ValueError):
                self.load()
        self.set_original_levels()
        Image.new('L',(63,32)).save(self.root/'bad.png')
        for field in ('illumination','roughness'):
            self.data['levels'][1][field]='bad.png'
            with self.assertRaises(ValueError):
                self.load()
            self.set_original_levels()

    def set_original_levels(self):
        self.data['levels'] = [dict(color='card.png') for _ in range(3)]

    def test_off_center_feature_matches_all_channels_and_tier_order(self):
        self.data['stamps'] = [dict(id='wide',rect=[1,1,6,3],width_m=12),
                               dict(id='small',rect=[8,0,2,4],width_m=1)]
        for tier,row in enumerate(self.data['levels']):
            color = np.zeros((5,10,4),np.uint8)
            color[1,6] = (32+tier,0,0,255)
            lamp = np.full((5,10,3),255,np.uint8)
            lamp[1,6] = (0,64+tier,0)
            rough = np.full((5,10),255,np.uint8)
            rough[1,6] = 96+tier
            for field,art in [('color',color),('illumination',lamp),('roughness',rough)]:
                row[field] = f'{field}{tier}.png'
                Image.fromarray(art).save(self.root/row[field])
        pack = self.load()
        self.assertEqual(pack['small'].height_m,2)
        for tier in range(3):
            samples = pack['wide'].sample([[5,-2],[-5,2],[5,2]],tier)
            np.testing.assert_allclose(samples[0]*255,[32+tier,0,0,255,0,64+tier,0,96+tier])
            self.assertFalse(samples[1:].any())

    def test_missing_authored_alpha_and_ambiguous_crops(self):
        Image.new('RGB',(64,32)).save(self.root/'card.png')
        with self.assertRaisesRegex(ValueError,'authored alpha'):
            self.load()
        self.data['alpha']='black-key'
        self.data['stamps'][0]['rects'] = {}
        with self.assertRaisesRegex(ValueError,'shared rect'):
            self.load()

    def test_isolated_minification_and_hidden_rgb(self):
        art = np.zeros((3,10,4),np.uint8)
        art[:,:5] = (255,255,255,0)
        art[1,2] = (255,0,0,255)
        art[:,5:] = (0,255,0,255)
        Image.fromarray(art).save(self.root/'card.png')
        self.data['stamps'] = [dict(id='a',rect=[0,0,5,3],width_m=5)]
        stamp = self.load()['a']
        expected = np.array([1,0,0,1,1,0,0,76/255])/15
        np.testing.assert_allclose(stamp.sample([[0,0]],0,lod=8)[0],expected,atol=1e-7)
        self.assertFalse(stamp.sample([[2.51,0]],0,lod=1.5).any())
        for lod in (0,.5,1,1.5,2):
            value = stamp.sample([[0,0]],0,lod=lod)[0]
            self.assertEqual(value[1],0)
            self.assertEqual(value[0],value[3])

    def test_missing_named_inputs_never_reuse_previous_card(self):
        self.assertTrue(self.load())
        for field in ('color','illumination','roughness'):
            self.data['levels'][2][field]='missing.png'
            with self.assertRaises(FileNotFoundError):
                self.load()
            self.data['levels'][2][field]='card.png'
        with self.assertRaises(FileNotFoundError):
            read_pack(self.root/'missing.json',(.01,.07))
        self.assertIsNone(read_pack(None,None))

    def test_black_key_thresholds_and_no_pack(self):
        self.assertIsNone(read_pack(None,None))
        self.set_original_levels()
        art = np.array([[[0,0,0,255],[8,0,0,0],[255,0,0,0]]],np.uint8)
        Image.fromarray(art).save(self.root/'card.png')
        self.data.update(alpha='black-key',stamps=[dict(id='a',rect=[0,0,3,1],width_m=3)])
        values = self.load()['a'].sample([[-1,0],[0,0],[1,0]],0)
        self.assertEqual(values[0].sum(),0)
        self.assertTrue(0<values[1,3]<1)
        self.assertEqual(values[2,3],1)
        np.testing.assert_array_equal(values[:,7],values[:,3])
        self.assertFalse(values[:,4:7].any())


if __name__=='__main__':
    unittest.main()
