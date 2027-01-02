"""Fleet-scale regression cases from EXCLUSIVE-SCENE-003."""
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import observation as o
import draw_visibility as dv
from test_exclusive_observation import offer,record
from test_exclusive_visibility import IDENTITY


def expand(scene):
    return b'SFCROW64'+scene[:-960]+bytes(224*8)+scene[-960:]


class Fleet(unittest.TestCase):
    def test_producer_and_disjoint_budgets(self):
        channel=o.Observation
        self.assertEqual(65,channel.version)
        self.assertGreaterEqual(channel.detail_limit,11226+243064+7587*62)
        self.assertGreaterEqual(channel.model_limit,40819)
        self.assertEqual(0,channel.row_start%65536)
        self.assertLessEqual(channel.row_start+32768*3088,channel.detail_start)
        self.assertLessEqual(channel.detail_start+128*channel.detail_limit,channel.model_start)
        self.assertEqual(channel.model_start+168*channel.model_limit,channel.size)
        self.assertLess(channel.size,400*1024**2)

    def test_owner_256_and_legacy_export(self):
        old=record()
        raw=bytearray(expand(old))
        self.assertEqual(old,o.fixture_legacy(raw))
        struct.pack_into('<I',raw,8+68,256)
        for i in range(1,256):
            struct.pack_into('<II',raw,8+80+i*8,2+i,1)
        self.assertEqual(256,len(next(o.rows(raw))[1]))
        with self.assertRaises(ValueError):o.fixture_legacy(raw)
        for owners in (32,255,257):
            struct.pack_into('<I',raw,8+68,owners)
            with self.assertRaises(ValueError):list(o.rows(raw))
        with self.assertRaises(ValueError):list(o.rows(raw[:-1]))

    def test_missing_mesh_reasons_are_not_revisions(self):
        data=expand(record())
        def compare(flag,revision=0,scene=data):
            raw=dv.DETAIL.pack(1,10,1,2,revision,1,1,flag,105,0,0,IDENTITY,0)
            raw+=dv.DETAIL.pack(1,10,6,0,0,0,0,0,109,0,0,bytes(68),0)
            return dv.reconcile(scene,raw,[],[])
        for flag,name in [(2,'capture_slot_used'),(4,'capture_failed')]:
            result=compare(flag)
            self.assertEqual((1,1,1),(result[name],result['missing_revision'],result['primary_pose_valid']))
            with self.assertRaises(ValueError):compare(flag,7)
            with self.assertRaises(ValueError):compare(flag,scene=record())
        for flag in (1,3,5,6,8):
            with self.assertRaises(ValueError):compare(flag)

    def test_pose_stream_keeps_full_battle(self):
        trace=dv.ReadinessTrace(SimpleNamespace(_definition_observations={}))
        p=offer()
        p.update(sequence=1,cohort_hash=2,instances=[
            dict(owner_epoch=i,revision=i,model=p['camera'][0]) for i in range(1,63)])
        for i in range(1,7588):
            p.update(frame=i,sequence=i,offered=i*100)
            trace.observe(p)
        self.assertEqual((7587,0,0),(trace.records,trace.dropped,trace.errors))
        self.assertLessEqual(trace.limit,64*1024**2)

    def test_partial_recording_retains_other_streams(self):
        from fleet_storage import store,load,inspect
        def fail():
            raise ValueError('missing draws')
        for read in (fail,lambda:(bytes(128),dict(dropped=43))):
            with tempfile.TemporaryDirectory() as temp:
                folder=Path(temp)
                with self.assertRaises(ValueError):
                    store(folder,lambda:(expand(record()),dict(dropped=0)),read,
                          lambda:(bytes(168),dict(dropped=0)))
                state=inspect(folder,partial=True)
                self.assertFalse(state['complete'])
                self.assertEqual(bytes(168),load(folder,'model-draws',partial=True))
                self.assertEqual(expand(record()),load(folder,'outer-scenes',partial=True))
                self.assertEqual(read!=fail,(folder/'owner-draws.bin.z').exists())
                if read!=fail:self.assertEqual(43,state['streams']['owner-draws']['dropped'])
                with self.assertRaises(ValueError):o.review(folder)

    def test_new_capture_cannot_downgrade_or_drop_its_index(self):
        from fleet_storage import store,load
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            store(folder,lambda:(expand(record()),dict(dropped=0)),
                  lambda:(bytes(128),dict(dropped=0)),lambda:(b'',dict(dropped=0)))
            index=folder/'fleet-storage.json'
            index.rename(folder/'unexpected-index.json')
            with self.assertRaises(ValueError):load(folder,'outer-scenes')
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            (folder/'outer-scenes.bin').write_bytes(expand(record()))
            with self.assertRaises(ValueError):load(folder,'outer-scenes')

    def test_legacy_and_origins_cannot_be_interchanged(self):
        from fleet_storage import store,load
        for version in (64,65):
            with tempfile.TemporaryDirectory() as tmp:
                folder=Path(tmp)
                scene=f'SFCROW{version}'.encode()+expand(record())[8:]
                store(folder,lambda:(scene,{}),lambda:(bytes(128),{}),lambda:(b'',{}))
                index=folder/'fleet-storage.json'
                meta=json.loads(index.read_bytes())
                self.assertEqual(version,meta['version'])
                self.assertEqual(scene,load(folder,'outer-scenes'))
                meta['version']=129-version
                index.write_text(json.dumps(meta))
                with self.assertRaises(ValueError):load(folder,'outer-scenes')

    def test_post_exit_integrity_and_budget(self):
        from fleet_storage import store,load
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            readers=(lambda:(expand(record()),dict(dropped=0)),lambda:(bytes(128),dict(dropped=0)),
                     lambda:(b'',dict(dropped=0)))
            store(folder,*readers)
            self.assertEqual(b'',load(folder,'model-draws'))
            with self.assertRaises(FileExistsError):store(folder,*readers)
            packed=folder/'owner-draws.bin.z'
            payload=packed.read_bytes()
            for broken in (payload[:-1],payload+b'junk',payload+payload):
                packed.write_bytes(broken)
                with self.assertRaises(ValueError):load(folder,'owner-draws')
                self.assertEqual(expand(record()),load(folder,'outer-scenes',partial=True))
            packed.write_bytes(payload)
            index=folder/'fleet-storage.json'
            meta=json.loads(index.read_bytes())
            meta['streams']['owner-draws']['sha256']='0'*64
            index.write_text(json.dumps(meta))
            with self.assertRaises(ValueError):load(folder,'owner-draws')
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            with self.assertRaises(ValueError):store(folder,*readers,limit=12)
            self.assertLessEqual(sum(x.stat().st_size for x in folder.glob('*.bin.z')),12)


if __name__=='__main__':
    unittest.main()
