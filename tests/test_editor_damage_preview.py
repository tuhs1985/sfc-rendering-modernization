"""Editor preview staging. No editor, model library or saved profile required."""
from pathlib import Path
import hashlib
import json
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/ue_wrapper'))
import editor_damage_preview as preview
import development_mcp as mcp


class AtlasPreviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='SFC preview Ω ')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / 'output'
        self.capture = self.root / 'scene.json'
        self.profile = self.root / 'profile.json'
        self.model = SimpleNamespace(points=[[0,0,0],[1,0,0],[0,1,0]],
            corners=[[j,[0,0,1],[0,0]] for j in range(3)], polygons=[(0,0)])
        self.source = dict(asset=dict(content='a'*64,geometry_content='b'*64,
            revision=3,model='assets/models/test/test.mod'),session='test',owner_epoch=9,
            positions=self.model.points,corners=self.model.corners,indices=[0,1,2],
            damage_uv=[[0,0]]*3,frames=[{'camera':'keep'}],images={})
        self.capture.write_text(json.dumps(self.source))
        self.values = dict(shading='Lit',damage_projection_mode='SFC-derived',damage_emissive_strength=5,
            damage_projection_tile=1,damage_projection_variation=1,damage_feather_percent=7,
            damage_feather_start_percent=1)
        self.values.update({'damage_projection_'+t+'_'+a:0 for t in ['rotation','offset'] for a in 'xyz'})
        self.profile.write_text(json.dumps(dict(values=self.values)))

    def fixture(self, source, variant):
        sheets=np.zeros((3,3,1024,1024,4),np.uint8)
        sheets[:,1,0,0,0]=[11,22,33]
        info=dict(name='Pack',key='d'*64,source='e'*64,variant=variant,variants=2,
                  planes=hashlib.sha256(sheets).hexdigest(),pack='f'*64)
        return info, dict(atlas=np.array([[[123,456,17,1]]],'<u2'),
                          corners=np.array([[[0,0],[1,0],[0,1]]],float)), sheets, self.model

    def stage(self, layout=1):
        return preview.prepare(self.capture,self.profile,self.output,layout)

    def test_real_surface_contract_and_original_files_preserved(self):
        with patch.object(preview,'resolve',side_effect=self.fixture) as resolve:
            scene,profile,receipt=self.stage(2)
            self.assertEqual(resolve.call_args.args[1],1)
        result=json.loads(scene.read_bytes())
        self.assertEqual(result['frames'],self.source['frames'])
        self.assertEqual(result['ue_damage_projection']['root_owner_epoch'],9)
        surf=result['ue_surface_damage']
        self.assertEqual(receipt['geometry_key'],surf['geometry_key'])
        for key,size in [('lookup',8),('cards',36*1024**2)]:
            path=scene.parent/(surf[key]+'.surfacebin')
            self.assertEqual(path.stat().st_size,size)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),surf[key])
        self.assertEqual(json.loads(profile.read_bytes())['values'],
                         dict(self.values,damage_projection_mode='Surface stamps'))
        self.assertEqual(json.loads(self.profile.read_bytes())['values'],self.values)
        self.assertEqual(json.loads(self.capture.read_bytes()),self.source)

    def test_missing_library_or_wrong_geometry_falls_back(self):
        with patch.object(preview,'resolve',side_effect=ValueError('stale selection')):
            scene,profile,receipt=self.stage()
            self.assertEqual((scene,profile),(self.capture,self.profile))
            self.assertIn('stale selection',receipt['fallback'])
        self.source['corners']=self.source['corners'][::-1]
        self.capture.write_text(json.dumps(self.source))
        with patch.object(preview,'resolve',side_effect=self.fixture):
            self.assertIn('geometry',self.stage()[2]['fallback'])

    def test_bad_sheet_never_published(self):
        bundle=self.fixture(self.source,0)
        bundle[2][1,1,0,0,0]=250
        with patch.object(preview,'resolve',return_value=bundle):
            self.assertIn('fallback',self.stage()[2])
        self.assertFalse(list(self.output.glob('**/layout-*.json')))

    def test_default_capture_must_match_and_layout_caches_are_isolated(self):
        reference = self.output.parent / 'mcp-damage-preview' / 'preview-input.json'
        reference.parent.mkdir(exist_ok=True)
        artifacts = self.root/'artifacts'
        artifacts.mkdir()
        capture = artifacts/'example.json'
        capture.write_bytes(self.capture.read_bytes())
        reference.write_text(json.dumps({'scene':str(capture)}))

        def different(source, variant):
            info,data,sheets,model = self.fixture(source,variant)
            data['atlas'][0,0,0] += variant
            return info,data,sheets,model
        with patch.object(mcp,'OUTPUT',self.output), patch.object(mcp,'ROOT',self.root), \
             patch.object(preview,'resolve',side_effect=different):
            cache = self.output/'preview-cache'
            first,_,a = preview.prepare(capture,self.profile,cache,1)
            before = first.read_bytes()
            cached = mcp.default_scene()
            self.assertEqual(cached.read_bytes(),capture.read_bytes())
            second,_,b = preview.prepare(cached,self.profile,cache,2)
            self.assertNotEqual(first,second)
            self.assertNotEqual(a['lookup'],b['lookup'])
            self.assertEqual(a['cards'],b['cards'])
            self.assertEqual(first.read_bytes(),before)
            cached.write_text('{}')
            self.assertNotEqual(mcp.default_scene(),cached)

    def test_corrupt_cached_lookup_is_repaired_without_touching_capture(self):
        with patch.object(preview,'resolve',side_effect=self.fixture):
            scene,_,receipt = self.stage()
            lookup = scene.parent / (receipt['lookup']+'.surfacebin')
            lookup.write_bytes(bytes(lookup.stat().st_size))
            self.assertEqual(self.stage()[2],receipt)
            self.assertEqual(hashlib.sha256(lookup.read_bytes()).hexdigest(),receipt['lookup'])
            self.assertEqual(json.loads(self.capture.read_bytes()),self.source)

    def test_malformed_optional_fixture_does_not_block_existing_preview(self):
        reference = self.output.parent / 'mcp-damage-preview' / 'preview-input.json'
        reference.parent.mkdir()
        reference.write_text('{')
        with patch.object(mcp,'OUTPUT',self.output):
            self.assertIn('second-captured-scene',mcp.default_scene().parts)

    def test_unlit_profile_and_unmapped_input_do_not_use_prepared_art(self):
        self.values['shading']='Unlit'
        self.profile.write_text(json.dumps(dict(values=self.values)))
        with patch.object(preview,'resolve',side_effect=AssertionError):
            self.assertIn('lit profile',self.stage()[2]['fallback'])
            self.source.pop('damage_uv')
            self.capture.write_text(json.dumps(self.source))
            self.assertEqual(self.stage()[2]['layout'],0)

    def test_force_originals_and_invalid_layout(self):
        with patch.object(preview,'resolve',side_effect=AssertionError):
            self.assertEqual(self.stage(0)[:2], (self.capture,self.profile))
            with self.assertRaises(ValueError):
                self.stage(-1)
