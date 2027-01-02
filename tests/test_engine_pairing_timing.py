import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
from pairing_timing import summarize, ROW, LIMIT


class PresentationTimings(unittest.TestCase):
    def setUp(self):
        self.one = (10,12,13,14,15,18,1,1)
        self.two = (27,28,31,33,37,35,2,2)
        self.state = dict(nativeEvents=2,published=2,shown=2,busy=0,outputs=8,repeats=4)

    def analyze(self,*rows,**changes):
        return summarize(b''.join(ROW.pack(*x) for x in rows),dict(self.state,**changes),1000)

    def test_mission_pause_cannot_inflate_startup_or_game_outputs(self):
        report=self.analyze(self.one,self.two,outputs=1009,skipped=1,transitionPanels=1000)
        self.assertEqual((report['before_first'],report['unique'],report['repeats']),(2,2,4))
        self.assertEqual((report['loading_outputs'],report['transition_outputs']),(1,1000))
        self.assertNotIn('transition_outputs',self.analyze(self.one,self.two))
        for invalid in (-1,3):
            self.assertFalse(self.analyze(self.one,self.two,transitionPanels=invalid)['complete'])

    def test_same_clock_and_both_rhi_execution_orders(self):
        report=self.analyze(self.one,self.two)
        self.assertTrue(report['complete'])
        self.assertEqual(report['image_age_ms']['worst'],8)
        self.assertEqual(report['source_intervals_ms']['p95'],17)
        self.assertEqual(report['before_first'],2)
        self.assertEqual(report['repeats'],4)

    def test_loading_check_distinguishes_panel_from_real_and_repeated_images(self):
        trial=self.analyze(self.one,self.two,skipped=1200,outputs=1208)
        self.assertTrue(trial['complete'])
        self.assertEqual(trial['loading_outputs'],1200)
        self.assertEqual(trial['before_first'],2)
        self.assertEqual((trial['unique'],trial['repeats']),(2,4))
        for bad in (-1,3):
            self.assertFalse(self.analyze(self.one,self.two,skipped=bad)['complete'])
        self.assertNotIn('loading_outputs',self.analyze(self.one,self.two,skipped=0))

    def test_reject_unsequenced_clock_or_missing_items(self):
        for bad in (self.one, (27,28,29,25,30,36,2,2),(27,28,30,31,32,33,2,1)):
            self.assertFalse(self.analyze(self.one,bad)['complete'])
        self.assertFalse(self.analyze(self.one)['complete'])
        self.assertFalse(self.analyze(self.one,self.two,nativeEvents=LIMIT+1)['complete'])
        self.assertFalse(self.analyze(self.one,self.two,outputs=2)['complete'])

    def test_separate_full_slots_and_published_tail(self):
        s=self.analyze(self.one,(27,0,0,0,0,0,2,0),(45,46,0,0,0,0,3,2),
                       nativeEvents=3,shown=1,busy=1)
        self.assertTrue(s['complete'])
        self.assertEqual(s['dropped'],1)
        self.assertEqual(s['pending'],1)
        self.assertEqual(s['unique'],1)

    def test_native_audit_does_not_claim_display(self):
        s=self.analyze((15,0,0,0,0,0,1,0),(33,0,0,0,0,0,2,0),native_only=True,
                       published=0,shown=0,outputs=0,repeats=0)
        self.assertTrue(s['complete'])
        self.assertIsNone(s['image_age_ms'])
        self.assertEqual(s['source_intervals_ms']['p95'],18)
