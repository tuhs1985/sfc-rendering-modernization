"""Require both the actual device counters and independent sample comparisons."""
import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import hardware_operations as h


class Hardware(unittest.TestCase):
    def test_unchanged_pixels_cannot_certify_an_exclusive_interval(self):
        self.assertEqual([],h.divergences(24,24,32,12,12,True))
        self.assertEqual(['driver'],h.divergences(24,24,38,14,14,True))
        self.assertEqual(['source'],h.divergences(24,30,38,14,14,True))
        self.assertEqual(['samples'],h.divergences(24,24,32,12,12,False))
        self.assertEqual(['driver'],h.divergences(24,24,32,12,14,True))
        self.assertEqual(['driver'],h.divergences(24,24,32,14,12,True))
        self.assertEqual(['driver'],h.divergences(24,24,33,12,12,True))
        with self.assertRaises(ValueError):
            h.divergences(24,25,32,12,12,True)

    def test_bounded_binary_and_layout(self):
        for data in [b'',b'SFCBHAL1',b'X'*h.EXTENT]:
            with self.assertRaises(ValueError):
                h.results(data)
        text=b'\0'*h.EXTENT
        import zlib
        packed=zlib.compress(text)
        self.assertEqual(text,h.unpack_results(packed))
        for bad in [packed+packed,packed[:-3],zlib.compress(text+b'x')]:
            with self.assertRaises(ValueError):
                h.unpack_results(bad)


if __name__=='__main__':
    unittest.main()
