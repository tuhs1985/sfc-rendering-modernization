import struct
import sys
import unittest
from types import SimpleNamespace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools/ue_wrapper'),str(ROOT/'src/transport')]
from break_membership import BreakTrace, COHORT_OFFSET, CELL_BYTES


class TraceTests(unittest.TestCase):
    def test_first_decode_queue_observation_is_bounded_across_polls(self):
        trace=BreakTrace()
        channel=SimpleNamespace(read=lambda pos,n:bytes(n),fragment_wakes=3,fragment_timer=1)
        reader=SimpleNamespace(origins={},fragment_jobs={4})
        service=SimpleNamespace(receiver=SimpleNamespace(channel=channel),reader=reader,published=set())
        trace.observe(service)
        channel.fragment_wakes=4
        trace.observe(service)
        reader.fragment_jobs.clear()
        reader.origins[4]=dict(fragment=dict(index=2))
        trace.observe(service)
        self.assertEqual(trace.fragments[4]['wakes_at_queue'],3)
        self.assertLessEqual(trace.fragments[4]['queued_ns'],trace.fragments[4]['observed_ns'])
        reader.fragment_jobs=set(range(5,105))
        trace.observe(service)
        self.assertLessEqual(len(trace.queued),64)

    def test_torn_and_missing_samples_are_not_reported_as_fallbacks(self):
        trace = BreakTrace()
        offset = COHORT_OFFSET + 64 + CELL_BYTES
        data = bytearray(64+2*52)
        struct.pack_into('<I',data,0,2)
        struct.pack_into('<4IQQ',data,24,45,1,1,1,23,42)
        struct.pack_into('<II',data,64,1,1)
        torn = True
        def read(pos,size):
            if pos==offset and size==4 and torn:
                return struct.pack('<I',4)
            if offset<=pos<offset+len(data):
                return bytes(data[pos-offset:pos-offset+size])
            return bytes(size)
        service = SimpleNamespace(receiver=SimpleNamespace(channel=SimpleNamespace(read=read)),
              reader=SimpleNamespace(origins={4:dict(fragment=dict(index=3))}),
              published=set(),last=dict(frame=45))
        trace.observe(service)
        self.assertFalse(trace.outputs)
        torn = False
        trace.observe(service)
        self.assertEqual(trace.outputs[0]['members'],[(1,1)])
        trace.observe(service)
        self.assertEqual(len(trace.outputs),1)
        struct.pack_into('<I',data,0,4)
        struct.pack_into('<4IQQ',data,24,46,1,1,2,24,43)
        struct.pack_into('<II',data,116,2147483652,4)
        service.published.add(4)
        trace.observe(service)
        self.assertEqual(trace.outputs[1]['members'][1],(2147483652,4))
        self.assertIn('published_ns',trace.fragments[4])
