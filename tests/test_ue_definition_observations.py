"""Preparation may retain an observation; output may not replay its pose."""
import sys
import struct
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_ue_native_checksums import Frame, reader


class DefinitionObservations(unittest.TestCase):
    def observed(self):
        channel=Frame();target=reader(channel)
        frame=target.snapshot(owners_observed=True)
        self.assertEqual(frame['instances'],[])
        self.assertEqual(target.last_sequence,10)
        return target

    def admit(self,target,model=12):
        target.revisions[7]=('a'*64,41,model,13)
        target.origins[7]=dict(packet_sha256='b'*64)

    def test_first_observation_carries_qualified_damage_family_through_decode(self):
        from owner_rebind import fnv
        channel=Frame()
        raw=channel.raw
        offset=32+((len(raw)-40)//404)*384
        struct.pack_into('<5I',raw,offset,41,7,0,1,1)
        struct.pack_into('<Q',raw,len(raw)-8,fnv(raw[:-8]))
        target=reader(channel)
        target.snapshot(owners_observed=True)
        self.admit(target)
        _,instance=target.take_definition_requests()[0]
        self.assertEqual(instance['damage']['family'],1)

    def test_decode_after_last_frame_yields_preparation_only_once(self):
        target=self.observed()
        self.assertEqual(target.take_definition_requests(),[])
        self.admit(target)
        self.assertIsNone(target.snapshot(owners_observed=True))
        requests=target.take_definition_requests()
        self.assertEqual(len(requests),1)
        frame,instance=requests[0]
        self.assertEqual((frame['frame'],frame['sequence']),(3,10))
        self.assertEqual(frame['instances'],[instance])
        self.assertEqual((instance['owner_epoch'],instance['revision'],instance['asset']),(41,7,'a'*64))
        self.assertEqual(target.take_definition_requests(),[])
        self.assertEqual(target.last_sequence,10)

    def test_retirement_or_changed_source_drops_observation(self):
        for retired in (True,False):
            target=self.observed();self.admit(target,model=12 if retired else 99)
            if retired:target.retired_epochs[41]=4
            self.assertEqual(target.take_definition_requests(),[])
            self.assertFalse(target._definition_observations)

    def test_changed_session_cannot_release_a_preparation_request(self):
        target=self.observed();self.admit(target)
        target.receiver.name='Local\\SFCBridge_'+'c'*32
        with self.assertRaisesRegex(ValueError,'session changed'):
            target.take_definition_requests()

    def test_unqualified_unprepared_pose_does_not_poison_the_frame(self):
        from owner_rebind import fnv
        channel=Frame();target=reader(channel)
        target.snapshot(owners_observed=True)
        self.assertTrue(target._definition_observations)
        struct.pack_into('<Q',channel.raw,0,11)
        struct.pack_into('<I',channel.raw,32+94*4,11)
        struct.pack_into('<I',channel.raw,32+8*4,0x7fc00000)
        struct.pack_into('<Q',channel.raw,len(channel.raw)-8,fnv(channel.raw[:-8]))
        self.assertEqual(target.snapshot(owners_observed=True)['instances'],[])
        self.assertFalse(target._definition_observations)


if __name__=='__main__':unittest.main()
