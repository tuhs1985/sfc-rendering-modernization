import sys
import unittest
from pathlib import Path
from struct import pack, pack_into

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/assets'))
import sfc_mod_geometry as di


class IdentityTests(unittest.TestCase):
    def test_exact_only(self):
        import dataclasses
        points = ((0.,0.,0.),(1.,0.,0.),(0.,1.,0.))
        corners = tuple((i,(0.,0.,1.),(0.,0.)) for i in range(3))
        g = di.Geometry(points,((0,0),),corners)
        key = di.ordered_geometry(g,'model',0,19.)
        for bad in (di.ordered_geometry(g,'changed',0,19.),di.ordered_geometry(g,'model',1,19.),
                    di.ordered_geometry(g,'model',0,18.),
                    di.ordered_geometry(dataclasses.replace(g,corners=corners[::-1]),'model',0,19.)):
            self.assertNotEqual(key,bad)
        with self.assertRaises(ValueError):
            di.match([g,g],g)

    def test_invalid_chunk(self):
        for data in (b'',b'MDLS'+pack('<I',44)+bytes(36)+b'MOD0'+pack('<I',400)):
            with self.assertRaises(ValueError):
                di.read(data)

    def test_ordered_material_and_uvs(self):
        points=((0.,0.,0.),(1.,0.,0.),(0.,1.,0.))
        block=pack('<II4sI',3,1,b'VTXS',36)+b''.join(pack('<3f',*p) for p in points)
        poly=bytearray(112)
        pack_into('<4sIII',poly,0,b'POLY',104,3,7)
        for j,i in enumerate((2,0,1)):
            pack_into('<I5f',poly,28+28*j,i,0,0,1,j*.25,.75)
        block+=poly
        data=b'MDLS'+pack('<I',44+len(block))+bytes(36)+b'MOD0'+pack('<I',len(block))+block
        g,=di.read(data)
        self.assertEqual(g.points,points)
        self.assertEqual(g.polygons,((7,0),))
        self.assertEqual([c[0] for c in g.corners],[2,0,1])
        self.assertEqual(g.corners[1][2],(.25,.75))
