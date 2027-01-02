"""Windowless D3D11 observer. The interactive game has no dependency on this development build."""
import base64
import io
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools/ue_wrapper'),str(ROOT/'tools/ue_wrapper/pairing')]
from gameplay_mcp import graphics as gpu
from gameplay_mcp.client import Client


class PixelContract(unittest.TestCase):
    def test_late_stale_or_wrong_view_has_no_image(self):
        stamp = time.perf_counter_ns()
        packet = dict(generation=2,image=8,request=1,mission=1,frame=8,tick=stamp,
                      session='a',extent=[4,4],content=[0,0,4,4],viewport=[0,1,4,3])
        accepted = gpu.check(packet,'a',1,2,0,64,now=stamp)
        self.assertTrue(accepted)
        for change in [dict(session='other'),dict(generation=3),dict(image=0),dict(image=9),
                       dict(request=2),dict(tick=stamp+1),dict(content=[0,1,4,4]),
                       dict(viewport=[0,1,4,4]),dict(mission=0),dict(tick=stamp-500_000_000)]:
            self.assertFalse(gpu.check(dict(packet,**change),'a',1,2,0,64,now=stamp),change)
        self.assertFalse(gpu.check(packet,'a',1,2,8,64,now=stamp))
        self.assertFalse(gpu.check(packet,'a',1,2,0,63,now=stamp))
        self.assertFalse(gpu.check(packet,'a',1,2,0,64,now=stamp+251_000_000))

    def test_one_request_and_finite_budget(self):
        limits = gpu.Demand()
        self.assertTrue(limits.ask(1,60,100_000_000))
        self.assertFalse(limits.ask(2,60,300_000_000))
        limits.finish(1)
        self.assertFalse(limits.ask(1,60,400_000_000))
        self.assertFalse(limits.ask(2,60,100_000_002))
        self.assertFalse(limits.ask(2,100_000_000,700_000_000))
        for i in range(2,gpu.CAP+1):
            self.assertTrue(limits.ask(i,60,i*2_000_000_000))
            limits.finish(i)
        self.assertFalse(limits.ask(100,60,20_000_000_000))


@unittest.skipUnless(gpu.DLL.is_file(),'Build the separate D3D11 fixture first')
class Hardware(unittest.TestCase):
    def test_staging_and_resize(self):
        import proof
        with gpu.Device() as d:
            for trial, (width,height,mode) in enumerate([(640,360,0),(641,361,1),(640,360,2),
                                                       (1920,1080,0)],1):
                d.configure(width,height,mode)
                for frame in (1,2,265):
                    data = d.request(frame)
                    pixels = proof.reference(width,height,(frame-1)%2,mode==2)
                    stamped = gpu.expected(pixels,width,mode,frame)
                    self.assertEqual(data==stamped,True,(trial,frame,len(data)))
                d.submit(980,True)
                d.configure(640,360,0)
                self.assertIsNone(d.read())
                self.assertEqual(d.stats()['cancelled'],trial)

    def test_exact_png_through_the_actual_stdio_boundary(self):
        import proof
        from PIL import Image
        with Client([sys.executable,'-I','-B',str(gpu.ENTRY),'--gpu-fixture']) as client:
            info = client.call('start_trial',trial='synthetic-gpu')
            session = info['session']
            client.call('wait_for_observation',session=session,after=0,timeout_ms=3000)
            result = client.request('tools/call',dict(name='get_game_frame',arguments=dict(session=session)))
            self.assertFalse(result.get('isError'),result.get('structuredContent'))
            h = result['structuredContent']
            self.assertEqual(h['mode'],'synthetic-gpu')
            self.assertEqual(h['content'],[0,0,640,360])
            self.assertEqual(h['viewport'],[40,10,600,340])
            self.assertEqual(h['orientation'],'top-left')
            self.assertLessEqual(h['returned_age_ms'],250)
            self.assertEqual(h['image'],h['frame'])
            self.assertEqual(h['items'][0]['damage'],2)
            encoded, = (v for v in result['content'] if v['type']=='image')
            image = Image.open(io.BytesIO(base64.b64decode(encoded['data'],validate=True)))
            pixels = proof.reference(640,360,(h['image']-1)%2,False)
            self.assertEqual(image.tobytes('raw','BGRA')==gpu.expected(pixels,640,0,h['frame']),True)
            self.assertEqual(client.call('stop_trial',session=session)['status'],'detached')
