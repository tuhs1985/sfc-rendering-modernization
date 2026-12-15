"""Controlled slow work must not block live polling or fast completions."""
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/rendering/ue'))
from background_preparation import PreparationPool,ImageCache
for part in ('src/assets','src/transport','src/runtime'):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/part))

class PreparationTests(unittest.TestCase):
    def test_normal_service_and_standalone_entrypoints_enable_background_preparation(self):
        from source_service import SourceService
        from types import SimpleNamespace as NS
        with tempfile.TemporaryDirectory() as folder:
            receiver=NS(retain_assets=False,name='Local\\SFCBridge_'+'a'*32)
            service=SourceService(receiver,Path('.'),42,Path(folder),Path('ue.exe'))
            try:
                self.assertEqual(service.reader.preparation.limit,4)
                self.assertEqual(service.definition_jobs.limit,1)
            finally:service.reader.close();service.definition_jobs.close()

    def test_damage_manifest_attachment_does_not_load_artwork_at_startup(self):
        from source_service import SourceService
        from types import SimpleNamespace as NS
        from unittest.mock import patch
        from appearance_profile import defaults
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder)
            profile=defaults()
            profile['values'].update(damage_projection_mode='Surface stamps',
                                     damage_surface_density=1.5,damage_surface_scar_scale=1.25)
            # Use the actual profile writer/loader contract below.
            import json
            path=folder/'appearance.json';path.write_text(json.dumps(profile))
            receiver=NS(retain_assets=False,name='Local\\SFCBridge_'+'a'*32)
            with patch('damage_resources.manifest',return_value=folder/'sources.json'), \
                 patch('damage_footprint.load',side_effect=AssertionError('startup image IO')) as load:
                service=SourceService(receiver,Path('.'),42,folder,Path('ue.exe'),
                    environment={'SFC_DAMAGE_TEXTURES':'1','SFC_UE_APPEARANCE_PROFILE':str(path)})
                try:
                    self.assertEqual(service.publisher.surface._manifest,folder/'sources.json')
                    self.assertFalse(service.publisher.surface._footprint_attempted)
                    load.assert_not_called()
                finally:
                    service.reader.close();service.definition_jobs.close()
                    if service.surfaces:service.surfaces.close()

    def test_slow_definition_write_keeps_live_frames_moving_and_discards_retired_owner(self):
        from source_service import SourceService
        from types import SimpleNamespace as NS
        gate=threading.Event();started=threading.Event();admitted=[]
        def publish(*args):started.set();gate.wait(2);return 'file'
        service=SourceService.__new__(SourceService)
        service.process=None;service.frames=0;service.anchor=None;service.published=set();service.discarded_definitions=set()
        service.publisher=NS(publish=publish);service.definition_jobs=PreparationPool(1)
        service.definition_queue={}
        snapshot={'session':'session','source_pid':42,'instances':[{'revision':1,'owner_epoch':7}]}
        service.reader=NS(admit=lambda:None,observe_owners=lambda:[],snapshot=lambda **kw:snapshot,
                          take_definition_requests=lambda:[],
                          revisions={1:('hash',7,8,9)},retired_epochs={},session='session',source_pid=42,
                          origins={1:dict(packet_sha256='identity')})
        service.choose_anchor=lambda rows:None
        service._publish_catalogue=lambda rev:admitted.append(rev)
        try:
            service.poll();self.assertTrue(started.wait(1))
            for _ in range(5):service.poll()
            self.assertEqual(service.frames,6);self.assertFalse(admitted)
            service.reader.retired_epochs[7]=10;gate.set()
            end=time.monotonic()+1
            while service.definition_jobs.pending and time.monotonic()<end:service.poll();time.sleep(.001)
            self.assertFalse(admitted);self.assertEqual(service.discarded_definitions,{1})
        finally:gate.set();service.definition_jobs.close()

    def test_actual_reader_keeps_polling_and_acks_only_completed_preparation(self):
        from source_reader import SourceReader
        from types import SimpleNamespace as NS
        gate=threading.Event();started=threading.Event();acks=[]
        channel=NS(asset_transfer=lambda slot:(1,1,7,b'mesh',b'refs') if slot==0 and not acks else None,
                   acknowledge=lambda slot,generation:acks.append((slot,generation)))
        receiver=NS(retain_assets=False,name='Local\\SFCBridge_'+'a'*32,channel=channel,break_models=False,revisions={})
        reader=SourceReader(receiver,Path('.'),42)
        reader.source_header=lambda:{}
        reader.enable_background()
        def slow(*args):started.set();gate.wait(3);return ('identity',{'header':[0]*4+[7]},'prepared')
        installed=[]
        reader._prepare_transfer=slow
        reader._install_prepared=lambda revision,mesh,prepared:installed.append(revision)
        try:
            reader.admit();self.assertTrue(started.wait(1))
            for _ in range(5):reader.admit()
            self.assertFalse(acks);self.assertFalse(installed)
            gate.set();end=time.monotonic()+1
            while not acks and time.monotonic()<end:reader.admit();time.sleep(.001)
            self.assertEqual(acks,[(0,1)]);self.assertEqual(installed,[1])
        finally:gate.set();reader.close()

    def test_changed_session_is_rejected_before_completed_job_acknowledgement(self):
        from source_reader import SourceReader
        from types import SimpleNamespace as NS
        acks=[]
        channel=NS(asset_transfer=lambda slot:(1,1,7,b'mesh',b'refs') if slot==0 else None,
                   acknowledge=lambda *args:acks.append(args))
        receiver=NS(retain_assets=False,name='Local\\SFCBridge_'+'a'*32,channel=channel,break_models=False,revisions={})
        reader=SourceReader(receiver,Path('.'),42);reader.source_header=lambda:{};reader.enable_background()
        reader._prepare_transfer=lambda *args:('identity',{'header':[0]*4+[7]},None)
        try:
            reader.admit()
            end=time.monotonic()+1
            while not next(iter(reader.preparation.pending.values())).done() and time.monotonic()<end:time.sleep(.001)
            def changed():raise ValueError('Source process stopped or changed')
            reader.source_header=changed
            with self.assertRaisesRegex(ValueError,'stopped or changed'):reader.admit()
            self.assertFalse(acks);self.assertFalse(reader.revisions)
        finally:reader.close()

    def test_slow_first_job_does_not_block_fast_result(self):
        gate=threading.Event();started=threading.Event()
        def slow():started.set();gate.wait(5);return 'slow'
        pool=PreparationPool(2)
        try:
            self.assertTrue(pool.submit('a',slow));self.assertTrue(started.wait(1))
            self.assertTrue(pool.submit('b',lambda:'fast'))
            self.assertFalse(pool.submit('c',lambda:None))
            end=time.monotonic()+1;ready=[]
            while not ready and time.monotonic()<end:ready=pool.ready();time.sleep(.001)
            self.assertEqual(ready,[('b','fast')]);self.assertIn('a',pool.pending)
        finally:gate.set();pool.close()
        self.assertFalse(pool.submit('after',lambda:None))

    def test_failure_propagates_and_shutdown_joins_running_job(self):
        pool=PreparationPool(1)
        def bad():raise ValueError('corrupt input')
        pool.submit('bad',bad)
        end=time.monotonic()+1
        while not pool.pending['bad'].done() and time.monotonic()<end:time.sleep(.001)
        with self.assertRaisesRegex(ValueError,'corrupt'):pool.ready()
        pool.close();pool.close();self.assertFalse(pool.pending)

    def test_images_single_flight_and_actual_file_read(self):
        cache=ImageCache();gate=threading.Event();started=threading.Event();calls=[]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'image';path.write_bytes(b'original')
            def load():calls.append(1);started.set();gate.wait(2);return path.read_bytes()
            pool=PreparationPool(2)
            try:
                pool.submit(1,lambda:cache.get('image',load));self.assertTrue(started.wait(1))
                pool.submit(2,lambda:cache.get('image',load));gate.set()
                results=[];end=time.monotonic()+2
                while len(results)<2 and time.monotonic()<end:results+=pool.ready();time.sleep(.001)
                self.assertEqual(len(calls),1);self.assertEqual(sorted(v for _,v in results),[b'original']*2)
            finally:gate.set();pool.close()

if __name__=='__main__':unittest.main()
