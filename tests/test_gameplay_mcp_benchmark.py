"""The staged timing gate must fail closed and report subscriber omissions separately."""
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from gameplay_mcp import benchmark as b


class Gate(unittest.TestCase):
    def row(self,arm='images'):
        n = 8 if arm=='images' else 0
        return dict(arm=arm,sample_frames=b.FRAMES,total_dropped=0,missed=0,rejected=0,
                    skipped=0,work_us=[60]*b.FRAMES,interval_us=[16667]*(b.FRAMES-1),
                    sampled=b.FRAMES if arm!='off' else 0,raw_bytes=n*640*360*4,
                    images=[dict(frame=f,matched=True,age_us=20000) for f in b.REQUESTS][:n],
                    gpu=dict(issued=n,ready=n,busy=0,pending=0,cancelled=0))

    def test_three_complete_repetitions(self):
        rows = [self.row(x) for x in b.ORDER]
        self.assertEqual(len(rows),9)
        self.assertTrue(b.evaluate(rows)['complete'])
        self.assertFalse(b.evaluate(rows[1:])['complete'])
        self.assertFalse(b.evaluate(rows+[rows[0]])['complete'])
        self.assertEqual(b.percentiles([3,1,5,2,4])['p50'],3)

    def test_full_size_uses_four_requests_and_keeps_raw_quota(self):
        w,h = 1920,1080
        self.assertEqual(b.schedule((w,h)),b.REQUESTS[::2])
        self.assertEqual(b.schedule(b.SIZE),b.REQUESTS)
        self.assertLessEqual(len(b.schedule((w,h)))*4*w*h,b.g.RAW_LIMIT)
        with self.assertRaises(ValueError):
            b.schedule((3840,2160))

    def test_bounded_encoder_leaves_the_sampler_free_and_never_queues_a_second(self):
        import threading
        started,done = threading.Event(),threading.Event()

        def encode(data):
            started.set()
            if not done.wait(2):
                raise TimeoutError('Encoder did not yield')
            return data

        with b.g.Encoder() as worker:
            self.assertTrue(worker.start(encode,42))
            self.assertTrue(started.wait(2))
            try:
                self.assertFalse(worker.start(encode,43))
                self.assertIsNone(worker.take())
            finally:
                done.set()
            self.assertEqual(worker.take(timeout=2),42)
            self.assertIsNone(worker.take())
            self.assertTrue(worker.start(encode,44))
            self.assertEqual(worker.take(timeout=2),44)

    def test_drops_mismatch_and_tails(self):
        rows = [self.row(x) for x in b.ORDER]
        a = rows[2]
        for v in [dict(total_dropped=1),dict(skipped=1),dict(missed=1),dict(sampled=1),
                  dict(work_us=a['work_us'][:-1]+[34000]),dict(images=a['images'][:-1]),
                  dict(interval_us=a['interval_us'][:-1]+[38000]),dict(gpu=dict(a['gpu'],busy=1))]:
            self.assertFalse(b.evaluate(rows[:2]+[dict(a,**v)]+rows[3:])['complete'])
        a['images'][-1]['matched']=False
        self.assertFalse(b.evaluate(rows)['complete'])
