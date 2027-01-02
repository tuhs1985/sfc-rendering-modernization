"""Use the real v3 snapshot reader and private draw trace on synthetic rows."""
from pathlib import Path
from types import SimpleNamespace
import json
import struct
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import observe_scene as launcher
from native_control import SourceReader
import multi_scene as wire
import observation as outer
from zoom_timing import read_poses

IDENTITY=struct.pack('<16fI',*(float(i%5==0) for i in range(16)),0x100)
CAM=IDENTITY*2+struct.pack('<6f',200,30,1720,1020,860,510)


class Feed:
    """Publish to an in-memory slot, without a game, workers or native receiver."""
    def __init__(self):
        self.receiver=SimpleNamespace(channel=self,name='test_'+'1'*32,retain_assets=False)
        self.reader=SourceReader(self.receiver,Path('.'),77)
        self.data=bytearray(64+wire.FRAMES*wire.FRAME_SLOT)
        struct.pack_into('<8I',self.data,0,wire.MAGIC,3,wire.STORE_BYTES,77,*self.reader.session_words)
        self.prepare(1)

    def prepare(self,i):
        self.reader.revisions[i]=(str(i),i,100+i,200+i)

    def read(self,offset,length):
        i=offset-wire.OFFSET
        return bytes(self.data[i:i+length])

    def offer(self,frame,seq,owners):
        raw=bytearray(wire.FRAME_BYTES)
        struct.pack_into('<QQ4I',raw,0,seq,frame*100+40,frame,1,1,len(owners))
        for i,owner in enumerate(owners):
            base=32+i*384
            struct.pack_into('<8I',raw,base,0,owner,frame,0,1,100+owner,200+owner,owner)
            raw[base+32:base+100]=IDENTITY
            struct.pack_into('<I',raw,base+48*4,1)
            raw[base+196:base+356]=CAM
            struct.pack_into('<Q',raw,base+94*4,seq)
        digest=wire.fnv(raw[:-8])
        struct.pack_into('<Q',raw,len(raw)-8,digest)
        j=64+(frame%wire.FRAMES)*wire.FRAME_SLOT
        self.data[j+8:j+8+len(raw)]=raw
        struct.pack_into('<I',self.data,j,2)
        struct.pack_into('<I',self.data,36,frame)
        return digest

    def poll(self):
        return self.reader.snapshot(owners_observed=True)


class Admission(unittest.TestCase):
    def test_v3_unprepared_ship_is_exported_as_metadata_only(self):
        source=Feed()
        source.offer(3,1,(1,2))
        scene=source.poll()
        self.assertEqual([1],[i['owner_epoch'] for i in scene['instances']])
        self.assertEqual(3,source.reader._definition_observations[2][0]['frame'])
        self.assertIsNone(source.poll())
        source.offer(4,2,(1,2))
        source.offer(5,3,(1,2))
        self.assertEqual(5,source.poll()['frame'])
        source.prepare(2)
        source.offer(13,11,(1,2))
        self.assertEqual([1,2],[i['owner_epoch'] for i in source.poll()['instances']])

    def test_only_current_observations_are_joined_once(self):
        from draw_visibility import ReadinessTrace
        source=Feed()
        trace=ReadinessTrace(source.reader)
        h=source.offer(3,1,(1,2))
        scene=source.poll()
        trace.observe(scene)
        trace.observe(scene)
        source.offer(4,2,(1,2))
        source.offer(5,3,(1,))
        trace.observe(source.poll())
        source.prepare(2)
        source.offer(13,11,(1,2))
        trace.observe(source.poll())
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'poses.bin'
            result=trace.save(p)
            self.assertEqual([3,5,13],[i['frame'] for i in read_poses(p)])
        self.assertEqual([[3,1,h,2,2]],result['waiting'])
        self.assertFalse(result['waiting_dropped'])

    def test_capture_never_alters_a_snapshot_or_grows_without_bound(self):
        from draw_visibility import ReadinessTrace
        source=Feed()
        trace=ReadinessTrace(source.reader,waiting_limit=1)
        for frame in (3,4):
            source.offer(frame,frame,(1,2))
            scene=source.poll()
            before=repr(scene)
            trace.observe(scene)
            self.assertEqual(before,repr(scene))
        self.assertEqual((1,1,2),(len(trace.waiting),trace.waiting_dropped,trace.records))

    def test_invalid_or_retired_owner_is_not_missing_because_of_assets(self):
        source=Feed()
        source.offer(3,1,(1,1))
        with self.assertRaisesRegex(ValueError,'Incoherent'):
            source.poll()
        source.reader.retired_epochs[2]=3
        source.offer(4,2,(1,2))
        with self.assertRaisesRegex(ValueError,'Retired'):
            source.poll()



