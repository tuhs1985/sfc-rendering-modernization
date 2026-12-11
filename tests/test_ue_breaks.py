"""UE uses the existing indexed-break source data without changing game assets."""
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
for part in ('src/rendering/ue','src/transport','src/assets','src/runtime','src/session','tools/ue_wrapper','tests'):
    sys.path.insert(0,str(ROOT/part))
from source_reader import SourceReader
from test_break_transport import fixture

class BreakSourceTests(unittest.TestCase):
    def test_fixed_heavy_selection_is_optional_source_metadata(self):
        from break_scene import decode_runtime_mesh
        raw,refs=fixture();raw=bytearray(raw)
        struct.pack_into('<3I',raw,27*4,0x41200000,0,1)
        struct.pack_into('<I',raw,12,0);h=2166136261
        for b in raw:h=((h^b)*16777619)&0xffffffff
        struct.pack_into('<I',raw,12,h);refs['packet_fnv1a']=h
        meta=dict(schema='sfc.break.damage.v1',owner_epoch=refs['owner_epoch'],family=2,level=2)
        refs['break_damage']=meta
        data=decode_runtime_mesh(bytes(raw),json.dumps(refs).encode(),allow_break=True)
        self.assertEqual(data.get('break_damage'),meta)
        for key,value in [('owner_epoch',1),('family',3),('level',1),('schema','wrong')]:
            bad=json.loads(json.dumps(refs));bad['break_damage'][key]=value
            data=decode_runtime_mesh(bytes(raw),json.dumps(bad).encode(),allow_break=True)
            self.assertIsNone(data.get('break_damage'))

    def reader(self,folder):
        from PIL import Image
        Image.new('RGB',(2,2),(90,100,120)).save(Path(folder)/'ship.bmp')
        return SourceReader(NS(retain_assets=False,break_models=True,name='Local\\SFCBridge_'+'a'*32),folder,42)

    def prepare(self,reader,owner=0x80000001,parent=7,family=None):
        packet,refs=fixture();packet=bytearray(packet)
        struct.pack_into('<I',packet,16,owner)
        if family is not None:struct.pack_into('<3I',packet,27*4,0x41200000,0,1)
        struct.pack_into('<I',packet,12,0)
        checksum=2166136261
        for byte in packet:checksum=((checksum^byte)*16777619)&0xffffffff
        struct.pack_into('<I',packet,12,checksum)
        refs.update(owner_epoch=owner,packet_fnv1a=checksum)
        refs['break_piece'].update(owner_epoch=owner,parent_owner_epoch=parent)
        if family is not None:refs['break_damage']=dict(schema='sfc.break.damage.v1',owner_epoch=owner,family=family,level=2)
        _,mesh,asset=reader._prepare_worker_transfer(owner,bytes(packet),json.dumps(refs).encode())
        return mesh,asset

    def test_damage_family_is_per_binding_not_shared_asset(self):
        with tempfile.TemporaryDirectory() as folder:
            r=self.reader(folder)
            for revision,family in [(1,0),(2,2)]:
                mesh,asset=self.prepare(r,owner=0x80000000+revision,parent=revision,family=family)
                r._admit_prepared(revision,mesh,asset)
                self.assertTrue(asset.damage_uv)
            self.assertEqual(len(r.assets),1)
            self.assertEqual(r.origins[1]['fragment']['damage']['family'],0)
            self.assertEqual(r.origins[2]['fragment']['damage']['family'],2)
            self.assertEqual(len(r.revisions),2)

    def test_live_piece_relationship_is_not_discarded_or_fabricated(self):
        with tempfile.TemporaryDirectory() as folder:
            r=self.reader(folder);mesh,asset=self.prepare(r);r._admit_prepared(1,mesh,asset)
            relationship=r.origins[1]['fragment']
            self.assertIsNotNone(relationship)
            self.assertEqual(relationship['owner_epoch'],0x80000001)
            self.assertEqual(relationship['parent_owner_epoch'],7)
            self.assertEqual(relationship['index'],0)
            self.assertEqual(relationship['visual_identity'],mesh['header'][9])
            self.assertIsNone(relationship['visual_epoch'])
            self.assertEqual(asset.damage_uv,())
            mesh['piece']['parent_owner_epoch']=999
            self.assertEqual(relationship['parent_owner_epoch'],7)

    def test_same_piece_from_two_parents_shares_assets_not_lifetimes(self):
        with tempfile.TemporaryDirectory() as folder:
            r=self.reader(folder)
            for revision,owner,parent in ((1,0x80000001,7),(2,0x80000002,8)):
                mesh,asset=self.prepare(r,owner,parent);r._admit_prepared(revision,mesh,asset)
            self.assertEqual(len(r.assets),1);self.assertEqual(len(r.images),1)
            self.assertEqual([r.origins[i]['fragment']['parent_owner_epoch'] for i in (1,2)],[7,8])
            r.retired_epochs[7]=100 # Parent retirement is not child retirement.
            mesh,asset=self.prepare(r,0x80000003,7);r._admit_prepared(3,mesh,asset)
            self.assertIn(3,r.revisions)
            r.retired_epochs[0x80000004]=101
            mesh,asset=self.prepare(r,0x80000004,8);r._admit_prepared(4,mesh,asset)
            self.assertNotIn(4,r.revisions)

    def test_shared_definition_keeps_each_child_provenance(self):
        from scene_definition import DefinitionPublisher
        from test_ue_scene_definition import DefinitionTests
        reader,frame,instance=DefinitionTests().fixture()
        owner=0x80000001;reader.revisions[7]=('a'*64,owner,53,59)
        instance['owner_epoch']=owner
        reader.origins[7]['fragment']=dict(owner_epoch=owner,parent_owner_epoch=7,index=0,visual_epoch=None)
        with tempfile.TemporaryDirectory() as folder:
            publisher=DefinitionPublisher(folder);first=publisher.publish(reader,frame,instance)
            other=dict(instance,owner_epoch=owner+1,revision=8)
            reader.revisions[8]=('a'*64,owner+1,53,59)
            reader.origins[8]=dict(packet_sha256='f'*64,fragment=dict(owner_epoch=owner+1,parent_owner_epoch=8,index=0,visual_epoch=None))
            frame['instances'].append(other)
            second=publisher.publish(reader,frame,other);result=json.loads(second.read_text())
            self.assertEqual(result['asset_reference'],first.name)
            self.assertEqual(result['fragment']['parent_owner_epoch'],8)
            self.assertIsNone(result['fragment']['visual_epoch'])
            self.assertEqual(len(list(Path(folder).glob('*.bgra'))),1)

    def test_diagnostic_records_lifecycle_not_every_pose_and_is_bounded(self):
        from run_break_session import BreakCheckoutService
        with tempfile.TemporaryDirectory() as folder:
            service=BreakCheckoutService.__new__(BreakCheckoutService)
            service.folder=Path(folder);owner=0x80000001
            service.reader=NS(origins={1:dict(fragment=dict(parent_owner_epoch=7,index=0))},retired_epochs={})
            with patch('run_break_session.DamageCheckoutService.poll'):
                for sequence in range(1,6):
                    service.last=dict(sequence=sequence,frame=sequence,instances=[dict(owner_epoch=owner,revision=1,asset='a'*64,model=[sequence])]);service.poll()
                service.reader.retired_epochs[owner]=6;service.poll();service.poll()
            rows=[json.loads(line) for line in (Path(folder)/'source-breaks.jsonl').read_text().splitlines()]
            self.assertEqual([r['event'] for r in rows],['first_source','retired'])
            self.assertEqual(service.break_owners[owner]['changing_poses'],4)
            self.assertTrue(service.break_owners[owner]['retired'])
            service.break_bytes=2*1024*1024
            size=(Path(folder)/'source-breaks.jsonl').stat().st_size
            service._record_break(dict(event='omitted'))
            self.assertEqual(service.break_dropped,1)
            self.assertEqual((Path(folder)/'source-breaks.jsonl').stat().st_size,size)

    def test_break_checkout_enables_existing_source_and_receiver(self):
        from run_break_session import BreakSession
        s=BreakSession.__new__(BreakSession);s.args=NS(break_models=False)
        with patch('run_break_session.DamageSession._prepare',return_value=True):self.assertTrue(s._prepare())
        self.assertTrue(s.args.break_models)
        s.env={'SFC_BREAK_SCENE':'0'};s.receiver=NS(break_models=False)
        with patch('run_break_session.DamageSession._prepare_game'):s._prepare_game()
        self.assertEqual(s.env['SFC_BREAK_SCENE'],'1');self.assertTrue(s.receiver.break_models)

if __name__=='__main__':unittest.main()
