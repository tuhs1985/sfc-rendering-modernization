import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
from stage_timing import summarize

class StageTiming(unittest.TestCase):
    def test_join_requires_matching_frame_sequence_and_hash(self):
        trace=(5,7,9,100,103,109,114,116,1)
        gate=dict(frame=5,sequence=7,hash=9,offered=100,inserted=118,presented=120)
        for key in ('frame','sequence','hash','offered'):
            self.assertEqual(summarize([trace],1000,[dict(gate,**{key:10})])['joined'],0)
        result=summarize([trace],1000,[gate])
        self.assertEqual(result['joined'],1)
        self.assertEqual(result['source_to_receiver']['median'],3)
        self.assertEqual(result['receiver_to_render_ready']['median'],6)
        self.assertEqual(result['render_ready_to_ack']['median'],5)
        self.assertEqual(result['pool_to_insert']['median'],2)
    def test_missing_fence_and_timeout_are_not_zero_duration(self):
        result=summarize([(5,7,9,100,103,0,114,116,1)],1000,
            [dict(frame=5,sequence=7,hash=9,offered=100,inserted=0,presented=120)])
        self.assertEqual(result['receiver_to_render_ready']['samples'],0)
        self.assertEqual(result['pool_to_insert']['samples'],0)
        self.assertEqual(result['source_to_pool']['median'],16)
