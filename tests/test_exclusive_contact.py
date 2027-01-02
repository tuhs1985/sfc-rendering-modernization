"""One passive transaction. Never launch a game, stage the proxy or alter a profile."""
import hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import sys
import unittest
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import contact_trace as trace
import observe_contact as trial
from observe_scene import DISABLED, SceneObservation
from review_contact import analyze
from source_records import ROW
from source_delta import encode


def event(scene,kind,*data):
    return (scene,trace.NAMES.index(kind),*data,*([0]*(8-len(data))))


def profile():
    return dict(scene=dict(observer='outer'),version=69,native_version=trace.Contact.version,
                suppression=False,replacement=False,contact='contact')


def trial_env():
    token='a'*32
    env=dict.fromkeys(DISABLED,'0')
    env.update(SFC_PAIR_LINK='control',SFC_PERSISTENT_SCENE='1',SFC_PAIR_LAYER_BUS='layers',
               SFC_SCENE_OBS='Local\\SFCSceneObs_'+token,SFC_CONTACT_OBS='Local\\SFCContact_'+token)
    return env


class Archive(unittest.TestCase):
    def setUp(self):
        self.row=ROW.pack(*event(1,'open',0,0,1,0,1))
        raw=encode([self.row])
        self.packed=zlib.compress(raw)
        self.meta=dict(version=trace.Contact.version,events=1,closed=1,lost=0,suppression_allowed=False,
                       sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),compressed=len(self.packed))

    def test_limits_and_truncated_archive(self):
        self.assertEqual(list(trace.records(self.packed,self.meta)),[ROW.unpack(self.row)])
        for data in [self.packed+b'x',self.packed[:-1],self.packed+self.packed,b'']:
            with self.assertRaises(ValueError):
                trace.records(data,dict(self.meta,compressed=len(data)))
        for field,value in [('sha256','0'*64),('events',2),('version',69),('closed',0),
                            ('lost',1),('suppression_allowed',True),('bytes',trace.MAX+40)]:
            with self.assertRaises(ValueError):
                trace.records(self.packed,dict(self.meta,**{field:value}))

    def test_session_and_header_loss(self):
        fake=Mock()
        fake.validate.return_value=0
        meta=dict(pid=1,thread=2,hz=1000)
        for slot,value in [(0,5),(1,3),(2,trace.LIMIT),(3,1),(5,0),(6,1234),(8,0),
                           (8,trace.delta.MAX_ROWS+1)]:
            header=[1,2,0,0,0,1,1000,bytes(40),1,0,0,0,0]
            header[slot]=value
            fake.read.return_value=trace.HEADER.pack(*header)
            with self.assertRaises(ValueError):
                trace.Contact.snapshot(fake,1,meta)
        with self.assertRaises(ValueError):
            trace.Contact('Local\\SFCContact_'+'b'*32)

    def test_changing_header_is_not_a_close(self):
        fake=Mock()
        fake.validate.return_value=0
        header=trace.HEADER.pack(1,2,0,0,0,1,1000,bytes(40),1,0,0,0,0)
        fake.read.side_effect=[header,b'',header[:-1]]
        with self.assertRaisesRegex(ValueError,'still changing'):
            trace.Contact.snapshot(fake,1,dict(pid=1,thread=2,hz=1000))


class Joining(unittest.TestCase):
    def setUp(self):
        scene=SimpleNamespace(seq=1,frame=0,start=10,finish=20)
        self.scenes=[(scene,None,None,[],None,None)]
        self.rows=[event(1,'open',0,0,12,0,1),event(1,'accepted',5,1,0,3),
                   event(1,'accepted',8,1,3,3),event(1,'device',1,1,4,6,6,0,1,1),
                   event(1,'applied',1),event(1,'result',1,1,0x80004005),
                   event(1,'closed',1,1,2,0,6,24)]

    def read(self):
        return analyze(self.rows,dict(events=len(self.rows),unresolved=0,prelude=2,
                       other_thread=0,outstanding=0,untracked=0,lost=0),self.scenes)

    def test_two_spans_one_failed_call_and_later_close(self):
        report=self.read()
        self.assertEqual(report['counts']['matched_extents'],1)
        self.assertEqual(report['returns'],{'80004005':1})
        self.assertEqual(report['limits']['prelude'],2)
        self.assertFalse(report['gaps'])
        self.assertFalse(report['suppression_allowed'])

    def test_missing_result_or_range_is_visible(self):
        del self.rows[5]
        self.rows[2]=event(1,'accepted',8,1,4,3)
        self.assertEqual(self.read()['gaps'],{'range_extent':1,'unfinished':1})

    def test_scene_clocks_and_identity(self):
        self.rows[-1]=event(1,'closed',1,1,2,0,6,19)
        self.assertEqual(self.read()['gaps']['close_clock'],1)
        self.rows[0]=event(2,'open',0,0,12,0,1)
        with self.assertRaises(ValueError):
            self.read()


