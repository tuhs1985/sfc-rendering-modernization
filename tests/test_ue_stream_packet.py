"""Strict current-version packet validation in the standalone readback tool."""
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper'))
import qualify_stream as stream

class StreamPacketTests(unittest.TestCase):
    def packet(self,version):
        raw=bytearray(320);struct.pack_into('<3I',raw,0,0x31584555,version,320)
        struct.pack_into('<Q',raw,312,stream.fnv(raw[:312]));return bytes(raw)
    def test_current_export_packet_and_old_version_rejection(self):
        stream.validate_packet(self.packet(3))
        with self.assertRaises(ValueError):stream.validate_packet(self.packet(2))
    def test_changed_pixels_receipt_identity_cannot_hide_bad_packet(self):
        raw=bytearray(self.packet(3));raw[72]^=1
        with self.assertRaises(ValueError):stream.validate_packet(bytes(raw))
        with self.assertRaises(ValueError):stream.validate_packet(self.packet(3)[:-1])

if __name__=='__main__':unittest.main()
