import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/rendering/ue'))
from deferred_library import LayoutChoices


class LayoutVariantTests(unittest.TestCase):
    def setUp(self):
        self.select=LayoutChoices()
        self.retired={}

    def pick(self,epoch,model='fca',session='game',options=(0,1)):
        return self.select.choose(session,epoch,model,options,self.retired)

    def test_identical_ships_concurrent_first_lookups_and_repeat(self):
        gate=Barrier(2)
        def request(epoch):
            gate.wait(timeout=3)
            return self.pick(epoch)
        with ThreadPoolExecutor(2) as workers:
            pair=list(workers.map(request,[11,12]))
        self.assertEqual(sorted(pair),[0,1])
        for _ in range(4):
            self.assertEqual([self.pick(11),self.pick(12)],pair)

    def test_retirement_releases_only_that_owners_choice(self):
        self.assertEqual([self.pick(i) for i in range(4)],[0,1,0,1])
        self.retired[1]=100
        self.select.retire('game',self.retired)
        self.pick(1)  # A read already in flight cannot reclaim the slot.
        self.assertEqual(self.pick(4),1)
        self.assertEqual(self.pick(3),1)
        self.assertNotIn(1,self.select.owners['game','fca'])

    def test_independent_models_restart_and_partial_set(self):
        self.assertEqual(self.pick(7),0)
        self.assertEqual(self.pick(8),1)
        self.assertEqual(self.pick(8,'lpft'),0)
        self.assertEqual(self.pick(8,session='next'),0)
        self.assertEqual(self.pick(10,options=(1,3)),3)
        # A later LOD missing the chosen layout must fall back, never reroll.
        self.assertEqual(self.pick(10,options=(0,1)),3)