class FirstAppearance(unittest.TestCase):
    def test_mesh_can_arrive_before_an_instance_and_cannot_fill_in_a_hole(self):
        from review_startup import appearance
        from test_exclusive_observation import record
        data=record(1,3,start=300)+record(2,4,start=400)+record(3,5,start=500)
        s=Feed()
        s.offer(3,1,(1,2))
        poses=[s.poll()]
        s.prepare(2)
        s.offer(5,3,(1,2))
        poses.append(s.poll())
        start=appearance(list(outer.rows(data)),poses,2,2,3,1000)
        self.assertEqual((1,3,5),(start['first_scene'],start['capture_frame'],start['first_ready_frame']))
        self.assertEqual((1,1),(start['no_pose_packet'],start['omitted_from_packet']))
        self.assertEqual([190.,237.],start['offer_delay_range_ms'])
        with self.assertRaises(ValueError):
            appearance(list(outer.rows(data)),poses,2,2,6,1000)

    def test_same_owner_with_new_revision_does_not_backdate_readiness(self):
        from review_startup import appearance
        from test_exclusive_observation import record
        s=Feed()
        s.prepare(2)
        s.offer(3,1,(1,2))
        result=appearance(list(outer.rows(record(frame=3,start=300))),[s.poll()],2,9,3,1000)
        self.assertIsNone(result['first_ready_frame'])
        self.assertEqual(1,result['omitted_from_packet'])


