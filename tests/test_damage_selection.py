import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
import damage_selection as select
from damage_selection import cards


class SelectionTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name).resolve()
        self.file=self.folder/'pack.json'
        self.payload=dict(version=1,alpha='authored',levels=[
            dict(tier=name,color='a.png',roughness='r.png',illumination='e.png')
            for name in ('light','medium','heavy')],
            stamps=[dict(id=str(i),width_m=10+i,rect=[8*i,0,8,8]) for i in range(3)])
        self.file.write_text(json.dumps(self.payload))
        self.image=Image.new('RGBA',(32,32),(0,0,0,0))
        self.image.paste((0,0,0,255),(0,0,24,8))
        self.image.save(self.folder/'a.png')
        for name in ('r','e'):
            Image.new('RGB',(32,32),'red').save(self.folder/(name+'.png'))

    def load(self):
        return cards.Pack(self.file,(0,.05))

    def test_three_declared_cells_and_two_identities(self):
        first=self.load()
        self.assertEqual(len(first.stamps),3)
        self.image.putpixel((31,31),(255,0,0,255))
        self.image.save(self.folder/'a.png')
        self.assertEqual(first.material,self.load().material)
        for name in ('r','e'):
            old=self.load()
            Image.new('RGB',(32,32),'white').save(self.folder/(name+'.png'))
            other=self.load()
            self.assertEqual(old.shape,other.shape)
            self.assertNotEqual(old.material,other.material)
        self.image.putpixel((1,1),(0,0,0,0))
        self.image.save(self.folder/'a.png')
        self.assertNotEqual(first.shape,self.load().shape)

    def test_bad_pack_does_not_replace_selection(self):
        marker=self.folder/'selected.json'
        marker.write_bytes(b'previous')
        self.payload['stamps'][2]['rect']=[24,24,8,8]
        self.file.write_text(json.dumps(self.payload))
        profile=self.folder/'profile.json'
        values={'damage_feather_start_percent':0,'damage_feather_percent':5}
        for key in ('tile','variation','rotation_x','rotation_y','rotation_z','offset_x','offset_y','offset_z'):
            values['damage_projection_'+key]=1
        profile.write_text(json.dumps(dict(values=values)))
        args=SimpleNamespace(profile=profile,pack=self.file)
        stop=self.folder/'cancel'
        with self.assertRaises(ValueError):
            select.activate(args,self.folder,stop)
        self.file.unlink()
        with self.assertRaises((ValueError,OSError)):
            select.activate(args,self.folder,stop)
        self.assertEqual(marker.read_bytes(),b'previous')

    def test_overflow_checkpoint_bound_to_layout_and_fit_policy(self):
        prep=select.prep
        sha='1'*64
        token=prep.overflow_token(sha)
        self.assertLessEqual(len(token),65)
        self.assertNotEqual(token,prep.overflow_token('2'*64))
        self.assertNotEqual(token,prep.overflow_token(sha,'new-fit'))
        with self.assertRaises(ValueError):
            select.lib.checked(token.decode('ascii'))

    def test_disable_does_not_touch_v1(self):
        marker=self.folder/'selected.json'
        marker.write_bytes(b'previous')
        legacy=self.folder/'enabled.json'
        legacy.write_bytes(b'v1')
        select.disable(self.folder)
        self.assertFalse(marker.exists())
        self.assertEqual(legacy.read_bytes(),b'v1')

    def test_pack_storage_detects_corruption(self):
        pack=self.load()
        ref=pack.store(self.folder)
        restored=cards.restore(self.folder,ref)
        self.assertEqual(restored.shape,pack.shape)
        self.assertEqual(restored.material,pack.material)
        target=self.folder/(ref+'.pack')
        target.write_bytes(b'bad')
        with self.assertRaises(ValueError):
            cards.restore(self.folder,ref)
