import ctypes as C
import struct
import sys
import unittest
from unittest.mock import patch
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import export_watch as w
from report_export_watch import report


class Watch(unittest.TestCase):
    def setUp(self):
        self.mem = C.create_string_buffer(4096)
        struct.pack_into('<4I2QI',self.mem,0,0x31584555,4,1280,101,55,66,102)
        struct.pack_into('<Q',self.mem,48,10000000)
        self.base = C.addressof(self.mem)
        self.slot = 128+576
        self.packet = self.slot+8
        struct.pack_into('<6I',self.mem,self.packet,0x31584555,4,320,0,101,102)
        struct.pack_into('<2Q',self.mem,self.packet+56,55,66)
        struct.pack_into('<4Q',self.mem,self.packet+120,87,37,111,99)
        struct.pack_into('<Q',self.mem,self.packet+176,41)

    def test_wait_only_for_unclaimed_consumer(self):
        identity=(101,102,55,66)
        def claim(_):
            struct.pack_into('<I',self.mem,32,102)
        struct.pack_into('<I',self.mem,32,0)
        with patch.object(w.time,'sleep',side_effect=claim) as sleep:
            w.await_consumer(self.base,identity,10000000)
            sleep.assert_called_once()
        for offset,value in ((32,103),(16,54),(48,1),(36,1)):
            self.setUp()
            struct.pack_into('<I',self.mem,offset,value)
            with patch.object(w.time,'sleep',side_effect=AssertionError),self.assertRaises(ValueError):
                w.await_consumer(self.base,identity,10000000)

    def test_layout(self):
        self.assertTrue(w.valid(self.base,101,102,55,66,10000000))
        self.assertFalse(w.valid(self.base,101,102,55,67,10000000))
        for phase in range(6):
            struct.pack_into('<I',self.mem,self.slot,phase)
            self.assertEqual(w.snapshot(self.base,1,101,102,55,66),
                             (phase,87,37,99,41) if phase in (1,2,3,4) else None)
        struct.pack_into('<I',self.mem,self.slot,1)
        self.assertIsNone(w.snapshot(self.base,1,101,102,55,1))

    def test_only_join_same_output(self):
        events = [(100,0,1,87,37,99,40),(110,0,1,87,37,99,41),
                  (130,0,1,87,37,99,41),(160,0,3,87,37,99,41)]
        self.assertEqual(w.bounds(events,(87,37,99,41),105,155),{1:[110,130]})
        self.assertEqual(w.bounds(events,(87,37,98,41),105,155),{})


    def test_live_deadline_counts_from_frame_start(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'artifacts') as tmp:
            folder=Path(tmp)
            frame=struct.pack('<12IQ2I8Q',87,1,2,2,3,1,1,0,0,0,0,50000<<16,
                              5000,0,0,1000,5100,502000,0,502001,502010,37,99)
            (folder/'NATIVE-GATE-001.bin').write_bytes(frame)
            (folder/'receiver-timing.csv').write_text('10000000\n87,37,99,0,50000,51000,501000,502000,41\n')
            (folder/'export-qpc.bin').write_bytes(struct.pack('<3Q',5000,501000,502000))
            event=report(folder)['misses'][0]
            self.assertEqual(event['deadline_polls'],2)
            self.assertEqual(event['gate_to_pool_ms'],50.1)

    def test_missed_request_and_partial_samples(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'artifacts') as tmp:
            folder=Path(tmp)
            native=folder/'native'
            native.mkdir()
            (native/'hold.csv').write_text('10,87,0,0,0,0,3,33333\n15,88,0,0,0,0,3,33333\n')
            (native/'stages.csv').write_text('87,37,99,100\n88,38,99,300\n')
            (folder/'receiver-timing.csv').write_text('10000000\n87,37,99,0,500,550,560,580,41\n')
            (folder/'export.csv').write_text('200,0,2,87,37,99,41\n300,0,3,87,37,99,42\n')
            result=report(folder)
            self.assertEqual((result['joined'],result['sampled']),(1,1))
            self.assertEqual(result['misses'][0]['observed_ms'],{2:[.01,.01]})
            self.assertNotIn('receive_ms',result['misses'][1])
            # No receiver receipt. Keep any independently sampled export
            # separate, even if the next frame has a different output ID.
            with (folder/'export.csv').open('a') as f:
                f.write('310,0,1,88,38,99,42\n325,0,2,88,38,99,42\n')
            from array import array
            (folder/'export-qpc.bin').write_bytes(array('Q',[200,310,325,400000]).tobytes())
            missed=report(folder)['misses'][1]
            self.assertEqual(missed['sampled_outputs'],[42])
            self.assertEqual(missed['deadline_polls'],2)
            self.assertNotIn('receive_ms',missed)


if __name__=='__main__':
    unittest.main()
