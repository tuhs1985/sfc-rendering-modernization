import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools/model_inspector'))
from artwork import load, transform


class ArtTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'pack.json'
        self.data = dict(version=1, alpha='authored',
                         stamps=[dict(id='a', rect=[1, 0, 3, 2], width_m=10)],
                         levels=[dict(tier=t, color=t+'.png', illumination='rgb.png')
                                 for t in ['light','medium','heavy']])
        for i, level in enumerate(self.data['levels']):
            Image.new('RGBA',(4,2),(0,0,0,255-i*60)).save(self.path.parent/level['color'])
        im = Image.new('RGB',(4,2))
        for i in range(3):
            im.putpixel((1+i,0),tuple(255 if c==i else 0 for c in range(3)))
        im.save(self.path.parent/'rgb.png')

    def read(self):
        self.path.write_text(json.dumps(self.data))
        return load(self.path)

    def test_alpha_rgb_repair(self):
        art = self.read()[0]['levels']
        self.assertEqual([art[i]['color'].getpixel((0,0))[3] for i in (0,1,2,1,0)], [255,195,135,195,255])
        self.assertEqual(art[2]['illumination'].getpixel((1,0)),(0,255,0,135))
        self.assertEqual(art[0]['color'].size,(3,2))
        self.assertNotIn('height',art[0])

    def test_bad_sheet(self):
        Image.new('RGB',(3,2)).save(self.path.parent/'rgb.png')
        with self.assertRaises(ValueError): self.read()

    def test_invalid(self):
        for bad in ({'version':2},{'alpha':'black'},{'levels':self.data['levels'][:2]},
                    {'stamps':self.data['stamps']*2},{'stamps':[dict(id='x',rect=[3,0,3,2],width_m=1)]}):
            original=self.data
            self.data=original|bad
            with self.assertRaises(ValueError): self.read()
            self.data=original
        self.data['levels'][0]['color']='../x.png'
        with self.assertRaises(ValueError): self.read()

    def test_missing_and_misaligned_relief(self):
        side=self.path.parent/'relief.json'
        side.write_text(json.dumps(dict(normal='DirectX tangent space',height='linear 16-bit, 32768 neutral',
                                        roughness='linear',levels=[dict(tier='medium')])))
        with self.assertRaises(ValueError): self.read()
        side.unlink()
        self.data['levels'][0]['roughness']='missing.png'
        with self.assertRaises(FileNotFoundError): self.read()

    def test_static_index(self):
        index=self.path.parent/'index.json'
        index.write_text(json.dumps(dict(progressive=False,alpha='explicit',normal='DirectX tangent space',
                                         linear=['roughness','height','normal-dx'],cells=[dict(id='graze',rect=[0,0,4,2])])))
        for name,mode in [('color','RGBA'),('emissive','RGB'),('roughness','L'),('normal-dx','RGB'),('height','I;16')]:
            Image.new(mode,(4,2)).save(index.parent/(name+'.png'))
        card=load(index)[0]
        self.assertEqual(len(card['levels']),1)
        self.assertIsNone(card['width'])

    def test_basis(self):
        normal=Image.new('RGBA',(3,2),(255,128,128,255))
        self.assertEqual(transform(normal,1,False,True).getpixel((0,0)),(127,255,128,255))
        self.assertEqual(transform(normal,0,True,True).getpixel((0,0)),(0,128,128,255))
        rgb=self.read()[0]['levels'][0]['illumination']
        self.assertEqual(transform(rgb,1,True).getpixel((1,0)),(0,0,255,255))
