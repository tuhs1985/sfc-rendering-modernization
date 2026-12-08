"""Bounded asset chunks across the existing source mapping slots."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/transport'))
from asset_stream import Assembler, descriptor, capability, SLOT_BYTES


class AssetStreamTests(unittest.TestCase):
    def test_large_asset_ordered_chunks_and_final_ack_ownership(self):
        assembler = Assembler(4 * SLOT_BYTES)
        payload = b'm' * (SLOT_BYTES + 31) + b'{}'
        first = descriptor(1, 0, SLOT_BYTES, len(payload)-2, 7, 9, 2, 0)
        self.assertIsNone(assembler.consume(0, first, payload[:SLOT_BYTES]))
        last = descriptor(2, 1, 33, len(payload)-2, 7, 9, 2, SLOT_BYTES)
        result = assembler.consume(0, last, payload[SLOT_BYTES:])
        self.assertEqual(result, (2, 9, 7, payload[:-2], b'{}'))
        self.assertEqual(assembler.pending_bytes, 0)

    def test_wrong_identity_gap_and_overbudget_never_complete(self):
        for change in ('owner', 'offset', 'generation'):
            assembler = Assembler(4*SLOT_BYTES)
            assembler.consume(0, descriptor(1,0,SLOT_BYTES,SLOT_BYTES+1,7,9,1,0), b'x'*SLOT_BYTES)
            args = [2,1,2,SLOT_BYTES+1,7,9,1,SLOT_BYTES]
            args[{'owner':4, 'offset':7, 'generation':0}[change]] += 1
            with self.assertRaises(ValueError):
                assembler.consume(0,descriptor(*args),b'xx')
        with self.assertRaises(ValueError):
            Assembler(SLOT_BYTES).consume(0, descriptor(1,0,1,SLOT_BYTES,7,9,1,0),b'x')

    def test_cancel_and_reused_slot_do_not_retain_old_bytes(self):
        assembler=Assembler(4*SLOT_BYTES)
        assembler.consume(0,descriptor(1,0,1,300,7,9,1,0),b'x')
        self.assertGreater(assembler.pending_bytes,0)
        assembler.close()
        self.assertEqual(assembler.pending_bytes,0)
        with self.assertRaises(ValueError):
            assembler.consume(0,descriptor(2,1,257,256,8,10,1,0),b'x'*257)
        fresh=Assembler(4*SLOT_BYTES)
        self.assertEqual(fresh.consume(0,descriptor(5,4,257,256,8,10,1,0),b'x'*257)[2],8)

    def test_capability_layout_is_explicit_and_bounded(self):
        values=struct.unpack('<8I',capability(16*1024*1024))
        self.assertEqual(values[1:5],(1,32,16*1024*1024,SLOT_BYTES))
        with self.assertRaises(ValueError):capability(2**32)


if __name__=='__main__':unittest.main()
