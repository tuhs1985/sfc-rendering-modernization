"""Diagnostic reader must recognize the current centimeter-depth export version."""
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
from qualify_stream import fnv,validate_packet


class StreamPacketTests(unittest.TestCase):
    def packet(self,version):
        raw=bytearray(320);struct.pack_into('<3I',raw,0,0x31584555,version,320)
        struct.pack_into('<Q',raw,312,fnv(raw[:-8]));return raw

    def test_current_export_and_old_or_damaged_receipts(self):
        validate_packet(self.packet(4))
        with self.assertRaises(ValueError):validate_packet(self.packet(3))
        bad=self.packet(4);bad[100]^=1
        with self.assertRaises(ValueError):validate_packet(bad)
