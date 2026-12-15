"""Exercise the live poller with real worker threads, files and catalogue bytes."""
import ctypes as C
import json
from pathlib import Path
import struct
import sys
import tempfile
import threading
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

for part in ('src/rendering/ue','src/assets','src/transport','src/runtime'):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/part))
import test_ue_scene_definition as definitions
import test_damage_surface_preparation as shapes
from appearance_profile import defaults
from source_service import SourceService
import multi_scene as wire


class Channel:
    def __init__(self):
        self.base=wire.OFFSET+wire.ASSET_BASE+6*wire.ASSET_SLOT
        self.slot=C.create_string_buffer(wire.ASSET_SLOT)
        self.view=C.addressof(self.slot)-self.base

    def read(self,offset,n):
        assert self.base<=offset<=self.base+len(self.slot)-n
        return C.string_at(self.view+offset,n)

    def write(self,offset,data):
        if offset==wire.OFFSET+32:return
        assert self.base<=offset<=self.base+len(self.slot)-len(data)
        C.memmove(self.view+offset,data,len(data))

    def guard(self):
        return struct.unpack('<I',self.read(self.base,4))[0]


class DeferredTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder=Path(folder.name)
        self.channel=Channel()
        reader,self.snapshot,self.instance=definitions.DefinitionTests().fixture()
        reader.origins[7]['packet_bytes']=256
        reader.retired_epochs={}
        reader.admit=lambda:None
        reader.take_definition_requests=lambda:[]
        reader.observe_owners=lambda:[]
        reader.snapshot=lambda **kw:self.snapshot
        reader.close=lambda:None
        self.reader=reader
        receiver=NS(channel=self.channel,retain_assets=False,name='Local\\SFCBridge_'+'a'*32)
        profile=defaults()
        profile['values']['damage_projection_mode']='Surface stamps'
        with patch('appearance_profile.snapshot_from_environment',return_value='profile'), \
             patch('appearance_profile.load',return_value=profile):
            self.service=SourceService(receiver,Path('.'),42,self.folder,Path('unused'))
        self.service.reader.close()
        self.service.reader=reader
        reader.session=self.snapshot['session']=self.instance['session']=receiver.name
        self.worker=self.service.surfaces
        self.addCleanup(self.service.stop)
        self.gate=threading.Event()
        self.addCleanup(self.gate.set)
        self.started=threading.Event()
        self.surface=self.service.publisher.surface
        self.surface._layout=self.layout

    def layout(self,asset):
        self.started.set()
        if not self.gate.wait(5):raise TimeoutError('blocked fixture')
        n=len(asset.corners)
        return NS(uv=((.3,.4),)*n,regions=(0,)*n,stats={'accepted':1})

    def until(self,predicate):
        end=time.monotonic()+3
        while not predicate() and time.monotonic()<end:
            self.service.poll()
            time.sleep(.001)
        self.assertTrue(predicate())

    def test_blocked_fit_does_not_block_base_or_mutate_catalogue(self):
        self.until(self.started.is_set)
        self.until(lambda:self.channel.guard()==2)
        base=self.folder/'definitions'/('a'*64+'-3-7.json')
        original=base.read_bytes()
        data=json.loads(original)
        self.assertNotIn('ue_damage_projection',data)
        self.assertNotIn('ue_surface_damage',data)
        raw=self.channel.read(self.channel.base+8,wire.ASSET.size)
        self.channel.write(self.channel.base+4,struct.pack('<I',17))
        self.gate.set()
        self.until(lambda:self.channel.guard()==4)
        self.assertEqual(self.channel.read(self.channel.base+8,len(raw)),raw)
        self.assertEqual(wire.acknowledgement(self.channel,7),17)
        self.assertEqual(base.read_bytes(),original)
        extra=json.loads(base.with_suffix('.surface.json').read_text())
        self.assertEqual(extra['asset_reference'],base.name)
        for key in ('frames','session','owner_epoch','source_packet','source_packet_sha256','source_binding','asset','fragment'):
            self.assertEqual(extra[key],data[key])
        self.assertTrue(extra['ue_damage_projection']['qualified'])
        self.assertEqual(len(extra['ue_surface_damage']['uv']),3)
        self.assertEqual(self.worker.notified,1)
        with self.assertRaises(ValueError):wire.publish(self.channel,7,raw)
        with self.assertRaises(ValueError):wire.notify_definition(self.channel,7,raw[:-1]+bytes([raw[-1]^1]))
        self.channel.write(self.channel.base+8,b'X')
        with self.assertRaises(ValueError):wire.notify_definition(self.channel,7,raw)
        self.assertEqual(self.channel.guard(),4)

    def test_notification_rejects_unpublished_busy_and_wrapping_guards(self):
        self.until(lambda:self.channel.guard()==2)
        raw=self.worker.catalogue[7]
        for generation in (0,3,0xfffffffe):
            self.channel.write(self.channel.base,struct.pack('<I',generation))
            with self.assertRaises(ValueError):wire.notify_definition(self.channel,7,raw)
            self.assertEqual(self.channel.guard(),generation)
        self.channel.write(self.channel.base,struct.pack('<I',2))
        self.gate.set()
        self.until(lambda:self.channel.guard()==4)

    def test_optional_fit_starts_only_after_base_publication(self):
        publish=self.service.publisher.publish
        def slow(*args):
            if not self.gate.wait(5):raise TimeoutError('base blocked')
            return publish(*args)
        self.service.publisher.publish=slow
        self.surface._layout=lambda _:NS(uv=((0,0),)*3,regions=(0,)*3,stats={'accepted':1})
        self.service.poll()
        self.assertFalse(self.worker.jobs.pending)
        self.assertTrue(self.worker.queue)
        self.assertEqual(self.channel.guard(),0)
        self.gate.set()
        self.until(lambda:self.channel.guard()==4)

    def test_parent_admitted_after_fragment_base_survives_retirement(self):
        r=self.reader;shape=shapes.fixture()
        r.origins[7]['fragment']={'parent_owner_epoch':1}
        r.assets['a'*64].__dict__.update(vars(shape.assets['b']))
        self.gate.set()
        self.until(lambda:self.channel.guard()==2)
        self.assertIn(7,self.worker.waiting)
        self.assertFalse(self.started.is_set())
        r.origins[1]={'fragment':None}
        r.assets['parent']=shape.assets['a']
        r.revisions[1]=('parent',1,1,1)
        r.retired_epochs[1]=12
        self.until(lambda:self.channel.guard()==4)
        self.assertEqual(self.worker.jobs.completed,1)

    def test_retired_owner_never_notifies(self):
        self.until(lambda:self.channel.guard()==2)
        self.reader.retired_epochs[3]=20
        self.gate.set()
        self.until(lambda:not self.worker.jobs.pending)
        self.assertEqual(self.channel.guard(),2)

    def test_stale_session_never_notifies(self):
        self.until(lambda:self.channel.guard()==2)
        self.reader.session='other-session'
        self.gate.set()
        self.until(lambda:not self.worker.jobs.pending)
        self.assertEqual(self.channel.guard(),2)

    def test_cancel_drains_pending_without_notification(self):
        self.until(lambda:self.channel.guard()==2)
        self.gate.set()
        self.worker.close()
        self.service.poll()
        self.assertEqual(self.channel.guard(),2)
        self.assertFalse(self.worker.jobs.pending)

    def test_changed_parent_set_during_fit_does_not_publish_ambiguous_map(self):
        r=self.reader;shape=shapes.fixture()
        r.origins[7]['fragment']={'parent_owner_epoch':1}
        r.assets['a'*64].__dict__.update(vars(shape.assets['b']))
        r.origins[1]={'fragment':None}
        r.assets['parent']=shape.assets['a']
        r.revisions[1]=('parent',1,1,1)
        self.until(self.started.is_set)
        r.origins[2]={'fragment':None}
        parent=r.assets['parent']
        r.assets['other']=NS(geometry_content='other',positions=parent.positions,
                             corners=parent.corners[:-3],polygons=parent.polygons[:-1])
        r.revisions[2]=('other',1,1,1)
        self.gate.set()
        self.until(lambda:7 in self.worker.waiting and self.channel.guard()==2)
        self.assertIn('ambiguous',self.worker.unqualified[7])
        for _ in range(5):self.service.poll()
        self.assertEqual(self.worker.jobs.completed,2)
        self.assertEqual(self.channel.guard(),2)

    def test_offline_publisher_is_inline_and_legacy_mode_unchanged(self):
        profile=defaults()
        profile['values']['damage_projection_mode']='Surface stamps'
        self.gate.set()
        publisher=definitions.DefinitionPublisher(self.folder/'offline',appearance=profile)
        publisher.surface._layout=self.layout
        path=publisher.publish(self.reader,self.snapshot,self.instance)
        self.assertIn('ue_surface_damage',json.loads(path.read_text()))
        profile['values']['damage_projection_mode']='SFC-derived'
        publisher=definitions.DefinitionPublisher(self.folder/'legacy',appearance=profile,deferred_surface=True)
        self.assertFalse(publisher.deferred_surface)
        path=publisher.publish(self.reader,self.snapshot,self.instance)
        self.assertNotIn('ue_damage_projection',json.loads(path.read_text()))

    def test_fit_failure_keeps_base(self):
        def fail(_):raise ValueError('bad optional layout')
        self.surface._layout=fail
        self.until(lambda:self.channel.guard()==2 and 7 in self.worker.failures)
        self.assertIn('bad optional layout',self.worker.failures[7])


if __name__=='__main__':unittest.main()
