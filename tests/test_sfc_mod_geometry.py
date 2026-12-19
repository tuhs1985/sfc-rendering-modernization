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


class NativePolygonTests(unittest.TestCase):
    @staticmethod
    def block(*records):
        return pack('<II4sI',17,len(records),b'VTXS',204)+bytes(204)+b''.join(records)

    @staticmethod
    def poly(material, indices):
        corners=b''.join(pack('<I5fI',v,j,1,2,j*.25,.75,99) for j,v in enumerate(indices))
        return pack('<4sIII12x',b'POLY',20+len(corners),len(indices),material)+corners

    def test_fan_reuses_corner_attributes_and_keeps_repeated_indices(self):
        quad=self.poly(7,[16,3,4,6])
        tri=self.poly(2,[1,1,2])
        pent=self.poly(5,[0,1,2,3,4])
        g=di.triangles(self.block(quad,tri,pent))
        self.assertEqual(g.polygons,((7,0),(7,3),(2,6),(5,9),(5,12),(5,15)))
        self.assertEqual([c[0] for c in g.corners],
                         [16,3,4,16,4,6,1,1,2,0,1,2,0,2,3,0,3,4])
        self.assertEqual(g.corners[4],(4,(2.,1.,2.),(.5,.75)))
        self.assertEqual(g.corners[5],(6,(3.,1.,2.),(.75,.75)))
        self.assertNotEqual(g.corners[6],g.corners[7])
        fan=quad[:4]+pack('<II',104,3)+quad[12:112]
        other=fan[:56]+quad[84:]
        explicit=di.triangles(self.block(fan,other,tri))
        native=di.triangles(self.block(quad,tri))
        self.assertEqual(di.match([native],explicit),0)
        self.assertEqual(di.ordered_geometry(native,'same',0,1),di.ordered_geometry(explicit,'same',0,1))

    def test_invalid_polygon_extents_and_attributes(self):
        good=self.poly(0,[0,1,2,3])
        for invalid in (good[:9],good[:-1],good+b'junk',self.poly(0,[1,2]),
                        self.poly(0,[0,1,2,17]),b'XXXX'+good[4:],
                        good[:4]+pack('<I',104)+good[8:],
                        good[:8]+pack('<I',0xffffffff)+good[12:],
                        good[:-8]+pack('<f',float('nan'))+good[-4:]):
            with self.subTest(size=len(invalid)), self.assertRaises(ValueError):
                di.triangles(self.block(invalid))
        for count in (1,3):
            raw=bytearray(self.block(good,good))
            pack_into('<I',raw,4,count)
            with self.assertRaises(ValueError):
                di.triangles(raw)

    def test_packed_piece_uses_global_indices_and_survives_fan(self):
        first=self.poly(2,[0,1,2])
        quad=self.poly(7,[16,3,4,6])
        original=di.triangles(self.block(first,quad))
        packed=bytearray(quad)
        for offset in range(30,len(packed),28):
            pack_into('<H',packed,offset,65535)
        g=di.triangles(self.block(first,packed))
        self.assertEqual(g.piece_ids,(0,65535,65535))
        self.assertEqual((g.polygons,g.corners),(original.polygons,original.corners))
        self.assertEqual(original.piece_ids,())
        self.assertNotEqual(di.ordered_geometry(g,'',0,1),di.ordered_geometry(original,'',0,1))
        self.assertEqual(di.match([original,g],g),1)
        pack_into('<H',packed,30,1)
        with self.assertRaisesRegex(ValueError,'piece'):
            di.triangles(self.block(packed))
        pack_into('<HH',packed,28,17,65535)
        with self.assertRaisesRegex(ValueError,'corner'):
            di.triangles(self.block(packed))

    def test_unsigned_vertex_at_limit(self):
        raw=pack('<II4sI',65536,1,b'VTXS',12*65536)+bytes(12*65536)
        g=di.triangles(raw+self.poly(0,[65535,32768,0]))
        self.assertEqual([c[0] for c in g.corners],[65535,32768,0])
