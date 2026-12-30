import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import replay_break_sequence as replay


class SequenceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.folder=self.root/'sequential/run1/trial'
        (self.folder/'native').mkdir(parents=True)
        self.trace=dict(outputs=[],error=None,limit_reached=False)
        with (self.folder/'native/frames.csv').open('w',newline='') as native, \
             (self.folder/'native.log').open('w') as log, \
             (self.folder/'receiver-timing.csv').open('w') as clock:
            writer=csv.writer(native)
            writer.writerow('pose frame sequence hash outcome members offered'.split())
            clock.write('10000000\n')
            for step in range(11,26):
                outcome=3 if step==14 else 2
                ids=[] if step==14 else [1,3]
                writer.writerow([step,step,42,99,outcome,len(ids),100])
                print('BREAK',step,step,min(7,step-8),outcome,*ids,file=log)
                self.trace['outputs'].append(dict(frame=step,sequence=42,hash=99,members=[[1,1]]))
                clock.write(f'{step},42,99,0,20100,0,0,60100,1\n')
        self.save()

    def save(self):
        (self.folder/'break-membership.json').write_text(json.dumps(self.trace))

    def test_ui_capture_order(self):
        self.assertEqual(replay.fragment_order(3),(2,1,4,3,0))
        self.assertEqual(replay.parent_slot(3,'parent-first'),0)
        self.assertEqual(replay.ui_widths('parent-first'),(1920,1920,1917,1910,1900,1887,1871,1852))
        self.assertEqual(replay.parent_slot(3,True),2)
        self.assertEqual(replay.parent_slot(3,False),1)
        self.assertEqual(replay.ui_widths(),(1720,1722,1729,1744,1770,1810,1867,1920))

    def test_five_ship_sequence(self):
        self.assertEqual(replay.fragment_order(5), (2,4,1,0,3))
        self.assertEqual(replay.fragment_order(3), (2,1,4,3,0))
        self.assertEqual([replay.source_count(i,5,False) for i in range(9,17)], [5,4,3,4,5,6,7,7])
        self.assertEqual([replay.source_count(i,5,True) for i in range(9,17)], [5,4,5,6,7,8,9,9])

    def test_return_does_not_prove_insertion(self):
        row=replay.timeline(self.folder)[3]
        self.assertEqual((row['pool_ms'],row['receive_ms']),(6,2))
        self.assertEqual(row['inserted'],[])
        self.assertTrue(row['returned'])

    def test_receiver_decision_requires_matching_identity(self):
        with (self.folder/'receiver-decisions.csv').open('w') as f:
            f.write('frame,sequence,hash,result,admitted,submitted\n')
            f.write('14,42,99,reserve_unavailable,20100,30100\n')
            f.write('15,42,98,qualification_failed,20100,30100\n')
        rows=replay.timeline(self.folder)
        self.assertEqual(rows[3]['decision'],'reserve_unavailable')
        self.assertEqual(rows[3]['submitted_ms'],3)
        self.assertIsNone(rows[4]['decision'])

    def test_rejection_identifies_owner_slot(self):
        (self.folder/'receiver-decisions.csv').write_text(
            'frame,sequence,hash,result,failed_check,expected_owner,owner_slot,observed_owner\n'
            '14,42,99,qualification_failed,owner_empty,2147483650,3,0\n')
        row=replay.timeline(self.folder)[3]
        self.assertEqual(row['failed_check'],'owner_empty')
        self.assertEqual((row['expected_owner'],row['owner_slot'],row['observed_owner']),(2147483650,3,0))

    def test_activation_join_rejects_ambiguous_arrivals_only(self):
        from report_fragment_activation import table
        path=self.folder/'activation.csv'
        path.write_text('frame,sequence,hash,ticks\n1,2,3,1\n1,2,3,4\n1,2,4,2\n')
        self.assertEqual(table(path,{(1,2,4)})[(1,2,4)]['ticks'],'2')
        with self.assertRaisesRegex(ValueError,'Ambiguous'):
            table(path,{(1,2,3)})

    def test_unmatched_is_inconclusive(self):
        self.trace['outputs'][0]['hash']+=1
        self.save()
        self.assertIsNone(replay.timeline(self.folder)[0]['returned'])

    def test_compact_only_completed_scratch(self):
        d=self.folder/'service/definitions'
        d.mkdir(parents=True)
        p=d/'mesh.surfacebin'
        p.write_bytes(b'one')
        with patch.object(replay.sim,'LAB',self.root):
            with self.assertRaises(ValueError):replay.compact_inputs(self.folder)
            (self.folder/'sequence.json').write_text('[]')
            replay.compact_inputs(self.folder)
            ref=json.loads((self.folder/'inputs.json').read_text())[p.name]
            self.assertEqual((self.root/'sequential/inputs-by-hash'/ref).read_bytes(),b'one')
            self.assertFalse(p.exists())
