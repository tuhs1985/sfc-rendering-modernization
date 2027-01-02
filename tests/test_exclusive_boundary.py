"""Projection failure cases require no game or local recordings."""
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import review_boundary as review


def draw(length):
    return SimpleNamespace(op=2, f=length, d=2, e=0)


class Boundary(unittest.TestCase):
    def test_chunk_boundary(self):
        budget = review.Projection([])
        budget.add(1, [draw(213), draw(216)])
        result = budget.finish()
        self.assertEqual(result['draws'], 3)
        self.assertEqual(result['rows'], 3+9*3)
        self.assertIsNone(result['exceeded'])
        self.assertEqual(result['bytes_through_stop'] % 40, 0)

    def test_logical_limit_cannot_be_hidden_by_compression(self):
        budget = review.Projection([])
        with patch.object(review.delta, 'MAX_ROWS', 12):
            budget.add(1, [draw(3)])
            budget.add(2, [draw(3)])
        self.assertEqual(budget.finish()['exceeded'], 2)

    def test_physical_limit_preserves_terminator(self):
        budget = review.Projection([])
        with patch.object(review.delta, 'MAX_BYTES', 40):
            budget.add(1, [draw(3)])
        self.assertEqual(budget.finish()['exceeded'], 1)

    def test_invalid_topology_or_hash(self):
        for n in (0, 4, 65538):
            with self.assertRaises(ValueError):
                review.Projection([]).add(1, [draw(n)])
        with self.assertRaises(ValueError):
            review.checked(b'changed', {'sha256': 'wrong'})
