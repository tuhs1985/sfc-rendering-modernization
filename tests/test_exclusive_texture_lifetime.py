"""Check the live-independent texture fixture against adversarial control records."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import texture_lifetime as lab


class Transcript(unittest.TestCase):
    def test_preparation_is_gpu_work_too(self):
        # 2 original world quads + 1 UI quad in two submissions. Keep one.
        row=dict(visited=2,accepted=2,indices=18,attempted=18,callbacks=2,
                 conversions=2,linked=2,dropped=0,submitted=6,primitives=6)
        lab.verify_counts(row,2,1,lab.KEEP)
        for key in row:
            with self.subTest(key=key), self.assertRaises(ValueError):
                lab.verify_counts({**row,key:row[key]+1},2,1,lab.KEEP)

    def test_a_correct_gpu_total_cannot_cover_a_missing_texture(self):
        row=dict(visited=2,accepted=2,indices=18,attempted=18,callbacks=2,
                 conversions=1,linked=1,dropped=0,submitted=12,primitives=6)
        with self.assertRaises(ValueError):
            lab.verify_counts(row,2,1,lab.KEEP)

    def test_cold_versus_reuse_and_hidden_draw(self):
        row=dict(visited=2,accepted=2,indices=12,attempted=12,callbacks=2,
                 conversions=0,linked=0,dropped=0,submitted=12,primitives=4)
        lab.verify_counts(row,2,0,lab.KEEP,reuse=True)
        with self.assertRaises(ValueError):
            lab.verify_counts({**row,'primitives':6},2,0,lab.KEEP,reuse=True)
        with self.assertRaises(ValueError):
            lab.verify_counts(row,2,0,lab.KEEP)

    def test_early_does_not_turn_deferred_work_into_a_saving(self):
        later=dict(visited=2,accepted=2,callbacks=2,indices=12,attempted=12,submitted=12,
                   conversions=1,linked=1,primitives=6,dropped=0)
        lab.verify_counts(later,2,0,lab.EARLY,reuse=True,deferred=1)
        with self.assertRaises(ValueError):
            lab.verify_counts({**later,'conversions':0,'linked':0,'primitives':4},
                              2,0,lab.EARLY,reuse=True,deferred=1)

    def test_independent_witness_counts_rejected_conversion(self):
        row=dict(visited=2,accepted=2,callbacks=2,indices=12,attempted=12,submitted=0,
                 conversions=2,linked=2,primitives=0,dropped=2)
        lab.verify_counts(row,2,2,lab.LOST,edit=True)
        with self.assertRaises(ValueError):
            lab.verify_counts(row,2,2,lab.KEEP,edit=True)

    def test_do_not_conflate_reference_and_input(self):
        row=dict(visited=2,accepted=1,indices=6,attempted=6,callbacks=1,
                 conversions=1,linked=1,dropped=0,submitted=6,primitives=4)
        lab.verify_counts(row,2,1,lab.PLAIN)
        with self.assertRaises(ValueError):
            lab.verify_counts(row,2,1,lab.KEEP)


if __name__=='__main__':
    unittest.main()
