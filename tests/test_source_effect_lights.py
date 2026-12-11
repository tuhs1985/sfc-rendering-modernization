"""CPU fixtures for the original source bank, independent of backend policy."""
import importlib.util
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('source_effects', ROOT/'src/transport/effect_light_source.py')
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)


class Channel:
    name = 'Local\\SFCBridge_00000001000000020000000300000004'

    def __init__(self):
        self.memory = bytearray(16*1024*1024)
        self.writes = []
        self.after_read = None

    def write(self, offset, data):
        self.memory[offset:offset+len(data)] = data
        self.writes.append((offset, len(data)))

    def read(self, offset, size):
        data = bytes(self.memory[offset:offset+size])
        if self.after_read:
            self.after_read(offset, size)
        return data


def fixture(c, frame=10):
    e.initialize(c, observe=True)
    c.write(e.SOURCE_OFFSET+28, struct.pack('<I', 77))
    records = bytearray(4096)
    for slot, kind in ((2, 5), (3, 1)):
        struct.pack_into('<I', records, slot*64, kind)
        struct.pack_into('<I', records, slot*64+4, 0x7fc00000)  # unused direction
        struct.pack_into('<7f', records, slot*64+16, 10, 20, 30, .5, .25, 0, 100)
        struct.pack_into('<I', records, slot*64+60, 0x7fc00000)  # unused tail
    raw = struct.pack('<4IQ', frame, 0x12340000, 9, 1, 123) + records + bytes([1]*4+[0]*60)
    cell = e.SOURCE_OFFSET+64+(frame%4)*4224
    c.write(cell, struct.pack('<IIQ', 2, 0, 123)+raw+bytes(24))
    return cell


class SourceEffectTests(unittest.TestCase):
    def test_initialize_only_source_bank_and_observation_flag(self):
        c = Channel(); e.initialize(c)
        self.assertEqual(c.writes, [(e.SOURCE_OFFSET, 16960)])
        self.assertEqual(struct.unpack_from('<11I', c.memory, e.SOURCE_OFFSET),
                         (0x31464c53, 1, 16960, 1, 2, 3, 4, 0, 0, 0, 0))
        e.initialize(c, observe=True)
        self.assertEqual(struct.unpack_from('<I', c.memory, e.SOURCE_OFFSET+40)[0], 1)

    def test_source_fields_and_detached_raw_provenance(self):
        c = Channel(); fixture(c); r = e.read(c, 77, 10)
        self.assertEqual((r['frame'],r['captured_qpc'],r['manager'],r['thread'],r['global_gate']),
                         (10,123,0x12340000,9,1))
        self.assertEqual([x['slot'] for x in r['lights']], [2,3])
        self.assertEqual(r['lights'][0], dict(slot=2,type=5,position=(10.,20.,30.),rgb=(.5,.25,0.),range=100.))
        self.assertIsInstance(r['raw_records'], tuple)
        self.assertIsInstance(r['raw_records'][2], tuple)
        self.assertEqual(r['raw_records'][2][1], 0x7fc00000)
        self.assertIsInstance(r['enable_bytes'], bytes)
        c.memory[:] = bytes(len(c.memory))
        self.assertEqual(r['lights'][1]['range'],100.)

    def test_gate_prefix_unsupported_and_slot_limits(self):
        for index in (0,1,2):
            c=Channel(); cell=fixture(c); c.write(cell+16+4120+index,b'\0')
            self.assertEqual(e.read(c,77,10)['lights'], ())
        c=Channel(); cell=fixture(c); c.write(cell+16+4120+3,b'\0')
        self.assertEqual([x['slot'] for x in e.read(c,77,10)['lights']], [2])
        c.write(cell+16+12,bytes(4)); self.assertEqual(e.read(c,77,10)['lights'], ())
        c=Channel(); cell=fixture(c); c.write(cell+16+24+2*64,struct.pack('<I',2))
        self.assertEqual([x['slot'] for x in e.read(c,77,10)['lights']], [3])

    def test_bad_used_fields_only_clear_that_light(self):
        for at, value in ((16,float('nan')),(28,-1.),(40,0.),(40,float('inf'))):
            c=Channel(); cell=fixture(c); c.write(cell+16+24+128+at,struct.pack('<f',value))
            self.assertEqual([x['slot'] for x in e.read(c,77,10)['lights']], [3])

    def test_no_arbitrary_position_color_or_range_caps(self):
        c=Channel(); cell=fixture(c)
        c.write(cell+16+24+128+16,struct.pack('<7f',1e20,-1e20,0,1e20,0,0,1e20))
        self.assertEqual(len(e.read(c,77,10)['lights']),2)

    def test_last_native_slot_and_no_gameplay_contribution_from_slots_zero_one(self):
        c=Channel(); cell=fixture(c)
        c.write(cell+16+4120,bytes([1]*64))
        native=c.read(cell+16+24+2*64,64)
        for slot in (0,1,63):
            c.write(cell+16+24+slot*64,native)
        self.assertEqual([x['slot'] for x in e.read(c,77,10)['lights']], [2,3,63])

    def test_short_mapping_is_unavailable(self):
        c=Channel(); fixture(c); c.memory=c.memory[:e.SOURCE_OFFSET+64]
        self.assertIsNone(e.read(c,77,10))

    def test_missing_stale_cross_session_pid_stop_and_bad_qpc(self):
        c=Channel(); e.initialize(c); self.assertIsNone(e.read(c,77,10))
        for offset, data in ((0,bytes(4)),(4,struct.pack('<I',2)),(8,bytes(4)),
                             (12,bytes(4)),(28,struct.pack('<I',78)),(32,struct.pack('<I',1))):
            c=Channel(); fixture(c); c.write(e.SOURCE_OFFSET+offset,data)
            self.assertIsNone(e.read(c,77,10))
        c=Channel(); cell=fixture(c)
        self.assertIsNone(e.read(c,77,14)); self.assertIsNone(e.read(c,0,10)); self.assertIsNone(e.read(c,77,0))
        for at, data in ((0,bytes(4)),(0,struct.pack('<I',3)),(8,bytes(8)),(8,struct.pack('<Q',124)),(16+16,bytes(8))):
            fixture(c); c.write(cell+at,data); self.assertIsNone(e.read(c,77,10))

    def test_changed_guard_and_header_during_read_are_rejected(self):
        for mutate in (lambda c,cell:c.write(cell,struct.pack('<I',4)),
                       lambda c,cell:c.write(e.SOURCE_OFFSET+32,struct.pack('<I',1)),
                       lambda c,cell:c.write(e.SOURCE_OFFSET+12,bytes(4))):
            c=Channel(); cell=fixture(c)
            c.after_read=lambda offset,size: mutate(c,cell) if offset==cell+8 else None
            self.assertIsNone(e.read(c,77,10))


if __name__ == '__main__': unittest.main()
