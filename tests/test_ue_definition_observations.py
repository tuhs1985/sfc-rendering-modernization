"""Preparation may retain an observation; output may not replay its pose."""
import sys
import struct
import unittest
from pathlib import Path

from types import SimpleNamespace as NS
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/rendering/ue'))
from source_reader import SourceReader
import multi_scene as wire
from owner_rebind import fnv

class Frame:
    def __init__(self):
        self.guard = 2
        self.torn = False
        self.raw = bytearray(wire.FRAME_BYTES)
        struct.pack_into('<QQ4I', self.raw, 0, 10, 20, 3, 41, 7, 1)
        row = [0]*96
        row[1:8] = [41, 3, 0, 1, 12, 13, 7]
        row[48], row[94] = 1, 10
        struct.pack_into('<96I', self.raw, 32, *row)
        struct.pack_into('<6f', self.raw, 32+83*4, 0, 0, 800, 600, 400, 300)
        struct.pack_into('<Q', self.raw, len(self.raw)-8, fnv(self.raw[:-8]))

    def read(self, offset, size):
        if offset == wire.OFFSET:
            return struct.pack('<16I', wire.MAGIC, 3, wire.STORE_BYTES, 42,
                               *([0xaaaaaaaa]*4), *([0]*8))
        if offset == wire.OFFSET+36:
            return struct.pack('<I', 3)
        base = wire.OFFSET+64+3*wire.FRAME_SLOT
        if offset == base:
            return struct.pack('<I', self.guard)
        if offset != base+8 or size != wire.FRAME_BYTES:
            raise AssertionError('Unexpected source read')
        if self.torn:
            self.guard += 2
        return bytes(self.raw)


def reader(channel=None, breaks=False):
    return SourceReader(NS(retain_assets=False, name='Local\\SFCBridge_'+'a'*32,
                           channel=channel, break_models=breaks), ROOT, 42)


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
