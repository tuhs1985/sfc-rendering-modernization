import sys
import unittest
from pathlib import Path
from struct import pack, pack_into
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/assets'))
import sfc_mod_materials as mod
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/model_inspector'))
import load_model


def chunk(tag,data):
    return tag+pack('<I',len(data))+data+bytes(-len(data)%4)


def model(names=b'hull\x00glow\x00',flags=33,group=0):
    record=pack('<I20xI',flags,0)
    if flags&32:
        record+=pack('<II',0,5)
    mats=record+pack('<I20xI',1,0)
    poly=bytearray(112)
    pack_into('<4sIII',poly,0,b'POLY',104,3,group)
    for i in range(3):
        pack_into('<I5f',poly,28+i*28,i,0,1,0,i*.25,.125)
    geo=pack('<II4sI9f',3,1,b'VTXS',36,0,0,0,1,0,0,0,0,1)+poly
    body=bytes(36)+chunk(b'STRS',names)+chunk(b'MATS',mats)+chunk(b'MOD0',geo)
    return b'MDLS'+pack('<I',len(body))+body


class Inspection(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'Hüll space.mod'
        self.path.write_bytes(model())

    def test_missing_and_unused(self):
        a,b=mod.inspect(self.path)['materials']
        self.assertEqual((a['faces'],b['faces']),(1,0))
        self.assertEqual(a['illumination']['name'],'glow')
        self.assertIsNone(a['diffuse']['path'])

    def test_duplicate_and_asymmetric(self):
        for suffix in ('bmp','png'):
            self.path.with_name('Hull.'+suffix).touch()
        data=mod.inspect(self.path)
        self.assertEqual(data['materials'][0]['diffuse']['status'],'ambiguous')
        self.assertEqual(data['corners'][2][2],(.5,.125))
        self.assertEqual(load_model.display_uv((.5,.125)),(.5,.875))

    def test_inactive_and_local(self):
        self.path.write_bytes(model(flags=3))
        self.path.with_name('Hull.BMP').touch()
        row=mod.inspect(self.path)['materials'][0]
        self.assertIsNone(row['illumination'])
        self.assertEqual(Path(row['diffuse']['path']).name,'Hull.BMP')

    def test_invalid(self):
        for raw in (model()[:-3],model(group=4),model(b'../x\x00',1),model(b'abc',1)):
            self.path.write_bytes(raw)
            with self.assertRaises(ValueError):
                mod.inspect(self.path)

    def test_lod(self):
        with self.assertRaises(ValueError):
            mod.inspect(self.path,1)
