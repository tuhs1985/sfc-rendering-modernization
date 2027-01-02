import sys
import tempfile
from types import SimpleNamespace
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import observe_scene as o


class Launcher(unittest.TestCase):
    def test_command_is_tied_to_native_only_probe(self):
        env={k:'0' for k in o.DISABLED}
        env.update(SFC_PERSISTENT_SCENE='1',SFC_PAIR_LINK='native',SFC_PAIR_LAYER_BUS='layers',
                   SFC_SCENE_OBS='Local\\SFCSceneObs_'+'a'*32)
        o.check(env)
        for key in (*o.DISABLED,'SFC_NATIVE_INSERTION_OBSERVE','SFC_PAIR_FIRST','SFC_PAIR_APP_ACTIVE'):
            with self.subTest(key=key),self.assertRaises(ValueError):
                o.check(dict(env,**{key:'1'}))
        for key in ('SFC_PAIR_LINK','SFC_PAIR_LAYER_BUS','SFC_SCENE_OBS','SFC_PERSISTENT_SCENE'):
            with self.subTest(key=key),self.assertRaises(ValueError):
                o.check(dict(env,**{key:''}))

    def test_options_restricted(self):
        for argv in (['C'],['--replace'],['--execute','--execute'],['--exec']):
            with self.subTest(argv=argv),self.assertRaises(ValueError):
                o.SceneObservation(argv)
        trial=o.SceneObservation([])
        self.assertEqual(trial.trial,'B')
        self.assertFalse(trial.ue_first)
        self.assertIsNone(trial.presenter)

    def test_turnover_is_explicit_and_still_native(self):
        for options in (['--two-missions'],['--two-missions','--execute']):
            trial=o.SceneObservation(options)
            self.assertEqual(2,trial.missions)
            self.assertEqual('B',trial.trial)
            self.assertFalse(trial.ue_first)
        self.assertEqual(1,o.SceneObservation([]).missions)
        for options in (['--two-missions','--two-missions'],['--two-missions','C']):
            with self.assertRaises(ValueError):
                o.SceneObservation(options)

    def test_report_is_inconclusive_even_with_good_rows(self):
        status=dict(records=15,pose_matched=12,primary_frames=15,dropped=0,sequence_gaps=0,
                    abandoned=0,orphans=0,pose_camera_exact=12,pose_ids_exact=12)
        self.assertEqual(o.outcome(status),'SCENE_REVIEW_REQUIRED')
        for field in ('dropped','sequence_gaps','abandoned','orphans'):
            self.assertEqual(o.outcome(dict(status,**{field:1})),'PARTIAL')
        for field in ('pose_matched','primary_frames','records'):
            self.assertEqual(o.outcome(dict(status,**{field:0})),'PARTIAL')
        self.assertEqual(o.outcome(None),'PARTIAL')

    def test_failed_collection_cannot_prevent_recovery(self):
        trial=o.SceneObservation([])
        trial.error=None
        trial.pid=42
        trial.work=Path('.')
        trial.normal=True
        class Broken:
            closed=False
            def collect(self,folder,pid):
                raise ValueError('truncated')
            def close(self):
                self.closed=True
        bus=trial.scenes=Broken()
        with patch.object(o.NativeLayers,'_stop_extensions') as parent:
            trial._stop_extensions()
        parent.assert_called_once_with()
        self.assertTrue(bus.closed)
        self.assertIn('truncated',trial.error)

    def test_native_review_keeps_its_independent_result(self):
        trial=o.SceneObservation([])
        trial.result={}
        trial.summary=None
        trial.scene_proof={'observer':'isolated'}
        with patch.object(o.NativeLayers,'_report',
                          side_effect=lambda:trial.result.update(result='LAYER_REVIEW_REQUIRED')):
            trial._report()
        self.assertEqual(trial.result['result'],'LAYER_REVIEW_REQUIRED')
        self.assertEqual(trial.result['outer_status'],'PARTIAL')
        self.assertFalse(trial.result['suppression_allowed'])

    def test_review_rejects_mixed_sessions_and_changed_samples(self):
        import review_observation as audit
        proof=dict(observer='new',parent='unchanged',suppression=False)
        meta=dict(passive_scene=proof,gate_build_hashes={'m1_light_component.dll':'NEW'})
        summary=dict(pid=42,hz=100,sha256='digest')
        result=dict(scene_observer=proof,outer_scenes=summary,target_pid=42,
                    visibility_proven=False,suppression_allowed=False,layer_route=dict(hz=100))
        audit.bind(meta,result,summary,dict(sha256='digest'))
        for bad in (dict(target_pid=43),dict(layer_route=dict(hz=99)),dict(visibility_proven=True),
                    dict(suppression_allowed=True),dict(scene_observer={}),dict(outer_scenes={})):
            with self.subTest(change=bad),self.assertRaises(ValueError):
                audit.bind(meta,dict(result,**bad),summary,dict(sha256='digest'))
        with self.assertRaises(ValueError):
            audit.bind(meta,result,summary,dict(sha256='wrong'))

    def test_real_controller_configuration_with_no_process(self):
        # Use the actual parent configuration writer under the trial, without
        # any process, live mappings, proxy installation or game directory.
        if not o.DLL.is_file():
            self.skipTest('Build the isolated observer to check its controller configuration')
        from experiment_storage import preflight
        preflight()
        from source_service import source_environment
        with tempfile.TemporaryDirectory(dir=o.DLL.parent) as temp:
            trial=o.SceneObservation([])
            trial.work=Path(temp)
            trial.metadata={}
            trial.pid=1
            trial.receiver=SimpleNamespace(name='test-source')
            trial.env=source_environment({},'test',trial.receiver.name,o.b.TEST/'StarFleetOP.exe')
            trial.env.update(SFC_PAIR_LINK='test-pair',SFC_PAIR_LAYER_BUS='test-layer',
                             SFC_SCENE_OBS='Local\\SFCSceneObs_'+'f'*32)
            trial.scene_proof=dict(parent=o.sha(o.IN_GAME),observer=o.sha(o.DLL))
            trial.component_path=o.DLL
            trial._configure_controller()
            cmd=trial.controller_args
            self.assertEqual(Path(cmd[cmd.index('--dll')+1]),o.DLL)
            self.assertEqual(cmd[cmd.index('--unload-after-stop')+1],'1')
            cfg=trial.config.read_text(encoding='utf-16')
            for setting in ('EnableGeometryHook=0','EnableWrapperObservation=1','EnableMeshExport=1',
                            'EnableTextureReferences=1','EnablePrivateCopy=0','LiveChannel=test-source'):
                self.assertIn(setting,cfg.splitlines())

    def test_changed_binary_is_rejected_before_launch(self):
        with patch.object(o,'sha',return_value='changed'),self.assertRaises(ValueError):
            o.bound_component(o.IN_GAME,dict(parent='pin',observer='obs'))


if __name__=='__main__':
    unittest.main()