class Trial(unittest.TestCase):
    def setUp(self):
        p=self.trial=trial.ContactTrial([])
        p.env=trial_env()
        p.contact=Mock()
        p.contact.name=p.env['SFC_CONTACT_OBS']
        p.proof=profile()
        p.gate=p.component_path=trial.ORIGINAL
        p.controller_args=['controller','--dll',str(p.component_path)]
        p.pid=1234

    def test_explicit_opt_in(self):
        self.assertEqual(self.trial.argv,[])
        self.assertEqual(self.trial.missions,2)
        quick=trial.ContactTrial(['--text'])
        self.assertEqual((quick.missions,quick.argv),(1,[]))
        short=trial.ContactTrial(['--text','--execute'])
        self.assertEqual((short.missions,short.argv),(1,['--execute']))
        for args in [['--execute','--text'],['--text','--text'],['--text','--skip']]:
            with self.assertRaises(ValueError):
                trial.ContactTrial(args)
        self.assertEqual(trial.ContactTrial(['--execute']).argv,['--execute'])
        for args in (['--skip'],['--execute','--execute'],['--suppress'],['--two-missions']):
            with self.assertRaises(ValueError):
                trial.ContactTrial(args)

    def test_controller_only_substitutes_qualified_observer(self):
        p=self.trial
        with patch.object(SceneObservation,'_configure_controller'),patch.object(
               trial,'sha',side_effect=lambda path:'outer' if path==trial.ORIGINAL else 'contact'):
            p._configure_controller()
            self.assertEqual(p.controller_args,['controller','--dll',str(trial.stage.DLL)])
            self.assertEqual(p.gate,p.component_path)
            with self.assertRaises(ValueError):
                p._configure_controller()

    def test_reject_different_token_or_enabled_replacement(self):
        p=self.trial
        with patch.object(SceneObservation,'_configure_controller'):
            p.env['SFC_SCENE_OBS']='Local\\SFCSceneObs_'+'b'*32
            with self.assertRaises(ValueError):
                p._configure_controller()
            p.env=trial_env()
            p.env[DISABLED[0]]='1'
            with self.assertRaises(ValueError):
                p._configure_controller()

    def test_proof_cannot_change_behaviour(self):
        with patch.object(trial,'sha',side_effect=lambda path:'outer' if path==trial.ORIGINAL else 'contact'):
            for key,value in [('native_version',72),('native_version',71),('version',68),('replacement',True),
                              ('suppression',True),('contact','other')]:
                with self.assertRaises(ValueError):
                    trial.bound(trial.ORIGINAL,dict(profile(),**{key:value}))

    def test_no_mapping_read_during_recovery(self):
        p=self.trial
        p.normal=False
        p.error='Original fault.'
        with patch.object(SceneObservation,'_stop_extensions') as cleanup:
            p._stop_extensions()
            cleanup.assert_called_once()
        self.assertTrue(p.error.startswith('Original fault.'))
        p.contact.save.assert_not_called()
        p.contact.close.assert_called_once()

    def test_capture_error_preserves_cleanup(self):
        p=self.trial
        p.normal=True
        p.error=None
        p.summary={'pid':1234}
        p.work=Path('unused')
        p.contact.save.side_effect=ValueError('saturated')
        with patch.object(SceneObservation,'_stop_extensions',side_effect=RuntimeError('parent')):
            with self.assertRaisesRegex(RuntimeError,'parent'):
                p._stop_extensions()
        p.contact.close.assert_called_once()
        self.assertIn('saturated',p.error)

    def test_same_process_clock_and_translation_required(self):
        route=dict(pid=1,thread=2,hz=10,fixture=False,discarded=0,other_thread_events=0)
        meta=dict(pid=1,thread=2,hz=10,version=69,closed=trial.EVENT.size,bytes=trial.EVENT.size,
                  compressed=8,sha256='a'*64,discarded=0,other=0,peak_pending=1,capacity=trial.LIMIT)
        self.assertTrue(trial.valid(meta,route,1))
        for key,value in [('pid',2),('thread',3),('hz',20),('version',68),('closed',0),
                          ('discarded',1),('other',2),('capacity',1)]:
            self.assertFalse(trial.valid(dict(meta,**{key:value}),route,1))
        self.assertFalse(trial.valid(meta,dict(route,fixture=True),1))


if __name__=='__main__':
    unittest.main()
