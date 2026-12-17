import sys
from pathlib import Path
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import damage_blind as blind


class BlindTests(unittest.TestCase):
    def test_proof_inputs_denied(self):
        guard = blind.input_guard([Path('one.mod')],[])
        guard('open',('one.mod','rb',0))
        for path in ['census.json','pack-test-fca.json','other.mod','models.bin','../one.mod']:
            with self.assertRaises(PermissionError):
                guard('open',(path,'rb',0))
        with self.assertRaises(PermissionError):
            guard('open',('one.mod','wb',0))

    def test_different_levels_cannot_form_chain(self):
        labels = {0:1,1:2,2:3}
        self.assertEqual(blind.tier_chains(labels,[(0,1,[0,2]),(1,2,[1,2])])[:3],[2,2,3])

    def test_indirect_contact_requires_one_scar_and_tier(self):
        from check_blind_contacts import indirect
        rows = [dict(crossings=[(0,1,[2]),(1,2,[1,2])],levels=[1,2,3]+[1]*6)]
        self.assertEqual(indirect(rows,{0:0,1:1,2:2},(0,2)),[(0,2,[0,1,2])])
        self.assertFalse(indirect(rows,{0:0,1:1,2:2},(0,4)))

    def test_crossing_chain_only_counts_painted_links(self):
        # 0-1 is a conventional edge. 1-2 and 2-3 are physical crossings.
        self.assertEqual(blind.chain({0:4,1:4,2:9,3:7},[(0,1),(1,2),(2,3)]),3)
        self.assertEqual(blind.chain({0:4,1:4,2:9,3:7},[(0,1),(2,3)]),2)
        self.assertEqual(blind.chain({},[]),0)


if __name__=='__main__':
    unittest.main()
