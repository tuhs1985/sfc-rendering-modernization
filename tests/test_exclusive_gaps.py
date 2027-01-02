"""The clock accounting must neither lose waits nor subtract unrelated medians."""
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import operation_gaps as gaps


class Phase(unittest.TestCase):
    def test_join_only_same_end_intervals(self):
        r=SimpleNamespace(first=11,resolve=13,read=16,write=20,unpack=25,end=31)
        self.assertEqual([1,2,3,4,5,6,21,3,6],list(gaps.split(r,10,1000).values()))
        for i in vars(r):
            with self.assertRaises(ValueError):
                gaps.split(SimpleNamespace(**{**vars(r),i:2}),10,1000)

    def test_paired_delay_rejects_wrong_position_and_negative_timing(self):
        inside=(120,180,140,150)
        before=(90,180,90,100)
        self.assertEqual((10,60),gaps.hold(1,inside,120,165,1000))
        self.assertEqual((10,90),gaps.hold(0,before,120,165,1000))
        for m,r in ((0,inside),(1,before),(1,(120,180,154,146)),(0,(91,182,92,124))):
            with self.assertRaises(ValueError):
                gaps.hold(m,r,120,165,1000)


if __name__=='__main__':
    unittest.main()
