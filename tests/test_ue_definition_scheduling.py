"""A retained definition queue must progress independently of source-frame arrival."""
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace as NS
import unittest

for part in ('src/rendering/ue','src/assets','src/transport','src/runtime'):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/part))
from background_preparation import PreparationPool
from source_service import SourceService


class DefinitionScheduling(unittest.TestCase):
    def test_pack_capability_belongs_to_the_selected_package(self):
        import json,tempfile
        from source_service import supports_image_pack
        with tempfile.TemporaryDirectory() as tmp:
            package=Path(tmp)/'package/Windows'
            direct=package/'SFCUEWrapper/Binaries/Win64/SFCUEWrapper-Win64-Shipping.exe'
            receipt=Path(tmp)/'build-receipt.json'
            self.assertFalse(supports_image_pack(direct))
            for version,path,expected in [(None,package,False),(1,package.parent,False),(1,package,True)]:
                receipt.write_text(json.dumps(dict(package=str(path),image_pack_version=version)))
                for exe in (package/'SFCUEWrapper.exe',direct):
                    self.assertEqual(supports_image_pack(exe),expected)

    def test_moved_package_requires_matching_renderer(self):
        import hashlib,json,tempfile
        from source_service import supports_image_pack
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            windows=root/'package/Windows'
            direct=windows/'SFCUEWrapper/Binaries/Win64/SFCUEWrapper-Win64-Shipping.exe'
            direct.parent.mkdir(parents=True)
            direct.write_bytes(b'qualified')
            receipt=root/'build-receipt.json'
            build=dict(package=str(root/'old/package/Windows'),image_pack_version=1,
                       renderer_sha256=hashlib.sha256(direct.read_bytes()).hexdigest())
            receipt.write_text(json.dumps(build))
            self.assertTrue(supports_image_pack(direct))
            self.assertTrue(supports_image_pack(windows/'SFCUEWrapper.exe'))
            self.assertFalse(supports_image_pack(direct.with_name('other.exe')))
            direct.write_bytes(b'unrelated')
            self.assertFalse(supports_image_pack(direct))
            build['package']=str(windows)
            receipt.write_text(json.dumps(build))
            self.assertFalse(supports_image_pack(direct))

    def fixture(self,anchor=8):
        service=SourceService.__new__(SourceService)
        instances=[dict(owner_epoch=r,revision=r,asset='a'*64) for r in (7,8,9)]
        snapshot=dict(session='session',source_pid=42,anchor=anchor,anchor_revision=anchor,
                      instances=instances,sequence=1)
        frames=[snapshot]
        reader=NS(session='session',source_pid=42,retired_epochs={},
                  revisions={r:('a'*64,r,10+r,20+r) for r in (7,8,9)},
                  origins={r:dict(packet_sha256=str(r)*64) for r in (7,8,9)},
                  admit=lambda:None,observe_owners=lambda:[],
                  take_definition_requests=lambda:[],
                  snapshot=lambda **kw:frames.pop(0) if frames else None)
        service.reader=reader;service.process=None;service.frames=0;service.last=None
        service.anchor=(7,7)  # Deliberately differs from the sealed frame anchor.
        service.published=set();service.discarded_definitions=set();service.definition_queue={}
        service.definition_jobs=PreparationPool(1);service.surfaces=None
        calls=[];published=[];gate=threading.Event();started=threading.Event()
        def publish(reader,frame,instance):
            calls.append(instance['revision']);started.set();gate.wait(3);return 'definition'
        service.publisher=NS(publish=publish)
        def catalogue(revision):published.append(revision);service.published.add(revision)
        service._publish_catalogue=catalogue
        self.addCleanup(service.definition_jobs.close)
        self.addCleanup(gate.set)
        return service,reader,frames,snapshot,calls,published,gate,started

    def drain(self,service,count,published):
        end=time.monotonic()+2
        while len(published)<count and time.monotonic()<end:service.poll();time.sleep(.001)
        self.assertEqual(len(published),count)

    def test_new_optional_work_waits_for_decode_and_publication(self):
        service,reader,_,_,_,published,gate,started=self.fixture()
        reader.preparation=NS(pending={4:object()})
        service.receiver=NS(channel=object())
        starts=[]
        service.surfaces=NS(library=NS(awaiting={}),enqueue=lambda *args:None,
            poll=lambda *args,allow_start:starts.append(allow_start))
        service.poll()
        self.assertTrue(started.wait(1))
        gate.set()
        self.drain(service,3,published)
        self.assertFalse(any(starts))
        reader.preparation.pending.clear()
        service.poll()
        self.assertTrue(starts[-1])

    def test_sealed_anchor_first_and_queue_drains_without_another_frame(self):
        service,reader,frames,snapshot,calls,published,gate,started=self.fixture()
        service.poll();self.assertTrue(started.wait(1))
        self.assertEqual(calls,[8]);self.assertFalse(published)
        self.assertEqual(set(service.definition_queue),{7,9})
        gate.set();self.drain(service,3,published)
        self.assertEqual(calls,[8,7,9]);self.assertEqual(published,[8,7,9])
        self.assertEqual(service.frames,1);self.assertFalse(service.definition_queue)

    def test_retired_and_changed_pending_requests_never_publish(self):
        service,reader,frames,snapshot,calls,published,gate,started=self.fixture()
        service.poll();self.assertTrue(started.wait(1))
        reader.retired_epochs[7]=2;reader.origins[9]['packet_sha256']='changed'
        gate.set();self.drain(service,1,published)
        self.assertEqual(calls,[8]);self.assertEqual(service.discarded_definitions,{7,9})

    def test_living_offscreen_requests_survive_and_latest_anchor_gets_next_slot(self):
        service,reader,frames,snapshot,calls,published,gate,started=self.fixture()
        service.poll();self.assertTrue(started.wait(1))
        # Owner7 leaves view, but remains alive. Owner9 becomes the actual anchor.
        frames.append(dict(snapshot,anchor=9,anchor_revision=9,instances=[snapshot['instances'][2]],sequence=2))
        service.poll();gate.set();self.drain(service,3,published)
        self.assertEqual(calls,[8,9,7]);self.assertEqual(published,[8,9,7])

    def test_retired_inflight_completion_does_not_block_remaining_queue(self):
        service,reader,frames,snapshot,calls,published,gate,started=self.fixture()
        service.poll();self.assertTrue(started.wait(1));reader.retired_epochs[8]=2
        gate.set();self.drain(service,2,published)
        self.assertEqual(published,[7,9]);self.assertIn(8,service.discarded_definitions)

    def test_observation_ready_after_decode_enters_queue_without_new_render_frame(self):
        service,reader,frames,snapshot,calls,published,gate,started=self.fixture()
        frames.clear()
        ready=[(snapshot,snapshot['instances'][1])]
        reader.take_definition_requests=lambda: [ready.pop()] if ready else []
        service.poll();self.assertTrue(started.wait(1))
        gate.set();self.drain(service,1,published)
        self.assertEqual(calls,[8]);self.assertEqual(published,[8])
        self.assertEqual(service.frames,0);self.assertIsNone(service.last)


if __name__=='__main__':unittest.main()