class Proof(unittest.TestCase):
    def setUp(self):
        import draw_visibility as dv
        self.dv=dv
        from test_exclusive_observation import record
        self.data=bytes(record(1,3,start=300))
        self.source=Feed()
        self.h=self.source.offer(3,1,(1,2))
        self.pose=self.source.poll()
        self.pending=[[3,1,self.h,2,2]]
        self.events=[(1,3,1,2,2,1,1,0,310,0,0,IDENTITY,0),
                     (1,3,5,1,1,1,0,0,345,0,0,IDENTITY,0),
                     (1,3,5,2,2,2,0,0,345,0,0,IDENTITY,0),
                     (1,3,6,1,1,2,2,0,340,1,self.h,bytes(68),0)]

    def run_proof(self,events=None,poses=None,waiting=None):
        if events is None: events=self.events
        raw=b''.join(self.dv.DETAIL.pack(*event) for event in events)
        return self.dv.reconcile(self.data,raw,[self.pose] if poses is None else poses,
                                 self.pending if waiting is None else waiting)

    def test_primary_pose_survives_asset_wait_and_does_not_assume_other_ship_drawn(self):
        r=self.run_proof()
        self.assertEqual((1,1,1,0),(r['waiting_draws'],r['pose_equal'],r['raw_not_drawn'],r['ready_draws']))
        self.assertFalse(r['visibility_proven'] or r['suppression_allowed'])
        self.assertEqual('waiting',r['first_draws']['2']['state'])

    def test_published_but_not_polled_is_distinct_from_no_publication(self):
        r=self.run_proof(poses=[],waiting=[])
        self.assertEqual(1,r['unsampled_draws'])
        self.assertEqual(0,r['waiting_draws'])
        r=self.run_proof([self.events[0],(1,3,6,0,0,0,0,0,349,0,0,bytes(68),0)],[],[])
        self.assertEqual(1,r['no_batch_draws'])
        self.assertEqual(1,r['primary_pose_valid'])

    def test_staged_only_survives_without_anchor(self):
        tail=(1,3,6,0,0,2,1,0,349,0,0,bytes(68),0)
        r=self.run_proof(self.events[:-1]+[tail],[],[])
        self.assertEqual((1,1),(r['unpublished_draws'],r['pose_equal']))

    def test_no_matching_row_at_seal_is_not_a_late_definition(self):
        events=self.events[:2]+[(1,3,6,1,1,1,2,0,340,1,self.h,bytes(68),0)]
        r=self.run_proof(events,waiting=[])
        self.assertEqual((1,0),(r['after_seal_draws']+r['absent_draws'],r['waiting_draws']))


    def test_same_native_tap_and_post_exit_files(self):
        from unittest.mock import patch
        from native_control import NativeTrace
        from draw_visibility import ReadinessTrace
        from test_exclusive_observation import record
        source=Feed()
        # No hook activity or anchor write. Keep real v3 validation and trace ordering.
        source.reader.admit=lambda:None
        source.reader.observe_owners=lambda:[]
        trial=launcher.SceneObservation([])
        trial.tap=NativeTrace(source.reader)
        with patch.object(launcher.NativeLayers,'_after_launch'):
            trial._after_launch()
        self.assertIsInstance(trial.tap.trace,ReadinessTrace)
        h=source.offer(3,1,(1,2))
        trial.tap.poll()
        trial.tap.poll()
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            stats=trial.tap.trace.save(d/'zoom-poses.bin')
            (d/'zoom-poses.json').write_text(json.dumps(stats))
            (d/'outer-scenes.bin').write_bytes(record(1,3,start=300))
            self.assertEqual([[3,1,h,2,2]],stats['waiting'])
            (d/'owner-draws.bin').write_bytes(b''.join(self.dv.DETAIL.pack(*r) for r in self.events))
            actual=outer.review(d)
            self.assertEqual(1,actual['draws']['waiting_draws'])
            self.assertEqual(1,actual['draws']['raw_not_drawn'])
            self.assertFalse(actual['suppression_allowed'])
            for key in ('dropped','errors','waiting_dropped'):
                (d/'zoom-poses.json').write_text(json.dumps(dict(stats,**{key:1})))
                with self.assertRaises(ValueError):
                    outer.review(d)

    def test_unknown_wrapper_is_retained_and_never_a_ship(self):
        from test_exclusive_observation import record
        data=record(1,3,False,start=300)
        struct.pack_into('<3I',data,56,1,0,1)
        off=outer.HEADER.size+32*8+3*160
        data[off:off+160]=CAM
        unknown=(1,3,4,0,0,1,3,3,310,0,0,bytes(68),0)
        sealed=(1,3,6,0,0,0,0,0,340,0,0,bytes(68),0)
        raw=self.dv.DETAIL.pack(*unknown)+self.dv.DETAIL.pack(*sealed)
        result=self.dv.reconcile(bytes(data),raw,[],[])
        self.assertEqual(1,result['unknown_calls'])
        self.assertEqual(0,result['primaries'])
        self.assertEqual({'alternate_count':1},result['unresolved_reasons'])
        self.assertFalse(result['visibility_proven'])

    def test_out_of_order_in_first_batch_is_not_misreported_as_filtering(self):
        bad=[list(e) for e in self.events]
        bad[1][8]=301
        bad[2][8]=301
        with self.assertRaises(ValueError):
            self.run_proof(bad)

    def test_scene_metadata_rejects_wrong_version_partial_and_saturation(self):
        channel=outer.Observation()
        try:
            channel.write(32,struct.pack('<I',71))
            for n,d in ((0,0),(1,1),(channel.detail_limit+1,0)):
                channel.write(channel.detail_offset,struct.pack('<II',n,d))
                with self.assertRaises(ValueError):channel.read_draws(71)
            channel.write(channel.detail_offset,struct.pack('<II',1,0))
            with self.assertRaises(ValueError):channel.read_draws(73)
            channel.write(4,struct.pack('<I',61))
            with self.assertRaises(ValueError):channel.read_draws(71)
        finally:
            channel.close()

    def test_incomplete_conflicting_or_cross_session_records_fail(self):
        for i,j,x in ((0,0,0),(0,1,7),(0,3,999),(0,8,505),(1,5,2),(2,3,1),
                      (3,9,44),(3,10,44),(3,3,3),(3,5,0),(3,12,8)):
            bad=[list(e) for e in self.events]
            bad[i][j]=x
            with self.subTest(i=i,j=j),self.assertRaises(ValueError):
                self.run_proof(bad)
        with self.assertRaises(ValueError): self.run_proof(self.events[:-1])
        with self.assertRaises(ValueError): self.run_proof(waiting=self.pending*2)
        with self.assertRaises(ValueError): self.run_proof(waiting=[[3,1,self.h,2,9]])
        with self.assertRaises(ValueError): self.run_proof(poses=[self.pose,self.pose])
        with self.assertRaises(ValueError): self.run_proof(poses=[dict(self.pose,offered=309)])
        with self.assertRaises(ValueError): self.dv.reconcile(self.data,b'\x00',[],[])

    def test_stale_revision_bad_pose_and_different_pose_are_separate(self):
        for rev,pose,result in ((3,IDENTITY,'revision_mismatch'),(2,bytes(68),'primary_pose_invalid'),
                                (2,IDENTITY[:12]+struct.pack('<f',-300)+IDENTITY[16:],'pose_changed')):
            bad=[list(e) for e in self.events]
            bad[0][4]=rev
            bad[0][11]=pose
            r=self.run_proof(bad)
            self.assertEqual(1,r[result])
            self.assertFalse(r['visibility_proven'])

if __name__=='__main__':
    unittest.main()
