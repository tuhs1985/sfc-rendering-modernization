import random
import sys
from pathlib import Path
import unittest
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import source_delta as codec
import source_budget as budget
import stage_source_load as trial
from source_records import ROW,packet


class Delta(unittest.TestCase):
    def test_boundary_bits_repetition_and_wraps(self):
        rng=random.Random(3103)
        rows=[packet(1,1),packet(1,2,0xffffffff),packet(2,2,0),packet(3,31,*[1<<31]*8)]
        rows.extend((j+4,rng.randrange(1,32),*(rng.getrandbits(32) for _ in range(8)))
                    for j in range(4096))
        original=b''.join(ROW.pack(*row) for row in rows)
        encoded=codec.encode([original[:240],original[240:]])
        self.assertEqual(codec.decode(encoded),original)
        self.assertEqual(codec.encode([original]),encoded)
        self.assertEqual(codec.decode(codec.encode([original]*3)),original*3)

    def test_incomplete_padding_and_bad_fields(self):
        small=ROW.pack(*packet(1,1,0xf))
        good=codec.encode([small])
        for data in (bytes(40),good+b'1',good+bytes(40),good[:-1],good[:-1]+b'1',
                     b'\x01\x40'+bytes(38),b'\x20'+bytes(39),b'\x21\x00\x00'+bytes(37),
                     b'\x21\x00\x82\x00'+bytes(36),b'\x21\x00'+b'\xff'*5+bytes(33),
                     b'\x21\x00\x02'+b'\x01\x00'*18+b'\x21'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                codec.decode(data)
        for data in (b'',small[:-1],ROW.pack(*packet(1,0)),ROW.pack(*packet(1,32))):
            with self.assertRaises(ValueError):
                codec.encode([data])

    def test_physical_archive_rejects_partial_extra_and_overlong_input(self):
        data=ROW.pack(*packet(1,1,1,2,3))
        packed=trial.pack(data)
        self.assertEqual(trial.expand(packed,40),data)
        for blob in (packed[:-1],packed+packed,zlib.compress(data*10)):
            with self.assertRaises(ValueError):
                trial.expand(blob,40)

    def test_budget_keeps_all_indices(self):
        for each in (True,False):
            rows=budget.model([[6,213,216],[3],[],[12]],213,each=each)
            self.assertEqual((450,6),(rows['indices'],rows['source_draws']))
            self.assertTrue(rows['roundtrip'])
            self.assertTrue(rows['compact_fits'])
            self.assertFalse(rows['live_estimate'])
        with self.assertRaises(ValueError):
            budget.model([[4]],72)
