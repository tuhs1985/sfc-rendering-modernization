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

    def enable_prepared(self):
        self.instance['damage']=dict(owner_epoch=3,revision=7,qualified=1,family=0)
        self.reader.game_root=self.folder
        self.reader.origins[7].update(model_filename='assets/models/test/test.mod',
                                      prepared_model=('assets/models/test/test.mod','f'*64,0))
        self.worker.library.selection=NS(library=NS(marker=self.folder/'selected.json'),damage={'index':{}})
        self.gate.set()

    def test_first_valid_family_prefers_library_even_without_prepared_geometry(self):
        from deferred_library import Binding
        self.enable_prepared()
        self.worker.library.selection=None
        del self.reader.origins[7]['prepared_model']
        fake=NS(uv=[[.1,.2]]*3,regions=[0]*3,stats={'accepted':1},payload={'lookup':'a'*64})
        with patch('deferred_library.resolve',return_value=Binding('test',0,0,'source','layout','atlas')), \
                patch('deferred_library.stage',return_value=fake):
            self.until(lambda:self.channel.guard()>=4)
            self.assertFalse(self.started.is_set())
            self.assertEqual(self.worker.notified,1)
            self.assertIn(7,self.worker.library.maps)

    def test_prepared_hit_publishes_base_without_racing_the_ordinary_fitter(self):
        from deferred_library import Binding
        self.enable_prepared()
        release=threading.Event()
        self.addCleanup(release.set)
        active=threading.Event()
        def lookup(*args,**kw):
            active.set()
            release.wait(4)
            return Binding('test',0,0,'source','layout','atlas')
        fake=NS(uv=[[.1,.2]]*3,regions=[0]*3,stats={'accepted':1},payload={'lookup':'a'*64})
        with patch('deferred_library.resolve',side_effect=lookup),patch('deferred_library.stage',return_value=fake):
            self.until(active.is_set)
            self.assertIn(7,self.service.published)
            for _ in range(10):self.service.poll()
            release.set()
            self.until(lambda:self.worker.prepared_binding(self.reader,7) is not None)
            self.until(lambda:self.channel.guard()>=4)
            self.assertFalse(self.started.is_set())
            self.assertEqual(1,self.worker.notified)
            self.assertEqual(1,self.worker.library.hits)

    def test_prepared_miss_releases_ordinary_fitter(self):
        self.enable_prepared()
        with patch('deferred_library.resolve',return_value=None):
            self.until(lambda:self.channel.guard()==4)
        self.assertTrue(self.started.is_set())
        self.assertEqual(1,self.worker.library.misses)

    def test_blocked_library_does_not_block_ordinary_surface_or_retirement(self):
        self.instance['damage']=dict(owner_epoch=3,revision=7,qualified=1,family=0)
        self.reader.game_root=self.folder
        self.reader.origins[7]['model_filename']='assets/models/test/test.mod'
        started=threading.Event()
        release=threading.Event()
        self.addCleanup(release.set)
        self.gate.set()
        def blocked(*args):
            started.set()
            release.wait(5)
            return 'late'
        with patch('deferred_library.resolve',side_effect=blocked):
            self.until(started.is_set)
            self.assertIn(7,self.service.published)
            self.until(lambda:self.channel.guard()==4)
            self.reader.retired_epochs[3]=1
            release.set()
            self.until(lambda:not self.worker.library.jobs.pending)
            self.assertNotIn(7,self.worker.library.ready)

    def test_family_arrives_after_publication(self):
        self.reader.game_root=self.folder
        self.reader.origins[7]['model_filename']='assets/models/test/test.mod'
        self.gate.set()
        with patch('deferred_library.resolve',return_value='verified') as resolve:
            self.until(lambda:self.channel.guard()==4)
            self.instance['damage']=dict(owner_epoch=9,revision=7,qualified=1,family=0)
            self.service.poll()
            self.assertIn(7,self.worker.library.awaiting)
            self.instance['damage']['owner_epoch']=3
            self.until(lambda:self.worker.prepared_binding(self.reader,7)=='verified')
            self.service.poll()
            resolve.assert_called_once()

    def test_upgrade_after_legacy_read_lock(self):
        import os
        from deferred_library import Binding
        self.instance['damage']=dict(owner_epoch=3,revision=7,qualified=1,family=0)
        self.reader.game_root=self.folder
        self.reader.origins[7]['model_filename']='assets/models/test/test.mod'
        self.gate.set()
        release=threading.Event()
        self.addCleanup(release.set)
        def lookup(*args):
            release.wait(3)
            return Binding('test',0,0,'source','layout','atlas')
        fake=NS(uv=[[.1,.2]]*3,regions=[0]*3,stats={'accepted':1},payload={'lookup':'a'*64})
        replace=os.replace
        locked=[]
        def deny_once(src,dst):
            if str(dst).endswith('.surface.json') and not locked:
                locked.append(True)
                raise PermissionError()
            replace(src,dst)
        with patch('deferred_library.resolve',side_effect=lookup), patch('deferred_library.stage',return_value=fake):
            self.until(lambda:self.channel.guard()==4)
            with patch('deferred_surface.os.replace',side_effect=deny_once):
                release.set()
                self.until(lambda:self.channel.guard()==6)
        self.assertTrue(locked)
        sidecar=next(self.worker.publisher.folder.glob('*.surface.json'))
        self.assertEqual(json.loads(sidecar.read_bytes())['ue_surface_damage']['lookup'],'a'*64)
        self.assertFalse(self.worker.failures)

    def test_unrelated_owner_can_finish_while_first_lookup_waits(self):
        from deferred_library import DeferredLibrary
        library=DeferredLibrary({})
        self.addCleanup(library.close)
        self.addCleanup(self.gate.set)
        reader=self.reader
        reader.game_root=self.folder
        catalogue={}
        for revision in (7,8):
            owner=revision-4
            name=f'assets/models/{revision}.mod'
            reader.revisions[revision]=('a'*64,owner,53,59)
            reader.origins[revision]=dict(packet_sha256='e'*64,model_filename=name)
            instance=dict(self.instance,owner_epoch=owner,revision=revision,
                          damage=dict(owner_epoch=owner,revision=revision,qualified=1,family=0))
            meta=self.worker.publisher.metadata(reader,dict(self.snapshot,instances=[instance]),instance)
            library.enqueue(reader,meta,instance)
        current=self.worker._current
        def read(game,name,*args):
            if name.endswith('7.mod'):
                self.started.set()
                self.gate.wait(5)
            return name
        with patch('deferred_library.resolve',side_effect=read):
            library.poll(reader,catalogue,current,True)
            self.assertFalse(library.jobs.pending)
            catalogue.update({7:b'first',8:b'second'})
            library.poll(reader,catalogue,current,True)
            self.assertTrue(self.started.wait(1))
            deadline=time.monotonic()+2
            while time.monotonic()<deadline and 8 not in library.ready:
                library.poll(reader,catalogue,current,True)
                time.sleep(.001)
            self.assertEqual(library.binding(reader,8,current),'assets/models/8.mod')
            self.assertIsNone(library.binding(reader,7,current))
            reader.origins[8]['packet_sha256']='f'*64
            self.assertIsNone(library.binding(reader,8,current))
            self.gate.set()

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

    def test_fragment_uses_qualified_retired_parent_map_on_first_notification(self):
        r=self.reader
        shape=shapes.fixture()
        r.origins[7]['fragment']={'parent_owner_epoch':1}
        r.assets['a'*64].__dict__.update(vars(shape.assets['b']))
        r.origins[1]={'fragment':None}
        r.assets['parent']=shape.assets['a']
        r.revisions[1]=('parent',1,1,1)
        r.retired_epochs[1]=12
        n=len(r.assets['parent'].corners)
        self.worker.library.maps[1]=NS(uv=((.1,.2),)*n,regions=(0,)*n,
            stats={'accepted':1},payload={'lookup':'ready','cards':'sheet'})
        self.gate.set()
        self.until(lambda:self.channel.guard()==4)
        self.assertFalse(self.started.is_set())
        self.assertFalse(self.surface.pending_alignment)
        self.assertEqual(self.worker.jobs.completed,1)
        self.assertFalse(self.worker.jobs.pending or self.worker.upgrades)
        path,=self.service.publisher.folder.glob('*.surface.json')
        self.assertEqual(json.loads(path.read_text())['ue_surface_damage']['cards'],'sheet')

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
