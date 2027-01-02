"""The native survey identifies a transfer path. It never approves removal."""
from pathlib import Path
import json
from unittest.mock import patch
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))


class LayerSurvey(unittest.TestCase):
    def raw(self, **overrides):
        import layer_survey as s
        fields=dict(first=11,resolve=20,read=26,write=40,unpack=45,end=50,
                    draws=23,indexed=21,resolves=2,copies=2,maps=2,stage=10,errors=0,
                    width=1920,height=1080,samples=8,fmt=27,pack=57,access=0x21,
                    bounded=0,matched=1,ordinal=1,scene_checks=1,scene_flags=0)
        fields.update(overrides)
        return s.ROW.pack(*fields.values())

    def test_metadata_only_even_when_every_step_matched(self):
        import layer_survey as s
        r=s.analyze(self.raw(),[15],1000)
        self.assertEqual(r['paired_route'],1)
        self.assertEqual(r['poses_in_interval'],1)
        self.assertFalse(r['write_intent_known'])
        self.assertFalse(r['can_replace'])
        self.assertEqual(r['complete_to_buffer'],1)

    def test_no_reuse_of_lost_or_incomplete_evidence(self):
        import layer_survey as s
        for kwargs in (dict(stage=7),dict(errors=8),dict(pack=28),dict(access=0x12),
                       dict(bounded=1),dict(samples=1),dict(read=19),dict(unpack=0)):
            with self.subTest(kw=kwargs):
                self.assertEqual(s.analyze(self.raw(**kwargs),[],1)['paired_route'],0)
        for data in (self.raw(ordinal=3),self.raw()[:-1],self.raw()*2,b''):
            with self.assertRaises(ValueError):
                s.analyze(data,[],1)

    def test_interval_match_does_not_use_nearest_frames(self):
        import layer_survey as s
        raw=self.raw()+self.raw(first=82,resolve=90,read=91,write=92,unpack=93,end=100,ordinal=2,matched=0)
        a=s.analyze(raw,[9,12,15,40,57,92,102],1000)
        self.assertEqual(a['poses_in_interval'],4)
        self.assertEqual(a['intervals_with_poses'],2)
        self.assertEqual(a['complete_to_buffer'],1)
        self.assertEqual(a['paired_route'],2)

    def test_scene_changes_remain_visible_even_with_a_successful_ui_tail(self):
        import layer_survey as s
        data=b''.join(self.raw(ordinal=i,first=i*50+1,resolve=i*50+2,read=i*50+3,
                       write=i*50+4,unpack=i*50+5,end=i*50+6,scene_flags=flag,
                       scene_checks=0 if i==5 else 1)
                      for i,flag in enumerate((0,4,2,8,0),1))
        stats=s.analyze(data,[52,102,203,250],1000)
        self.assertEqual(stats['paired_route'],5)
        self.assertEqual(stats['complete_to_buffer'],5)
        self.assertEqual(stats['scene_to_buffer'],1)
        self.assertEqual(stats['pose_intervals_with_scene_to_buffer'],1)
        self.assertEqual(stats['scene_flags'],{0:2,4:1,2:1,8:1})
        self.assertEqual(stats['unchecked_scene'],1)
        for kwargs in (dict(scene_checks=24),dict(scene_flags=128)):
            with self.assertRaises(ValueError):
                s.analyze(self.raw(**kwargs),[],1000)
        self.assertFalse(stats['can_replace'])

    def test_native_observation_excludes_all_enhancements(self):
        import native_control as b
        from observe_layers import allow_observation
        env={key:'0' for key in b.DISABLED}
        env['SFC_PAIR_LINK']='bound'
        allow_observation(env)
        for key in (*b.DISABLED,'SFC_NATIVE_INSERTION_OBSERVE','SFC_PAIR_FIRST',
                    'SFC_PAIR_APP_ACTIVE','SFC_PAIR_BRIEF_FOCUS'):
            with self.subTest(key=key),self.assertRaises(ValueError):
                allow_observation(dict(env,**{key:'1'}))

    def test_normal_and_b_files_are_never_replaced(self):
        from tempfile import TemporaryDirectory
        import observe_layers as o
        from native_control import DISABLED
        from source_service import source_environment
        # Exercise both actual file-staging operations. Stub the shared
        # transport and supervision, never the digest comparisons.
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root=Path(directory)
            run=root/'run'
            run.mkdir()
            name='SFCRemixReturn.dll'
            normal,control,candidate=root/name,root/'B.dll',root/'B-layers.dll'
            for path,value in ((normal,b'normal'),(control,b'native'),(candidate,b'survey')):
                path.write_bytes(value)
            (run/name).write_bytes(normal.read_bytes())
            trial=o.NativeLayers([])
            trial.work=run
            trial.metadata=dict(build_hashes={name:o.b.digest(normal)})
            trial.env=source_environment({k:'1' for k in DISABLED},'session','source','game')
            trial.env.update(SFC_PAIR_FIRST='1',SFC_PAIR_LAYER_BUS='stale')
            trial.control=dict(observer='parent',component=o.b.stage_present.sha(control))
            trial.proof=dict(parent='parent',addon=o.b.stage_present.sha(candidate),replacement=False)
            with patch.object(o.b.NativeControl,'_prepare_game'), patch.object(o.b,'BIN',root), \
                    patch.object(o.b.stage_present,'BINARY',control), patch.object(o.build,'ADDON',candidate), \
                    patch.object(o.b,'Bus') as bus, patch.object(o,'Survey') as survey:
                bus.return_value.name='native'
                survey.return_value.name='new'
                trial._prepare_game()
            self.assertEqual((run/name).read_bytes(),b'survey')
            self.assertEqual(normal.read_bytes(),b'normal')
            self.assertEqual(control.read_bytes(),b'native')
            self.assertEqual(candidate.read_bytes(),b'survey')
            o.allow_observation(trial.env)
            self.assertEqual(trial.env['SFC_PAIR_LAYER_BUS'],'new')
            meta=json.loads((run/'manifest.json').read_bytes())
            self.assertEqual(meta['build_hashes'][name],o.b.digest(candidate))
            self.assertEqual(meta['control_addon'],o.b.digest(normal))
            self.assertEqual(meta['presenter_trial'],'B-layers')
            self.assertIsNone(trial.presenter)

    def test_missing_trace_does_not_bypass_supervised_recovery(self):
        import observe_layers as o
        from unittest.mock import Mock
        trial=o.NativeLayers([])
        trial.pid=456
        trial.work=Path(__file__).parent
        trial.survey=Mock()
        trial.error='previous'
        trial.survey.collect.side_effect=ValueError('incomplete')
        with patch.object(o.b.GameComparison,'_stop_extensions') as recovery:
            trial._stop_extensions()
        recovery.assert_called_once()
        trial.survey.close.assert_called_once()
        self.assertIn('previous',trial.error)
        self.assertIn('incomplete',trial.error)
        self.assertIsNone(trial.observation)

    def test_changed_proofs_are_not_launchable(self):
        import layer_receipt as receipt
        for a,b in (('../inside','valid'),('translated-20261231-123000-444444','../moved')):
            with self.assertRaises(ValueError):
                receipt.content(a,b)
        with patch.object(receipt,'content',return_value={'addon':'wrong'}), \
                patch.object(receipt,'RECEIPT') as anchor:
            anchor.read_bytes.return_value=json.dumps(dict(offscreen='a',hidden='b',addon='expected'))
            with self.assertRaises(ValueError):
                receipt.verify()

    def test_json_roundtrip_preserves_fixture_rejection(self):
        import layer_survey as s
        import layer_receipt as r
        from tempfile import TemporaryDirectory
        # All six fixture records must follow valid timing. A visually
        # identical, misrouted third frame must never be counted as correct.
        for bad in (3,4):
            with TemporaryDirectory(dir=Path(__file__).parent) as d:
                folder=Path(d)
                data=b''.join(self.raw(ordinal=i,errors=int(i==bad),scene_flags={2:4,5:2}.get(i,0),first=100*i,
                              resolve=100*i+5,read=100*i+10,write=100*i+22,
                              unpack=100*i+25,end=100*i+30) for i in range(1,7))
                route=dict(s.analyze(data,[],10),fixture=True,discarded=0,other_thread_events=0,hz=10)
                status=dict(nativeEvents=7,inputEvents=0,shown=0,error=0)
                (folder/'observation.json').write_text(json.dumps(dict(route=route,presentation=status)))
                raw=folder/'layer-route.bin'
                raw.write_bytes(data)
                if bad==3:
                    self.assertEqual(r.recorded(folder,'observation.json',offscreen=False)['route']['paired_route'],5)
                    raw.write_bytes(data[:-1])
                with self.assertRaises(ValueError):
                    r.recorded(folder,'observation.json',offscreen=False)

    def test_source_transform_rejects_drift(self):
        import stage_layers as b
        with self.assertRaises(ValueError):
            b.observe('int main(){}')
        base=b.stage_present.with_present(b.stage_present.ORIGINAL.read_text('utf8'))
        staged=b.observe(base)
        self.assertEqual(staged.count('sfc_layers::events(true);'),1)
        self.assertEqual(staged.count('sfc_layers::events(false);'),1)
        with self.assertRaises(ValueError):
            b.observe(staged)
        self.assertEqual(staged.count('reshade::addon_event::reshade_present'),base.count('reshade::addon_event::reshade_present'))
