"""Installed UE entry point and build dependency boundaries. No live game."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src/runtime"))
import runtime_context as paths
import release_manifest as packages

ROOT = Path(__file__).resolve().parents[1]


class PlayerInputs(unittest.TestCase):
    def test_separate_player_manifest_and_mutable_roots(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'Test copy ä'/'SFCUE'
            root.mkdir(parents=True)
            ctx=paths.packaged(root)
            self.assertEqual(ctx.game_root,root.parent)
            self.assertEqual(ctx.package_root,root)
            self.assertTrue(ctx.release)
            doc=dict(schema=packages.UE_SCHEMA,version=packages.UE_VERSION,
                     client_sha256=paths.CLIENT_SHA256,platform='windows-x64',image_pack_version=1,
                     roles=packages.UE_ROLES,files={p:dict(bytes=12,sha256='a'*64)
                                                 for p in packages.UE_ROLES.values()})
            def load(**updates):
                (root/packages.MANIFEST).write_text(json.dumps({**doc,**updates}))
                return packages.load(root)
            self.assertEqual(load(),doc)
            for name in ('mods/custom/skin.png','appearance/profiles/preset.json','data/cache','settings/local'):
                with self.assertRaises(ValueError):
                    load(files={**doc['files'],name:dict(bytes=0,sha256='b'*64)})
            with self.assertRaises(ValueError):
                load(roles={**doc['roles'],'renderer':doc['roles']['launcher']})
            with self.assertRaises(ValueError):
                load(schema=packages.SCHEMA)
            with self.assertRaises(ValueError):
                load(image_pack_version=0)

    def test_private_stage_filters_inputs_and_keeps_build_paths_private(self):
        sys.path.insert(0,str(ROOT/'tools/release'))
        import stage_ue_player as stage
        doc = stage.allowlist()
        self.assertIn('src/session/ue_play.py',doc['modules'])
        self.assertNotIn('src/runtime/development_context.py',doc['modules'])
        for section, bad in [('modules','tests/test_ue_player.py'),('modules','../user.py'),
                             ('modules','tools/ue_wrapper/qualify_stream.py'),
                             ('modules','tools/ue_wrapper/gameplay_mcp/server.py'),
                             ('modules','tools/ue_wrapper/GAMEPLAY_MCP/feed.py'),
                             ('renderer','Engine/Binaries/Win64/gameplay_mcp/route.exe'),
                             ('renderer','Engine/ue-gameplay-mcp/bin/gpu.dll'),
                             ('renderer','SFCUEWrapper.pdb'),('renderer','../user.dll'),
                             ('art','photo.png'),('art','settings.json')]:
            with self.subTest(section=section,bad=bad), self.assertRaises(ValueError):
                stage.validate({**doc,section:doc[section]+[bad]})
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'SFCUE'
            stage.compile_modules(Path(sys.executable),target,['src/session/ue_play.py'])
            data=(target/'code/src/session/ue_play.pyc').read_bytes()
            self.assertNotIn(str(ROOT).encode(),data)
            self.assertIn(b'src/session/ue_play.py',data)
            with self.assertRaises(ValueError):
                stage.fresh_destination(target)

    def test_preparation_has_no_checkout_imports(self):
        code = """
import sys,json
sys.path.insert(0,'tools/ue_wrapper')
import prepare_enhancements as worker
import library_layout,card_placement
assert worker.damage.roster.__module__=='damage_selection'
print(json.dumps(sorted(k for k in sys.modules if k.startswith(('qualify_', 'check_', 'test_')))))
"""
        result = subprocess.check_output([sys.executable,'-B','-c',code],cwd=ROOT,text=True)
        self.assertEqual([], json.loads(result))


class ReplayAllowance(unittest.TestCase):
    def test_replay_retains_completed_results_if_next_case_would_exceed_budget(self):
        code = """
from pathlib import Path
from unittest.mock import patch
import json,sys,tempfile
sys.path.insert(0, 'tools/ue_wrapper')
import check_enhancement_load as driver
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    marker=folder/'selected.json'
    profile=folder/'profile.json'
    output=folder/'results'
    for path in (marker,profile):
        path.write_text('{}')
    sys.argv=['replay',tmp,tmp,str(profile),str(output),'--revisions','1','3','--cases','prepared','ordinary']
    with patch.object(driver, 'BASE', folder), patch.object(driver.store, 'Library') as library, \\
         patch('evidence_storage.require_ue_space',side_effect=[0,ValueError('limit')]), \\
         patch.object(driver,'gpu',return_value={'commits':120}) as gpu:
        library.return_value.marker=marker
        try:
            driver.main()
        except ValueError as exc:
            assert str(exc)=='limit'
        else:
            raise AssertionError('Second replay did not stop')
        assert gpu.call_count==1
        assert json.loads((output/'summary.json').read_bytes())==[{'commits':120}]
"""
        subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,check=True)

    def test_staged_and_local_replays_measure_the_same_evidence_before_each_case(self):
        from unittest.mock import patch
        with patch.object(sys, 'path', [str(ROOT/'tools/remix_runtime'), *sys.path]):
            import evidence_storage as inventory
            import evidence_budget
        with tempfile.TemporaryDirectory() as tmp:
            artifacts=Path(tmp)
            for name in ('ue-foundation/Shipping', 'ue-foundation/Development',
                         'ue-foundation/standalone', 'remix-runtime/runs'):
                directory=artifacts/name
                directory.mkdir(parents=True)
                (directory/'sample').write_bytes(b'123')
            # A packaged replay has a release context. Its local data root
            # cannot stand in for the shared development evidence tree.
            with patch.object(inventory,'CONTEXT',paths.packaged(artifacts/'copy'/'SFCUE')), \
                 patch.object(evidence_budget, 'AGGREGATE_BYTES', 16):
                self.assertEqual(inventory.require_ue_space(artifacts,10), 6)
                (artifacts/'ue-foundation/standalone/next').write_bytes(b'x')
                with self.assertRaisesRegex(ValueError, 'evidence allowance'):
                    inventory.require_ue_space(artifacts,10)
                self.assertEqual(inventory.storage(), 0)


if __name__=='__main__':
    unittest.main()
