"""Independent readback checks including missed observations and a stopped subscriber."""
import json
import sys
from pathlib import Path
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from gameplay_mcp import graphics as g, gpu_server as producer
from gameplay_mcp.exchange import Latest
from gameplay_mcp.observer import STALE_MS
from gameplay_mcp.recording import require

SAVED = ROOT/'artifacts/ue-exclusive/operations/background/proof'
NAMES = ('20270101-072628-901352-rgba','20270101-072631-469551-bgra','20270101-072634-021885-msaa')


class Correspondence(unittest.TestCase):
    def test_ambiguity_or_wrong_stamp_does_not_change_damage(self):
        scene = producer.sample(9,9,producer.VIEW)
        record = dict(owner=1,revision=2,frame=9,sequence=9,level=3)
        for mismatch in [dict(owner=3),dict(revision=4),dict(sequence=8),dict(frame=10),dict(level=7)]:
            result = producer.telemetry(9,9,scene['instances'],[dict(record,**mismatch)])
            self.assertIsNone(result[0]['damage'])
        with self.assertRaises(ValueError):
            producer.telemetry(9,9,scene['instances'],[record,record])


@unittest.skipUnless(g.DLL.exists(),'Build the separate D3D11 fixture first')
class Hardware(unittest.TestCase):
    def test_native_row_copy_survives_immediate_reuse_across_formats(self):
        import io
        from PIL import Image
        with g.Device() as dev:
            for mode,order in [(0,'RGBA'),(1,'BGRA'),(2,'RGBA')]:
                dev.configure(640,360,mode)
                expected = dev.request(1)
                counters,values = Latest(),Latest(1024*1024)
                stream = producer.Producer(dev,counters,values,'isolated')
                stream.step(1,1)
                for frame in range(2,50):
                    time.sleep(.002)
                    stream.step(frame,1)
                    if values.serial.value:
                        break
                dev.request(2)  # The producer staging area has already been overwritten.
                _,meta,pixels = values.get()
                self.assertEqual(json.loads(meta)['channels'],order)
                image = Image.open(io.BytesIO(g.encode(pixels,dev.extent,order)))
                self.assertTrue(image.tobytes('raw','BGRA')==expected)

    def test_resize_cancels_only_old_ticket_and_keeps_observations_consistent(self):
        with g.Device() as dev:
            dev.configure(640,360,0)
            counters,values = Latest(),Latest(1024*1024)
            stream = producer.Producer(dev,counters,values,'isolated')
            reader = producer.Reader(counters,'isolated',producer.MODE)
            stream.step(1,1)
            first = reader.current()
            self.assertEqual(first['items'][0]['damage'],2)
            dev.configure(320,180,0)
            stream.step(2,1)
            new = reader.current()
            self.assertFalse(stream.pending)
            self.assertEqual(stream.demand.active,0)
            self.assertEqual(stream.expired,1)
            self.assertEqual(new['generation'],2)
            self.assertEqual(new['extent'],[320,180])
            self.assertEqual(new['camera']['viewport'],[0,0,320,180])
            self.assertIsNone(values.get())
            time.sleep(.27)
            stream.step(3,2)
            head = reader.current()
            for f in range(4,30):
                time.sleep(.002)
                stream.step(f,2)
                if values.serial.value:
                    break
            _,meta,pixels = values.get()
            marked = json.loads(meta)
            self.assertEqual((marked['image'],marked['request']),(3,2))
            self.assertEqual(marked['view'],head['view'])
            self.assertEqual(marked['items'],head['items'])
            self.assertEqual(marked['tick'],head['offer_qpc'])
            self.assertEqual(marked['camera']['viewport'],head['camera']['viewport'])
            self.assertEqual(len(pixels),320*180*4)

    def test_demand_backpressure_and_expiry(self):
        with g.Device() as dev:
            dev.configure(640,360,0)
            counters,values = Latest(),Latest(1024*1024)
            stream = producer.Producer(dev,counters,values,'isolated')
            stream.step(1,1)
            self.assertEqual(dev.submit(2,True),2)
            with values.lock:
                for frame in range(3,100):
                    stream.step(frame,2)
                    time.sleep(.001)
            self.assertEqual(stream.shed,2)
            self.assertEqual(dev.stats()['busy'],1)
            self.assertIsNone(values.get())
            time.sleep(.26)
            stream.step(101,3)
            time.sleep((STALE_MS+10)/1000)
            stream.step(102,3)
            self.assertIsNone(values.get())
            self.assertEqual(stream.expired,1)
            counters.detach()
            values.detach()
            for frame in range(103,300):
                stream.step(frame,4)
            self.assertEqual(dev.stats()['issued'],2)
            self.assertEqual(stream.trace.records,299-2)  # 2 is the busy probe, 100 is skipped.

    @unittest.skipUnless(all((SAVED/name/'confirmed.json').is_file() for name in NAMES),
                         'Need retained local UE standalone captures')
    def test_existing_packaged_backbuffers_and_grab(self):
        with g.Device() as dev:
            for mode,name in enumerate(NAMES):
                folder = SAVED/name
                result = json.loads((folder/'confirmed.json').read_bytes())
                self.assertTrue(result['passed'] and result['private_window'])
                self.assertEqual(result['receipt'],'7d7a0982733b1b1636667f11f9e5eb04b6defe56251b611bf3246ee3a14d74ed')
                dev.configure(640,360,mode)
                for frame in range(1,5):
                    old = (folder/f'frame-{frame}.bgra').read_bytes()
                    self.assertEqual(len(old),640*360*4)
                    self.assertTrue(dev.request(frame)==g.expected(old,640,mode,frame))
