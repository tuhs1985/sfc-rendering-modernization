import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import bridge_simulator as sim


class SimulatorTests(unittest.TestCase):
    def test_receipt_paths_round_trip(self):
        with tempfile.TemporaryDirectory(dir=sim.LAB if sim.LAB.exists() else sim.ROOT/'tests') as d:
            p=Path(d)/'receipt'
            p.write_bytes(b'original')
            self.assertEqual(sim.sha(p),sim.sha(str(p)))

    def setUp(self):
        self.row=[0]*96
        self.row[:8]=[1,3,25,80,1,123,456,4]
        for i in (8,49,66):
            for j in (0,5,10,15):
                self.row[i+j]=0x3f800000
        self.row[85:87]=[0x44f00000,0x44870000]

    def test_schedule_relative_and_ordered(self):
        rows=[self.row,self.row.copy()]
        rows[1][2:4]=[31,180]
        stream=sim.timeline(rows,(3,4,123,456))
        self.assertEqual([x[0] for x in stream],[0,100])
        self.assertEqual(rows[0][3],80)
        with self.assertRaises(ValueError):sim.timeline(rows[::-1],(3,4,123,456))

    def test_reject_mismatches(self):
        for i,v in ((1,8),(7,9),(8,0x7fc00000),(5,99),(85,0),(0,-1)):
            row=self.row.copy()
            row[i]=v
            with self.assertRaises(ValueError):sim.timeline([row,self.row],(3,4,123,456))
        with self.assertRaises(ValueError):sim.timeline([self.row[:-1]],(3,4,123,456))

    def test_grid_preserves_identity_and_spacing(self):
        for count in sim.COUNTS:
            rows=[self.row.copy() for _ in range(count)]
            for i,row in enumerate(rows):row[1]=row[7]=i+1
            sim.grid(rows)
            self.assertEqual(len({(r[11],r[15]) for r in rows}),count)
            self.assertEqual({r[19] for r in rows},{sim.word(-310)})
            self.assertEqual([r[1] for r in rows],list(range(1,count+1)))

    def test_misses_are_not_successes(self):
        samples=[[0,0,2,1,10],[20,0,3,0,33],[40,2,2,1,12]]
        r=sim.metrics(samples,1,3)
        self.assertEqual((r['timeouts'],r['full'],r['skipped'],r['repeats']),(1,2,1,1))
        self.assertEqual(r['median_ms'],11)
        with self.assertRaises(ValueError):sim.metrics([],1,3)

    def test_admission_requires_visible_owners(self):
        log='NATIVE_COHORT_PIXELS owners_with_pixels=2 seen_owners=2\n'
        self.assertEqual(sim.visible(log,2),2)
        for invalid in ('',log.replace('pixels=2','pixels=1'),log+'stale'):
            with self.assertRaises(ValueError):sim.visible(invalid,3 if invalid.endswith('stale') else 2)
