import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/rendering/ue'))
from appearance_profile import defaults
from damage_projection import mesh
from damage_surface_preparation import SurfacePreparation
import curved_layout as cache
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import prepare_curved_layouts as offline


class CurvedLayoutTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.enterContext(patch.object(cache,'root',return_value=self.folder))
        self.worker = SurfacePreparation(defaults())
        self.worker.curved_enabled = True
        self.worker._footprint = SimpleNamespace(digest='source')
        self.asset = SimpleNamespace(content='asset',positions=((0,0,0),(1,0,0),(0,1,0)),
                                     polygons=((0,0),),corners=((0,),(1,),(2,)))
        self.key = cache.identity(mesh(self.asset),self.worker.options,self.worker._footprint)


    def write(self,key):
        data=json.dumps(dict(key=key,uv=[[0,0]]*3,regions=[2]*3,
                             stats=dict(accepted=1,curved='fixture'))).encode()
        digest = hashlib.sha256(data).hexdigest()
        self.path = self.folder/(digest+'.json')
        self.path.write_bytes(data)
        (self.folder/'enabled.json').write_text(json.dumps(dict(schema=cache.SCHEMA,layouts={self.key:digest})))
        return data

    @patch('damage_surface.build')
    def test_valid_reused(self,build):
        self.write(self.key)
        a=self.worker._layout(self.asset)
        self.assertEqual(a.stats['curved'],'fixture')
        self.path.unlink()
        self.assertIs(a,self.worker._layout(self.asset))
        build.assert_not_called()

    @patch('damage_surface.build')
    def test_fallback(self,build):
        for case in ('missing','corrupt','wrong identity','options','geometry','art','inline'):
            with self.subTest(case=case):
                worker = SurfacePreparation(defaults())
                worker.curved_enabled = case != 'inline'
                worker._footprint = SimpleNamespace(digest='other' if case=='art' else 'source')
                self.write('other' if case=='wrong identity' else self.key)
                if case=='missing': self.path.unlink()
                if case=='corrupt': self.path.write_bytes(b'broken')
                if case=='options': worker.options['density']+=1
                asset = SimpleNamespace(**vars(self.asset))
                if case=='geometry': asset.positions=((0,0,0),(2,0,0),(0,1,0))
                self.assertIs(worker._layout(asset),build.return_value)
        self.assertEqual(build.call_count,7)

    def test_no_implicit_activation(self):
        self.write(self.key)
        (self.folder/'enabled.json').unlink()
        before = set(self.folder.iterdir())
        self.assertIsNone(cache.read(mesh(self.asset),self.worker.options,self.worker._footprint))
        self.assertEqual(before,set(self.folder.iterdir()))

    def test_failed_update_leaves_selection(self):
        data = self.write(self.key)
        marker = self.folder/'enabled.json'
        marker.unlink()
        entry = (self.key,mesh(self.asset),data)
        offline.activate(self.folder,[entry])
        before = marker.read_bytes()
        with self.assertRaises(ValueError):
            offline.activate(self.folder,[entry,entry])
        self.assertEqual(before,marker.read_bytes())
        self.assertIsNotNone(cache.read(mesh(self.asset),self.worker.options,self.worker._footprint))

    def test_drop_in_paths(self):
        game = self.folder/'Game copy'
        root = game/'SFCUE'
        ctx = SimpleNamespace(release=True,package_root=root)
        self.assertEqual(cache.folder(ctx),root/'data/curved-layouts')
        self.assertFalse(game.exists())

    def test_output_inside_wrapper_only(self):
        game = self.folder/'Game copy'
        wrapper = game/'SFCUE'
        ctx = SimpleNamespace(release=True,package_root=wrapper)
        data = self.write(self.key)
        offline.activate(cache.folder(ctx),[(self.key,mesh(self.asset),data)])
        self.assertEqual(list(game.iterdir()),[wrapper])
        self.assertEqual({p.name for p in cache.folder(ctx).iterdir()},
                         {'enabled.json',hashlib.sha256(data).hexdigest()+'.json'})

    def test_redirected_output_refused(self):
        with patch.object(cache,'contained',return_value=False):
            with self.assertRaises(ValueError):
                offline.publish(self.folder/'enabled.json',b'bad')
        self.assertFalse(list(self.folder.iterdir()))
