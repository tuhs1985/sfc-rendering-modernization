"""Prepared material selection through both real scene publishers, without a GPU."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ('src/rendering/ue','src/transport','src/assets',
                                             'tools/model_inspector', 'src/runtime')]
import enhancement_store as store
import prepared_materials as assets
import appearance_profile
from source_reader import SourceReader
from scene_definition import DefinitionPublisher
import ue_preview
from tests.test_ue_asset_isolation import mesh

MODEL = 'assets/models/test/test.mod'
COLOR = 'assets/models/test/color.bmp'
GLOW = 'assets/models/test/heat.bmp'


class Consumers(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='Mods rôle ')
        self.addCleanup(temp.cleanup)
        self.game = Path(temp.name)
        self.wrapper = self.game / 'SFCUE'
        self.wrapper.mkdir()
        self.library = store.Library(self.wrapper)
        (self.game / MODEL).parent.mkdir(parents=True)
        (self.game / MODEL).write_bytes(b'placeholder')
        self.image(COLOR, (128,64,8))
        self.image(GLOW, (255,10,20))
        self.settings = appearance_profile.defaults()
        self.settings['values'].update(shading='Lit', roughness_map_enabled=True)
        self.issues = []

    def image(self, name, color):
        Image.new('RGB', (4,4), color).save(self.game/name)

    def mod(self, name, color, channel='image'):
        folder = self.wrapper/'mods'/name
        folder.mkdir(parents=True)
        file = folder/'test.png'
        Image.new('RGB',(4,4),color).save(file)
        entry = dict(target=COLOR, kind=channel, file=file.name, sha256=store.digest(file.read_bytes()),
                     source=store.digest((self.game/COLOR).read_bytes()))
        (folder/'mod.json').write_bytes(store.encode(dict(schema=assets.MOD, version='1', overrides=[entry])))
        return file

    def build(self, order=()):
        with self.library.build(order) as b:
            builder = assets.MaterialBuilder(b, self.game, self.settings, self.issues.append)
            for name in (COLOR,GLOW):
                builder.add(name, primary=name==COLOR)
            builder.verify()
            return b.publish()

    @staticmethod
    def pixels(folder, doc, key, glow):
        return tuple((folder/doc[section][index]['file']).read_bytes() for section,index in
                     [('images',key),('ue_emission',glow),('ue_roughness',key)])

    def gameplay(self):
        receiver = NS(retain_assets=False,name='Local\\SFCBridge_'+'a'*32)
        r = SourceReader(receiver,self.game,42,enhancements=assets.open_selected(self.wrapper))
        self.addCleanup(r.close)
        data = mesh(secondary=2)
        data['refs'].update(model_filename=MODEL,resources=[dict(id=1,filename=COLOR),dict(id=2,filename=GLOW)])
        asset = r._prepare_decoded(data)
        self.assertEqual(asset.groups[0][3], store.digest((self.game/COLOR).read_bytes()))
        r._install_prepared(1,data,asset)
        i = dict(session=r.session,owner_epoch=7,revision=1,asset=asset.content,model=[])
        frame = dict(session=r.session,source_pid=42,frame=1,sequence=1,camera=([],[],[0,0,1,1]),instances=[i])
        with tempfile.TemporaryDirectory() as tmp:
            pub = DefinitionPublisher(tmp, appearance=self.settings, enhancements=r.enhancements)
            doc = json.loads(pub.publish(r,frame,i).read_bytes())
            with self.assertRaisesRegex(ValueError,'owner'):
                wrong = dict(i,owner_epoch=8)
                pub.publish(r,dict(frame,instances=[wrong]),wrong)
            return self.pixels(Path(tmp),doc,COLOR,GLOW)

    def inspector(self, edits=None):
        data = dict(materials=[dict(faces=1,diffuse=dict(path=str(self.game/COLOR)),
                    illumination=dict(path=str(self.game/GLOW)))],polygons=[(0,0)],corners=[],points=[])
        request = dict(model=str(self.game/MODEL),position=[2,1,4],direction=[-2,-1,-4],
                       width=800,height=400,edits=edits or {})
        with tempfile.TemporaryDirectory() as tmp, patch.object(ue_preview,'inspect',return_value=data), \
                patch.object(ue_preview,'BASE',self.wrapper):
            doc = ue_preview.definition(Path(tmp),request,self.settings)
            return self.pixels(Path(tmp),doc,'0','0')

    def both(self):
        result = self.gameplay()
        self.assertEqual(result,self.inspector())
        return result

    def test_no_override_hits_skip_decode_and_generation(self):
        original = self.both()
        first = self.build()
        self.settings['values']['light0_azimuth'] = 23
        with patch('source_reader.texture',side_effect=AssertionError('decoded again')), \
             patch('roughness_maps.pixels',side_effect=AssertionError('generated again')), \
             patch('PIL.Image.open',side_effect=AssertionError('opened image again')):
            self.assertEqual(first,self.build())
            self.assertEqual(original,self.both())

    def test_service_and_inspector_select_the_same_generation_for_a_session(self):
        from source_service import SourceService
        self.mod('red', 'red')
        active = self.build(['red'])
        receiver = NS(retain_assets=False,name='Local\\SFCBridge_'+'a'*32)
        with patch('curved_layout.root',return_value=self.wrapper/'data/curved-layouts'), \
                patch.object(SourceReader,'enable_native_checksums'):
            service=SourceService(receiver,self.game,42,self.wrapper/'work',self.wrapper/'unused.exe')
        self.addCleanup(service.reader.close)
        self.addCleanup(service.definition_jobs.close)
        self.assertEqual(active, service.reader.enhancements.snapshot.key)
        self.assertIs(service.reader.enhancements,service.publisher.roughness.enhancements)
        self.assertEqual(service.reader._image(COLOR).bgra,self.inspector()[0])
        self.build([])
        self.assertNotEqual(service.reader._image(COLOR).bgra,self.inspector()[0])

    def test_same_file_as_glow_then_hull_keeps_its_roughness(self):
        with self.library.build([]) as b:
            builder=assets.MaterialBuilder(b,self.game,self.settings,self.issues.append)
            builder.add(COLOR,primary=False)
            builder.add(COLOR,primary=True)
            builder.add(COLOR,primary=False)
            self.assertEqual(['image','roughness'],sorted(r['recipe']['kind'] for r in b.entries.values()))

    def test_layer_content_is_optional_but_corrupt_blob_falls_through(self):
        orig=self.both()
        self.mod('pack','blue')
        self.build(['pack'])
        entry=next(e for e in self.library.open().entries.values() if e['recipe']['mod'])
        self.library.blob(entry['sha']).write_bytes(b'corrupt')
        self.assertEqual(orig,self.both())

    def test_unreadable_or_incompatible_mod_cannot_hide_a_good_layer(self):
        self.mod('good','red')
        self.mod('finish',(7,7,7),'roughness')
        for label,kind in [('broken','image'),('small','roughness'),('colour','roughness')]:
            path=self.mod(label,'blue',kind)
            if label=='broken':
                path.write_bytes(b'not an image')
            if label=='small':
                Image.new('RGB',(2,2),'gray').save(path)
            meta=path.parent/'mod.json'
            doc=store.document(meta.read_bytes())
            doc['overrides'][0]['sha256']=store.digest(path.read_bytes())
            meta.write_bytes(store.encode(doc))
        self.build(['good','finish','broken','small','colour'])
        color,_,rough=self.both()
        self.assertEqual(b'\x00\x00\xff\xff'*16,color)
        self.assertEqual(b'\x07\x07\x07\xff'*16,rough)
        self.assertEqual(3,len(self.issues))

    def test_layer_order_corruption_and_rollback_through_both_consumers(self):
        orig = self.both()
        red = self.mod('first','red')
        blue = self.mod('second','blue')
        self.mod('finish',(7,7,7),'roughness')
        self.build(['first','second','finish'])
        a = self.both()
        self.assertEqual((b'\xff\x00\x00\xff'*16,orig[1],b'\x07\x07\x07\xff'*16),a)
        self.build(['second','first','finish'])
        self.assertEqual(b'\x00\x00\xff\xff'*16,self.both()[0])
        self.library.rollback()
        self.assertEqual(a,self.both())
        blue.unlink()
        self.assertEqual(b'\x00\x00\xff\xff'*16,self.both()[0])
        red.write_bytes(b'changed')
        self.assertEqual(orig[:2],self.both()[:2])
        self.assertEqual(a[2],self.both()[2])
        self.build(['first','second','finish'])
        self.assertEqual(2,len(self.issues))

    def test_changed_same_size_file_rebuilds_only_its_maps(self):
        self.mod('pack','purple')
        self.build(['pack'])
        seen = self.library.open().entries
        self.image(COLOR,(9,8,7))
        self.assertEqual(b'\x07\x08\x09\xff'*16,self.both()[0])
        self.build(['pack'])
        new = self.library.open().entries
        self.assertEqual(['image','roughness'],sorted(v['recipe']['kind'] for k,v in new.items() if seen.get(k)!=v))
        self.assertTrue(self.issues)

    def test_edits_win_and_bad_paths_are_local(self):
        file = self.mod('bad','blue')
        path = file.parent/'mod.json'
        doc = json.loads(path.read_bytes())
        doc['overrides'][0]['file']='../../escape.png'
        path.write_bytes(store.encode(doc))
        self.build(['bad'])
        self.assertEqual(1,len(self.issues))
        self.assertNotEqual(self.both()[0],self.inspector({'0:0':str(file)})[0])

    def test_edit_during_build_keeps_previous_generation(self):
        old = self.build()
        with self.library.build() as b:
            builder = assets.MaterialBuilder(b,self.game,self.settings,self.issues.append)
            builder.add(COLOR,primary=True)
            self.image(COLOR,'yellow')
            with self.assertRaisesRegex(ValueError,'changed'):
                builder.verify()
        self.assertEqual(old,self.library.open().key)
