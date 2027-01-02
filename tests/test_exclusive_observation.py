"""Semantic and corruption checks for the bounded, read-only diagnostic."""
from pathlib import Path
import struct
import sys
import unittest

HERE=Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'
sys.path.insert(0,str(HERE))
import observation as o


def record(seq=1,frame=10,owner=True,origin=0,start=100):
    m=[1.,0.,0.,float(origin),0.,1.,0.,0.,0.,0.,1.,0.,0.,0.,0.,1.]
    v=struct.pack('<16fI',*m,256)+struct.pack('<16fI',*m,256)
    v+=struct.pack('<6f',200,30,1720,1020,860,510)
    ids=struct.pack('<II',2,7) if owner else b''
    return bytearray(o.HEADER.pack(start,start+50,start+2,start+2,start+3 if owner else 0,
                     seq,frame,0,1,int(owner),int(owner),0,int(owner),1,1)+
                     ids.ljust(256,b'\0')+v*3+bytes(160)+(v if owner else bytes(160))+v)


def offer(at=110,number=10,owner=2):
    view=[[1.,0.,0.,0.],[0.,1.,0.,0.],[0.,0.,1.,0.],[0.,0.,0.,1.]]
    return dict(offered=at,frame=number,camera=(view,view,(200,30,1720,1020,860,510)),
                instances=[dict(owner_epoch=owner)])


class Tests(unittest.TestCase):
    def test_empty_candidate_is_not_visibility_evidence(self):
        data=record()+record(2,11,False,1,200)+record(3,12,False,2,300)+record(4,13,True,1,400)
        result=o.analyze(data,[offer()],[160,260,360,460])
        self.assertEqual(result['pose_camera_exact'],1)
        self.assertEqual(result['pose_ids_exact'],1)
        self.assertEqual(result['continuous_returns'],1)
        self.assertEqual(result['no_primary'],2)
        self.assertEqual(result['moving_without_primary'],2)
        self.assertEqual(result['exactly_one_display_interval'],4)
        self.assertFalse(result['visibility_proven'])
        self.assertFalse(result['suppression_allowed'])

    def test_reject_bad_metadata(self):
        for position,new in [(40,0),(48,1024),(52,0),(60,2),(68,33),(80,0),(84,16),(88,7)]:
            with self.subTest(position=position):
                data=record()
                struct.pack_into('<I',data,position,new)
                with self.assertRaises(ValueError):
                    o.analyze(data,[],[])

    def test_bad_length_or_clock(self):
        for raw in [b'',record()[:-1],record()+record(2),record()+record(start=201)]:
            with self.assertRaises(ValueError):
                o.analyze(raw,[],[])
        for ends in ([90,90],[55,45],[0]):
            with self.assertRaises(ValueError):
                o.analyze(record(),[],ends)

    def test_join_requires_both_frame_id_and_containment(self):
        for pose in [offer(151),offer(99),offer(number=9)]:
            r=o.analyze(record(),[pose],[155])
            self.assertEqual(r['pose_matched'],0)
            self.assertEqual(r['unmatched_offers'],1)
        r=o.analyze(record(),[offer(),offer()],[160,170])
        self.assertEqual(r['ambiguous_offers'],2)
        self.assertEqual(r['pose_matched'],0)
        self.assertEqual(r['exactly_one_display_interval'],0)
        r=o.analyze(record(),[offer(owner=4)],[160])
        self.assertEqual(r['pose_ids_exact'],0)
        self.assertEqual(r['pose_camera_exact'],1)
        self.assertEqual(r['first_id_difference']['primary_only'],[2])

    def test_no_return_over_holes_or_bad_cameras(self):
        for number in (3,4):
            data=record()+record(2,11,False,1,200)+record(number,12,True,0,300)
            if number==3:
                struct.pack_into('<f',data,o.ROW+o.ROW-160,float('inf'))
            r=o.analyze(data,[],[])
            self.assertEqual(r['continuous_returns'],0)

    def test_same_clock_tick_does_not_disambiguate_a_pose(self):
        data=record()+record(2,11,start=150)
        for frame in (10,11):
            r=o.analyze(data,[offer(150,frame)],[])
            self.assertEqual(r['records'],2)
            self.assertEqual(r['pose_matched'],0)
            self.assertEqual(r['ambiguous_offers'],1)

    def test_projection_and_view_flags(self):
        raw=record()[-160:]
        for i in (65,133):
            corrupt=bytearray(raw)
            corrupt[i]=2
            self.assertIsNone(o.camera(corrupt))
        for i in (0,68,136,148,156):
            corrupt=bytearray(raw)
            struct.pack_into('<f',corrupt,i,-1 if i>=136 else float('nan'))
            self.assertIsNone(o.camera(corrupt))


if __name__=='__main__':
    unittest.main()
