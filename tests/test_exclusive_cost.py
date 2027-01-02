"""Timing differences require paired, ordered, hardware-valid measurements."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import operation_cost as t


class Duration(unittest.TestCase):
    def test_cpu_and_gpu_clocks_are_independent(self):
        row=(1000,10,11,14,16,10000,1500,1510,1525)
        got=t.elapsed(row)
        self.assertEqual((6,3,1,1.5,2.5),tuple(got.values()))
        for i in range(len(row)):
            cut=list(row)
            cut[i]=0
            with self.assertRaises(ValueError):
                t.elapsed(cut)
        with self.assertRaises(ValueError):
            t.elapsed((1000,10,12,11,16,10000,1500,1501,1510))

    def test_resolve_readback_upload_and_unpack_are_not_interchangeable(self):
        row=(1000,10,11,14,16,10000,1500,1510,1525,1513,1521,1523)
        values=t.elapsed(row)
        self.assertEqual((.3,.8,.2,.2),tuple(values[k] for k in ('pack','readback','upload','unpack')))
        for bad in [row[:-1],row[:-3]+(1510,1530,1524),row[:-3]+(1510,1515,1514)]:
            with self.assertRaises(ValueError):
                t.elapsed(bad)

    def test_rotating_trials_preserve_pairs(self):
        for n in range(10):
            self.assertEqual({(role,watch) for watch in (1,2) for role in (0,1,2)},
                             set(t.order(n)))
        self.assertEqual(6,len({t.order(i)[0] for i in range(6)}))

    def test_reject_missing_and_duplicate_timing_rows(self):
        for raw in [b'',b'SFCBTIM1',b'SFCBTIM1'+b'\0'*t.COST.size*t.TOTAL]:
            with self.assertRaises(ValueError):
                t.report(raw,[{}]*8)


if __name__=='__main__':
    unittest.main()
