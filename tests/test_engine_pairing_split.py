"""5.1. A look-alike ending is insufficient to identify the native foreground."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))


class Ending(unittest.TestCase):
    def example(self):
        from layer_tail import Event
        return [
            Event('draw', 1, (1,), 2),
            Event('draw', 1, (1,), 2),
            Event('resolve', 1, (3,), reads=(1,)),
            Event('draw', 1, (4, 5), reads=(3,)),
            Event('copy', 1, (6,), reads=(4,)),
            Event('copy', 1, (4,), reads=(6,)),
            Event('draw', 1, (1,), reads=(4, 5, 8, 9)),
            Event('resolve', 1, (7,), reads=(1,)),
        ]

    def test_ordered_path_is_metadata_only(self):
        from layer_tail import ending
        rows = self.example()
        self.assertEqual(ending(rows, 7), 'same scene')
        self.assertEqual(ending([rows[0]._replace(writes=(11,)), *rows[1:]], 7), 'other scene targets')
        self.assertEqual(ending(rows, 10), 'different output')
        self.assertNotEqual(ending(rows[:2] + rows[3:], 7), 'same scene')

    def test_same_draw_counts_do_not_prove_the_resource_chain(self):
        from layer_tail import ending
        for i, change in [
                (3, dict(reads=(10,))), (3, dict(writes=(4, 4))),
                (4, dict(reads=(5,))), (4, dict(writes=(1,))),
                (5, dict(reads=(16,))), (6, dict(reads=(4, 4, 8, 9))),
                (6, dict(depth=2)), (6, dict(writes=(0, 1))),
                (6, dict(context=3)), (7, dict(reads=(3,)))]:
            with self.subTest(i=i,change=change):
                rows=self.example()
                rows[i]=rows[i]._replace(**change)
                self.assertNotEqual(ending(rows, 7), 'same scene')
