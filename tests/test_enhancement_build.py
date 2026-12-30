"""Entry point, disk estimate, incremental output, interruption and selective recovery."""
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('tools/ue_wrapper','src/rendering/ue','src/assets','src/transport')]
from tests.test_model_inspector import model
import appearance_profile
import enhancement_store as store
import prepare_enhancements as worker
from damage_resources import PAIRS


class Preparation(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix='Stage é ')
        self.addCleanup(tmp.cleanup)
        self.game=Path(tmp.name)
        self.wrapper=self.game/'SFCUE'
        self.wrapper.mkdir()
        self.library=store.Library(self.wrapper)
        self.profile=self.wrapper/'user.json'
        self.settings=appearance_profile.defaults()
        self.settings['values'].update(roughness_map_enabled=True,shading='Lit')
        self.profile.write_bytes(store.encode(self.settings))
        self.names=['assets/models/test/test.mod','assets/models/pf/pf.mod']
        for name in self.names:
            file=self.game/name
            file.parent.mkdir(parents=True)
            file.write_bytes(model())
            for t in ['hull.bmp','glow.bmp']:
                Image.new('RGB',(3,2),(200,0,3)).save(file.parent/t)
        folder=self.game/'assets/textures'
        folder.mkdir()
        for pair in PAIRS:
            for file in pair:
                Image.new('RGB',(8,4),'gray').save(folder/file)
        self.stop=self.wrapper/'cancel'
        self.args=NS(game=self.game,profile=self.profile,wrapper=self.wrapper,scope='pair',
                     pack=None,variants=1,mod=[],reserve=0,variant=0,label='library')
        self.events=[]
        def damage(args, directory, stop, *, publish, families,progress=None,full_materials=False):
            self.assertTrue(full_materials)
            self.assertFalse(publish)
            self.assertEqual(set(self.names),set(families))
            return dict(schema='sfc.ue.damage-selection.v2',name='Original SFC',variants=1,
                        index=dict(schema='sfc.ue.damage-library.v2', count=0,root=None),
                        stamps=0,profile=self.profile.name,custom=0,unsupported=0,pack=None)
        for p in (patch.object(worker.damage,'roster',return_value=dict.fromkeys(self.names,0)),
                  patch.object(worker.damage,'activate',side_effect=damage)):
            p.start()
            self.addCleanup(p.stop)

    def prepare(self):
        return worker.prepare(self.args,self.library,self.stop,lambda **row:self.events.append(row))

    def test_progress_and_no_mod_repeat(self):
        before={p:p.read_bytes() for p in self.game.rglob('*') if p.is_file()}
        first=self.prepare()
        self.assertGreater(first['built'],0)
        self.assertGreater(first['bytes'],0)
        self.assertEqual(2,first['completed'])
        self.assertTrue(self.events[0]['estimate_bytes']>0)
        progress=[e['completed'] for e in self.events if e['state']=='model-ready']
        self.assertEqual([1,2],progress)
        for path,raw in before.items():
            self.assertEqual(raw,path.read_bytes())
        with patch('prepared_geometry._compile',side_effect=AssertionError('rebuilt geometry')), \
             patch('roughness_maps.pixels',side_effect=AssertionError('repeated roughness')), \
             patch('PIL.Image.open',side_effect=AssertionError('repeated image decode')):
            second=self.prepare()
        self.assertEqual(first['generation'],second['generation'])
        self.assertEqual(0,second['built'])
        self.assertEqual(first['built'],second['reused'])
        self.assertFalse(any(p.is_absolute() for p in map(Path,self.library.open().attachments)))
        self.assertEqual(27,sum(row['recipe']['kind']=='damage' for row in self.library.open().entries.values()))

    def test_cancellation_after_models_reports_remaining_artwork(self):
        old=self.prepare()['generation']
        def cancel(*a,**kw):
            kw['progress'](state='cards',path=self.names[0],variant=0,result='reused',completed=1,total=4)
            raise InterruptedError()
        with patch.object(worker.damage,'activate',side_effect=cancel),self.assertRaises(InterruptedError):
            self.prepare()
        cancelled=self.events[-1]
        self.assertEqual('cancelled',cancelled['state'])
        self.assertEqual(('Artwork',1,3),(cancelled['phase'],cancelled['phase_completed'],cancelled['phase_remaining']))
        self.assertEqual(1,cancelled['art_reused'])
        self.assertEqual(old,self.library.open().key)

    def test_changed_input_or_cancel_never_selects_candidate(self):
        old=self.prepare()['generation']
        self.settings['values']['roughness']=.74
        self.profile.write_bytes(store.encode(self.settings))
        def at_progress(**row):
            if row['state']=='model-ready':
                self.stop.touch()
        with self.assertRaises(InterruptedError):
            worker.prepare(self.args,self.library,self.stop,at_progress)
        self.assertEqual(old,self.library.open().key)
        self.stop.unlink()
        def change(**row):
            if row['state']=='model-ready':
                self.profile.write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'changed'):
            worker.prepare(self.args,self.library,self.stop,change)
        self.assertEqual(old,self.library.open().key)

    def test_no_space_and_bad_override_keep_valid_data(self):
        first=self.prepare()
        with patch('shutil.disk_usage',return_value=NS(free=4)),self.assertRaises(OSError):
            self.prepare()
        self.assertEqual(first['generation'],self.library.open().key)
        self.args.mod=['unknown']
        result=self.prepare()
        self.assertGreater(result['warnings'],0)
        self.assertEqual(0,result['built'])

    def test_missing_or_unusable_model_accounted_for_individually(self):
        (self.game/self.names[1]).unlink()
        result=self.prepare()
        self.assertEqual(1,result['fallback'])
        self.assertTrue(any(e.get('path')==self.names[1] and e['state']=='unsupported' for e in self.events))
        self.assertEqual(2,result['completed'])
        self.assertTrue(self.library.open())

    def test_damage_manifest_is_lazy_and_filters_each_derivative(self):
        import damage_resources
        self.prepare()
        snapshot=self.library.open()
        values=self.settings['values'].copy()
        def read():
            with patch.object(snapshot.library,'payload',side_effect=AssertionError('read on launch')):
                refs=worker.prepared_damage.references(snapshot,values)
            path=damage_resources.manifest(self.game,self.wrapper,prepared=refs)
            return store.document(path.read_bytes())['prepared']
        prepared=read()
        self.assertEqual(27,len(prepared['channels']))
        for row in prepared['channels'].values():
            self.assertEqual(len(snapshot.library.blob(row['sha']).read_bytes()),row['width']*row['height']*4)
        values['damage_feather_percent']+=1
        self.assertEqual(18,len(read()['channels']))
        values['damage_roughness_dark']+=0.02
        self.assertEqual(9,len(read()['channels']))
        self.assertTrue(all(k.endswith('.companion') for k in read()['channels']))
        del snapshot.entries[next(k for k,r in snapshot.entries.items() if r['recipe']['part']=='companion')]
        self.assertEqual(8,len(read()['channels']))
        self.assertIsNone(worker.prepared_damage.references(None,values))

    def test_one_texture_does_not_rebuild_the_ship(self):
        self.prepare()
        Image.new('RGB',(3,2),'blue').save((self.game/self.names[0]).parent/'hull.bmp')
        with patch('prepared_geometry._compile',side_effect=AssertionError('rebuilt geometry')):
            updated=self.prepare()
        self.assertEqual(2,updated['built'])
        self.settings['values']['light0_azimuth']=120
        self.profile.write_bytes(store.encode(self.settings))
        self.assertEqual(0,self.prepare()['built'])
