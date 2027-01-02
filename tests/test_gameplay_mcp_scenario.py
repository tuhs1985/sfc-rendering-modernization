"""Two mission choreography on a generated receiver, with no native game access."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from gameplay_mcp import rehearsal as lab
from gameplay_mcp.synthetic_route import EXE


@unittest.skipUnless(EXE.is_file(),'Build the isolated local receiver')
class Guided(unittest.TestCase):
    def test_new_views_and_damage_are_verified_separately(self):
        r = lab.run(False)
        self.assertTrue(lab.passed(r))
        self.assertTrue(r['clean'])
        self.assertFalse(r['gameplay'])
        self.assertEqual(len(r['arms']),2)
        self.assertEqual(r['arms'][0]['mission'],1)
        self.assertEqual(r['arms'][1]['mission'],2)
        self.assertGreater(r['arms'][1]['view'],r['arms'][0]['view'])
        self.assertEqual(len(r['actions']),20)
        self.assertEqual(r['route']['downs'],r['route']['ups'])
        self.assertNotIn('session',str(r))
        self.assertIsNone(r['enhanced_reset'])
        self.assertTrue(all(x['status']=='verified' for x in r['actions']))
        for change in ('repeated','wrong_view','old_damage','missing','repeated_id','wrong_level','unarmed'):
            a = copy.deepcopy(r)
            if change=='repeated':
                a['actions'][2]['verified_frame']=a['actions'][2]['dispatch_frame']
            if change=='wrong_view':
                a['arms'][1]['view']=a['arms'][0]['view']
            if change=='old_damage':
                a['milestones'][1]['frame']=a['milestones'][0]['frame']
            if change=='missing':
                a['actions'].pop()
            if change=='repeated_id':
                a['actions'][2]['request']=a['actions'][1]['request']
            if change=='wrong_level':
                a['milestones'][0]['damage']=2
            if change=='unarmed':
                a['actions'][0]['receipt']=False
            self.assertFalse(lab.passed(a),change)

    def test_interruption_retains_only_verified_prefix(self):
        r = lab.run(True)
        self.assertTrue(lab.passed(r))
        self.assertTrue(r['interrupted'])
        self.assertFalse(r['armed'])
        self.assertEqual(r['actions'][-1]['status'],'unconfirmed')
        self.assertEqual(r['last_verified'],'m1-orbit')
        self.assertEqual(len(r['actions']),5)
        self.assertEqual(r['route']['held'],0)
        self.assertEqual(r['route']['leaks'],0)
        self.assertEqual(len(r['arms']),1)
        self.assertFalse(r['release_uncertain'])
