"""Independent oracle for recovered 8-bit OP antialiased writers."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import stage_source_ink as ink


class Text(unittest.TestCase):
    def test_refuse_other_revisions(self):
        with self.assertRaises(ValueError):
            ink.extract(b'incorrect version')

    def test_all_coverages_and_both_channel_widths(self):
        table=ink.reference()
        self.assertEqual(len(table),24576)
        self.assertEqual(table[31*256+128],16)
        self.assertEqual(table[8192+63*256+128],32)
        self.assertEqual(table[8192+63*256+255],63)
        ink.check_tables(table)
        for i in (0,257,8191,8192,24575):
            bad=bytearray(table)
            bad[i]^=1
            with self.assertRaises(ValueError):
                ink.check_tables(bad)

    def test_unconnected_fixture_rejected(self):
        sources=ink.sources()
        self.assertIn('recovered_ink::draw(',sources['ink_writer.h'])
        self.assertNotIn('sfc_cpu::tint(',sources['ink_writer.h'])
        self.assertIn('recovered_ink::controls();',sources['hardware.cpp'])
