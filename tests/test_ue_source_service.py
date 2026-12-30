"""Read-only UE parent policy; no game or graphics device required."""
import importlib.util
from pathlib import Path
import struct
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
for part in ('src/rendering/ue','src/transport','src/assets','src/runtime','src/session'):
    sys.path.insert(0,str(ROOT/part))
from source_reader import SourceReader


class SourceServiceTests(unittest.TestCase):
    def test_fragment_definition_exchange_is_bounded_and_exact(self):
        import os,hashlib,mmap,uuid
        if os.name!='nt':self.skipTest('Windows named mappings')
        from scene_definition import DefinitionPublisher
        publisher=DefinitionPublisher(ROOT)
        session='Local\\SFCBridge_'+uuid.uuid4().hex
        data=b'{"example":"resident"}'
        try:
            publisher._resident_fragment(session,1,1,b'x'*65536)
            self.assertEqual(publisher.fragment_views,[])
            for n in range(20):
                publisher._resident_fragment(session,2147483649,n,data)
            self.assertEqual(len(publisher.fragment_views),16)
            with mmap.mmap(-1,65536,tagname=session+'_BRK1_2147483649_19',access=mmap.ACCESS_READ) as view:
                self.assertEqual(view[:36+len(data)],struct.pack('<I',len(data))+hashlib.sha256(data).digest()+data)
        finally:
            publisher.close_fragment_views()
        self.assertEqual(publisher.fragment_views,[])

    def test_only_fragment_work_shortens_idle_polling(self):
        from source_service import SourceService
        reader=NS(fragment_jobs=set(),origins={2:dict(fragment=None),3:dict(fragment={'index':0})})
        service=NS(reader=reader,definition_jobs=NS(pending={2:object()}))
        self.assertEqual(SourceService.poll_interval(service),.005)
        reader.fragment_jobs.add(3)
        self.assertLess(SourceService.poll_interval(service),.005)
        reader.fragment_jobs.clear()
        service.definition_jobs.pending={3:object()}
        self.assertLess(SourceService.poll_interval(service),.005)
        service.definition_jobs.pending.clear()
        self.assertEqual(SourceService.poll_interval(service),.005)

    def test_busy_owner_retries_once_without_reusing_stale_state(self):
        import multi_scene as wire
        header=struct.pack('<16I',wire.MAGIC,3,wire.STORE_BYTES,42,*([0xaaaaaaaa]*4),*([0]*8))
        channel=NS(read=lambda offset,size:header,owner_indices=lambda:[0])
        reader=SourceReader(NS(retain_assets=False,name='Local\\SFCBridge_'+'a'*32,channel=channel),ROOT,42)
        def state(owner,frame,status=1):
            row=[0]*96
            row[1],row[2],row[4],row[7]=owner,frame,status,owner
            return row
        def observe(*values):
            samples=iter(values)
            channel.sample_owner=lambda index:next(samples)
            result=reader.observe_owners()
            self.assertEqual(list(samples),[])
            return result
        self.assertEqual(observe(None),[])
        self.assertEqual(observe(state(1,10)),[state(1,10)])
        self.assertEqual(observe(None,state(1,11)),[state(1,11)])
        self.assertEqual(observe(None,None),[])
        self.assertEqual(observe(None,state(2,12)),[state(2,12)])
        self.assertEqual(reader.retired_epochs,{1:12})
        self.assertEqual(observe(None,state(2,13,2)),[state(2,13,2)])
        self.assertEqual(reader.retired_epochs,{1:12,2:13})
        self.assertEqual(observe(None),[])

    def test_source_light_bootstrap_is_backend_neutral_and_output_only(self):
        from test_source_effect_lights import Channel
        from light_transport import initialize_native,RAW_OFFSET,RAW_BYTES
        from effect_light_source import SOURCE_OFFSET,SOURCE_BYTES
        from source_service import source_environment,SourceService
        from native_output_service import additive_environment
        c=Channel()
        with patch.dict(sys.modules,{'effect_lights':None}):initialize_native(c,observe_effects=True)
        self.assertEqual(c.writes,[(SOURCE_OFFSET,SOURCE_BYTES),(RAW_OFFSET,RAW_BYTES)])
        self.assertEqual(struct.unpack('<I',c.read(SOURCE_OFFSET+40,4))[0],1)
        env=source_environment({},'session','source',ROOT/'StarFleetOP.exe')
        self.assertNotIn('SFC_D3D9_SHARED_LIGHTS',env)
        env=additive_environment(env)
        self.assertEqual(env['SFC_NATIVE_LIGHT_DISCOVERY'],'1')
        self.assertEqual(env['SFC_D3D9_SHARED_LIGHTS'],'1')
        fake=NS(executable=Path('UE.exe'),reader=NS(session='source',source_pid=42),publisher=NS(folder=ROOT),environment=env)
        self.assertIn('-SFCSourceEffectLights',SourceService.arguments(fake))
        fake.environment={}
        self.assertNotIn('-SFCSourceEffectLights',SourceService.arguments(fake))
    def test_unattached_source_is_passive_not_wrong_pid(self):
        import multi_scene as wire
        session='Local\\SFCBridge_'+'a'*32
        header=struct.pack('<16I',wire.MAGIC,3,wire.STORE_BYTES,0,*([0xaaaaaaaa]*4),*([0]*8))
        receiver=NS(retain_assets=False,name=session,channel=NS(read=lambda offset,size:header))
        self.assertIsNone(SourceReader(receiver,ROOT,42).snapshot())

    def test_retirement_does_not_wait_for_new_coherent_frame(self):
        import multi_scene as wire
        session='Local\\SFCBridge_'+'a'*32
        header=struct.pack('<16I',wire.MAGIC,3,wire.STORE_BYTES,42,*([0xaaaaaaaa]*4),*([0]*8))
        state=[0]*96;state[1]=3;state[2]=101;state[4]=2;state[7]=2
        channel=NS(read=lambda offset,size:header,owner_indices=lambda:[0],sample_owner=lambda index:state)
        receiver=NS(retain_assets=False,name=session,channel=channel)
        r=SourceReader(receiver,ROOT,42)
        with patch('source_reader.frame_snapshot',return_value=None):
            self.assertIsNone(r.snapshot())
        self.assertEqual(r.retired_epochs,{3:101})
    def test_recycled_slot_retires_old_epoch_but_absence_does_not(self):
        import multi_scene as wire
        session='Local\\SFCBridge_'+'a'*32
        header=struct.pack('<16I',wire.MAGIC,3,wire.STORE_BYTES,42,*([0xaaaaaaaa]*4),*([0]*8))
        state=[0]*96;state[1]=3;state[2]=101;state[4]=1;state[7]=2
        present=[0]
        channel=NS(read=lambda offset,size:header,owner_indices=lambda:present,sample_owner=lambda index:state)
        r=SourceReader(NS(retain_assets=False,name=session,channel=channel),ROOT,42)
        with patch('source_reader.frame_snapshot',return_value=None):
            r.snapshot();present.clear();r.snapshot();self.assertEqual(r.retired_epochs,{})
            present.append(0);state[1]=4;state[2]=102;r.snapshot()
        self.assertEqual(r.retired_epochs,{3:102})
    def test_old_sealed_anchor_is_not_returned_as_an_empty_current_scene(self):
        import multi_scene as wire
        session='Local\\SFCBridge_'+'a'*32
        header=struct.pack('<16I',wire.MAGIC,3,wire.STORE_BYTES,42,*([0xaaaaaaaa]*4),*([0]*8))
        state=[0]*96;state[1]=3;state[2]=101;state[4]=2;state[7]=2
        channel=NS(read=lambda offset,size:header,owner_indices=lambda:[0],sample_owner=lambda index:state)
        r=SourceReader(NS(retain_assets=False,name=session,channel=channel),ROOT,42)
        raw=bytearray(wire.FRAME_BYTES);struct.pack_into('<QQ4I',raw,0,1,1,100,3,2,1)
        old=list(state);old[2]=100;old[4]=old[48]=1;old[94]=1;struct.pack_into('<96I',raw,32,*old)
        with patch('source_reader.frame_snapshot',return_value=(100,1,raw)):
            self.assertIsNone(r.snapshot())
        self.assertEqual(len(r.pending_retirements),1)
        self.assertEqual(r.last_sequence,0)

    def test_environment_is_explicitly_non_inserting(self):
        from source_service import source_environment
        env=source_environment({'PATH':'retained','SFC_NATIVE_INSERTION_GATE':'1','SFC_D3D9_GAME_OUTPUT':'1','SFC_REPLACEMENT_FIXTURE_FAULTS':'1'},'return','source','game')
        self.assertEqual(env['PATH'],'retained')
        for key in ('SFC_NATIVE_INSERTION_GATE','SFC_D3D9_PLAYER_REPLACEMENT','SFC_NATIVE_INSERTION_ALL_SHIPS','SFC_D3D9_GAME_OUTPUT'):
            self.assertNotEqual(env.get(key),'1')
        self.assertNotIn('SFC_REPLACEMENT_FIXTURE_FAULTS',env)
        self.assertEqual(env['SFC_PERSISTENT_SCENE'],'1');self.assertEqual(env['SFC_D3D9_MULTISCENE'],'1')

    def test_new_observation_reuses_only_qualified_recovery(self):
        from session_recovery import supported_transaction
        self.assertFalse(supported_transaction({'probe':'UE-SOURCE-001'}))
        self.assertTrue(supported_transaction({'probe':'UE-SOURCE-001','full_support_qualification':{'ue_read_only':True}}))
        self.assertFalse(supported_transaction({'probe':'UE-SOURCE-UNKNOWN','full_support_qualification':{'ue_read_only':True}}))


if __name__=='__main__':unittest.main()
