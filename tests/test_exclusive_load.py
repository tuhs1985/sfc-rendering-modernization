from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import operation_load as p


class Load(unittest.TestCase):
    def test_real_distributions_only_count_paired_routes(self):
        self.assertEqual([3,19],p.tails([3]*17+[4]+[19,20]))
        for data in [[],[3,2],[2**32],[-3,0]]:
            with self.assertRaises(ValueError):
                p.tails(data)

    def test_order_alternates_and_keeps_all_workloads(self):
        schedule=list(p.sequence())
        self.assertEqual(672,len(schedule))
        for i in range(0,len(schedule),8):
            pairs=schedule[i:i+8]
            self.assertEqual(4,len(set(s[0] for s in pairs)))
            for first,other in zip(pairs[::2],pairs[1::2]):
                self.assertEqual(first[0],other[0])
                self.assertEqual({1,2},{first[1],other[1]})
        for g in range(4):
            self.assertEqual(sum(pos==g and enabled==1 for pos,enabled in schedule[::2]),42)

    def test_hardware_is_checked_even_when_collection_is_disabled(self):
        with self.assertRaises(ValueError):
            p.review(b'\0'*16,None,[125,132,894,1250])


if __name__=='__main__':
    unittest.main()
