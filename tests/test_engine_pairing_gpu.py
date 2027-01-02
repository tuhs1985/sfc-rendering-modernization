"""Offline reference for the marked, finished native image, independent of C++ source."""
import sys
from pathlib import Path
import unittest
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/pairing'))
import proof


class MarkerProof(unittest.TestCase):
    def test_black_levels_red_green_blue_cursor_aspect_and_alternation(self):
        first = proof.reference(640, 360, 0)
        second = proof.reference(640, 360, 1)
        self.assertEqual(len(first), 640*360*4)
        self.assertNotEqual(first, second)
        self.assertEqual(first[:16], bytes.fromhex('000000ff 010101ff 020202ff 030303ff'))
        with tempfile.TemporaryDirectory() as td:
            stamp = Path(td)/'proof.bgra'
            stamp.write_bytes(first)
            self.assertEqual(proof.verify(stamp, 640, 360, 0)['wrong_pixels'], 0)
            with self.assertRaisesRegex(ValueError, 'pixels'):
                proof.verify(stamp, 640, 360, 1)
            with self.assertRaisesRegex(ValueError, 'pixels'):
                proof.verify(stamp, 360, 640, 0)
            stamp.write_bytes(first[:-4])
            with self.assertRaisesRegex(ValueError, 'extent'):
                proof.verify(stamp, 640, 360, 0)

    def test_refuse_unbound_or_self_pair(self):
        for producer, consumer in [(0, 20), (3, 3), (100, 0)]:
            with self.assertRaises(ValueError):
                proof.header('01'*16, producer, consumer, 10_000_000)
        self.assertEqual(len(proof.header('01'*16, 106, 509, 10_000_000)), 48)
