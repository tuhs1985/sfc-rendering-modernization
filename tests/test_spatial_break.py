"""Read-only synthetic geometry and staged breakup cache regressions."""
from pathlib import Path
import sys
from types import SimpleNamespace
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ('src/rendering/ue', 'src/assets')]
import prepared_break as brk
import sfc_mod_geometry as mod


def mesh(points, faces, changed=False):
    normal = (1., 0., 0.) if changed else (0., 0., 1.)
    corners = tuple((i, normal, (float(changed), 0.)) for face in faces for i in face)
    return mod.Geometry(tuple(points), tuple((0, i*3) for i in range(len(faces))), corners)


POINTS = [(0.,0.,0.), (4.,0.,0.), (0.,3.,0.), (0.,0.,2.)]
FACES = [(0,1,2), (0,3,1), (0,2,3), (1,3,2)]
BODY = mesh(POINTS, FACES)


class Transfer(unittest.TestCase):
    def test_changed_uv_normals_and_order(self):
        points = [(x*2+1,y*2-4,z*2+7) for x,y,z in POINTS]
        frag = mesh(points, [(1,2,0), *FACES[1:]], True)
        scale, offset, indices, sparse = brk.transfer(BODY,frag)
        self.assertAlmostEqual(scale,.5)
        self.assertEqual(indices,[1,2,0,*range(3,12)])
        self.assertFalse(sparse)
        for x,y in zip(offset,(-.5,2.,-3.5)):
            self.assertAlmostEqual(x,y)

    def test_subface_keeps_parent_chart_and_rejects_caps(self):
        frag = mesh(POINTS+[(2.,0.,0.), (0.,1.5,0.), (0.,0.,.001)],
                    [*FACES[1:],(0,4,5),(0,5,4),(4,5,3),(6,4,5)],True)
        _,_,indices,sparse = brk.transfer(BODY,frag)
        self.assertEqual(indices[12:],[-1]*9)
        self.assertEqual(list(sparse),[9])
        uv = [[.1,.2],[.7,.2],[.1,.8]] + [[.6,.8]]*9
        piece = dict(indices=indices, weights=[[9,sparse[9]]], count=7)
        out = brk.piece_uv(piece,uv)
        for vertex,want in zip(out[9:12],[(.1,.2),(.4,.2),(.1,.5)]):
            for a,b in zip(vertex,want):
                self.assertAlmostEqual(a,b)
        self.assertEqual(out[12:], [[-1.,-1.]]*9)
        self.assertEqual(brk.piece_uv(piece,[[-1.,-1.]]*12),[[-1.,-1.]]*21)

    def test_ambiguous_parent_and_reversed_faces(self):
        parent=mesh(POINTS,FACES+[FACES[0]])
        _,_,indices,_=brk.transfer(parent,mesh(POINTS,FACES+[(0,2,1)],True))
        self.assertEqual(indices[:3],[-1]*3)
        self.assertEqual(indices[-3:],[-1]*3)

    def test_reject_repeated_transform_and_duplicate_claims(self):
        shifted = [(x+10.,y,z) for x,y,z in POINTS]
        twins = mesh(POINTS+shifted,FACES+[tuple(i+4 for i in f) for f in FACES],True)
        with self.assertRaises(ValueError):
            brk.transfer(BODY,twins)
        _,_,indices,_ = brk.transfer(BODY,mesh(POINTS,FACES+[FACES[0]],True))
        self.assertEqual(indices[:3]+indices[-3:],[-1]*6)

    def test_reject_cross_chart_interpolation(self):
        piece = dict(count=1,indices=[1,2,3],weights=[[0,[[1.,0.,0.]]*3]])
        with self.assertRaises(ValueError):
            brk.piece_uv(piece,[[.2,.5]]*6)

    def test_piece_fingerprint_and_parent_are_mandatory(self):
        asset = SimpleNamespace(positions=BODY.points,corners=BODY.corners)
        frag = dict(index=0,first=0,count=4,total=4,piece_count=1,
                    owner_epoch=2,parent_owner_epoch=1)
        meta = dict(fragment=frag,owner_epoch=2,session='fixture',
                    asset=dict(revision=8,geometry_content='mesh'))
        piece = dict(first=0,count=4,matched=4,uv=[[.2,.3]]*12,
                     identity=brk.fingerprint(asset.positions,asset.corners))
        atlas = SimpleNamespace(payload=dict(lookup='selected'),
                    breakup=dict(total=4,pieces=[piece],scale=1,offset=[0]*3))
        result = brk.initial(asset,meta,[(7,atlas)])
        self.assertEqual(result['ue_surface_damage']['lookup'],'selected')
        encoded=brk.lib.encode(result['ue_surface_damage'])
        piece['prepared_surface']=('mesh',encoded)
        self.assertEqual(brk.initial(asset,meta,[(7,atlas)],encoded=True)['ue_surface_damage'],encoded)
        self.assertIsNone(brk.initial(asset,meta,[(7,atlas),(9,atlas)],encoded=True))
        piece['prepared_surface']=('other',encoded)
        self.assertEqual(brk.initial(asset,meta,[(7,atlas)],encoded=True),result)
        self.assertIsNone(brk.initial(asset,meta,[(7,atlas),(9,atlas)]))
        piece['matched']=1
        piece['uv']=brk.piece_uv(dict(count=4,indices=[0,1,2]+[-1]*9),[[.2,.3]]*3)
        partial = brk.initial(asset,meta,[(7,atlas)])
        self.assertIsNotNone(partial)
        self.assertEqual(partial['ue_surface_damage']['uv'],[[.2,.3]]*3+[[-1.,-1.]]*9)
        self.assertIsNone(brk.initial(asset,meta,[(7,atlas),(9,atlas)]))
        piece['matched']=0
        piece['uv']=[[-1.,-1.]]*12
        self.assertIsNone(brk.initial(asset,meta,[(7,atlas)]))
        piece['matched']=4
        piece['uv']=[[.2,.3]]*12
        asset.corners=asset.corners[::-1]
        self.assertIsNone(brk.initial(asset,meta,[(7,atlas)]))

    def test_reject_bad_weights(self):
        for weights in ([[1,0,0]]*2, [[-1,2,0]]*3, [[float('nan'),0,0]]*3):
            with self.assertRaises(ValueError):
                brk.piece_uv(dict(indices=[0,1,2],count=1,weights=[[0,weights]]),[[.2,.5]]*3)

    def test_old_cache_and_changed_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'test_brk.mod').write_bytes(b'fragment')
            binding = SimpleNamespace(model='test.mod',source='f'*64,lod=0)
            key = brk.lib.digest(brk.lib.encode(['break.1',binding.source,0,brk.lib.digest(b'fragment')]))
            data = brk.lib.encode(dict(key=key,pieces=[dict(count=1,indices=[0,1,2])]))
            (root/(key+'.break')).write_bytes(brk.lib.digest(data).encode()+data)
            atlas = SimpleNamespace(uv=[[.1,.2]]*3)
            brk.stage(root,root,binding,atlas)
            self.assertEqual(atlas.breakup['pieces'][0]['uv'],atlas.uv)
            (root/'test_brk.mod').write_bytes(b'changed')
            other = SimpleNamespace(uv=atlas.uv)
            brk.stage(root,root,binding,other)
            self.assertFalse(hasattr(other,'breakup'))
