import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/'src'/name) for name in ('assets','rendering/ue','transport','runtime')]
import break_preload
import damage_library as lib


class FractureArtTests(unittest.TestCase):
    def test_unresolved_pair_does_not_cancel_other_fragments(self):
        piece = dict(geometry='c'*64, corners=[], damage_uv=[], materials=[[1,3,'hull',None,[0,1,2]]])
        compiled = dict(points=[], pieces=[dict(piece,materials=[[2,3,'missing',None,[0,1,2]]]),piece])
        asset = NS(content='a'*64,groups=[(0,3,'ship/hull.bmp','b'*64,None,None,'role')])
        meta = dict(asset=dict(content=asset.content),session='test')
        parent = dict(meta, groups=[dict(group=0)], images={})
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/'base.json').write_bytes(lib.encode(parent))
            items = break_preload.publish(folder,'base',meta,asset,NS(preload=lib.encode(compiled)))
            self.assertEqual(len(items),1)
            self.assertTrue((folder/(items[0]+'.warm')).is_file())

    def test_background_pack_preserves_parent_and_rejects_changed_art(self):
        import json
        from PIL import Image
        import break_materials as bm
        from roughness_preparation import RoughnessPreparation
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = base/'data/curved-layouts/v2-test'
            folder.mkdir(parents=True)
            game = base/'game'
            path = game/'assets/models/test'
            path.mkdir(parents=True)
            profile = dict(values=dict(shading='Lit',roughness_map_enabled=False))
            library = bm.store.Library(base)
            with library.build() as build:
                builder = bm.MaterialBuilder(build,game,profile,self.fail)
                for name in ('cap','capi'):
                    Image.new('RGB',(2,2),'red' if name=='cap' else 'orange').save(path/(name+'.bmp'))
                    builder.add('assets/models/test/'+name+'.bmp',name=='cap')
                manifest = lib.encode(dict(schema=bm.store.SCHEMA,entries=build.entries,mods=[]))
                key = lib.digest(manifest)
                (folder/(key+'.brktex')).write_bytes(manifest)
            parent_id = 'a'*64
            parent_pack = folder/(parent_id+'.sfcimg')
            parent_pack.write_bytes(b'base')
            meta = dict(asset=dict(content=parent_id),session='test')
            parent = dict(meta,groups=[dict(group=0)],images={},
                          ue_image_pack=dict(version=1,bytes=4,offsets={'hull':0}))
            (folder/'base.json').write_bytes(lib.encode(parent))
            asset = NS(content=parent_id,groups=[(0,3,'assets/models/test/hull.bmp','b'*64,None,None,'role')])
            def piece(geometry,a,b):
                return dict(geometry=geometry*64,corners=[],damage_uv=[],
                            materials=[[0,35 if b else 3,a,b,[0,1,2]]])
            compiled = dict(points=[],pieces=[piece('c','cap','capi'),piece('d','hull',None)])
            atlas = NS(preload=lib.encode(compiled),break_sources=(game,'assets/models/test/test.mod',folder,key))
            publisher = NS(enhancements=None,emission=True,roughness=RoughnessPreparation(profile))
            def warm():
                return break_preload.publish(folder,'base',meta,asset,atlas,publisher)
            warmed=[]
            publisher.warm_break_image=warmed.append
            ids = warm()
            self.assertEqual(warmed,['assets/models/test/cap.bmp','assets/models/test/capi.bmp'])
            warmed.clear()
            self.assertEqual(len(ids),2)
            result = json.loads((folder/(ids[0]+'.warm')).read_bytes())
            self.assertEqual(parent_pack.read_bytes(),b'base')
            pack = result['ue_image_pack']
            raw = (folder/(pack['parent_content']+'.sfcimg')).read_bytes()
            self.assertEqual(raw[:4],b'base')
            self.assertEqual(len(raw),36)
            for channel in ('images','ue_emission'):
                desc, = result[channel].values()
                start = pack['offsets'][desc['file']]
                self.assertEqual(lib.digest(raw[start:start+16]),desc['sha256'])
            (path/'cap.bmp').write_bytes(b'changed')
            self.assertEqual(warm(),ids[1:])
            self.assertEqual(warmed,[])
            (path/'cap.bmp').unlink()
            self.assertEqual(warm(),ids[1:])
