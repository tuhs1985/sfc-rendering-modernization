import copy
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/transport'))
import source_damage as damage


def bits(value):
    return struct.unpack('<I', struct.pack('<f', value))[0]


def fixture(span=7.5):
    header = [0] * 64
    header[16:20] = [3, 1, 3, 1]
    header[27:30] = [bits(span), bits(0), 1]
    packet = bytearray(256 + 36 + 36)
    struct.pack_into('<3f', packet, 256 + 36 + 8, 1, 0, 0)
    mesh = dict(header=header, points=[(1, 2, 3)] * 3,
                polygons=[(9, 0)], corners=[(i, (0, 0, 1), (.2, .3)) for i in range(3)])
    return mesh, packet


class SourceDamageTests(unittest.TestCase):
    def test_break_projection_uses_qualified_fixed_selection_not_parent_scalar(self):
        mesh,packet=fixture();mesh['source_kind']='break_piece'
        self.assertEqual(damage.projected_uv(mesh,packet),())
        mesh['break_damage']=dict(schema='sfc.break.damage.v1',owner_epoch=0x80000001,family=0,level=2)
        self.assertEqual(damage.projected_uv(mesh,packet),((.875,1.0625),)*3)

    def test_identity_raw_words_family_and_scalar_preserved(self):
        for family in range(3):
            words = [11, 7, 0x80000000, family, 1]
            original = words[:]
            value = damage.state(words, 11, 7)
            self.assertEqual(value, dict(owner_epoch=11, revision=7, scalar_bits=0x80000000,
                                        scalar=-0., family=family, severity=-1,
                                        qualified=1, raw_words=tuple(words)))
            self.assertEqual(words, original)
            words[2] = 0
            self.assertEqual(value['raw_words'][2], 0x80000000)

    def test_native_boundaries_and_repair_in_both_directions(self):
        cases = [(-100., -1), (0., -1), (.12499999, -1), (.125, 0),
                 (.37499997, 0), (.375, 1), (.62499994, 1), (.625, 2), (10., 2)]
        for scalar, expected in cases + list(reversed(cases)):
            self.assertEqual(damage.state((11, 7, bits(scalar), 2, 1), 11, 7)['severity'], expected)

    def test_absent_inactive_malformed_or_wrong_association_is_local(self):
        good = [11, 7, bits(.5), 0, 1]
        invalid = [None, (), good[:-1], good + [0], 'xxxxx']
        for index, bad in [(0, 0), (0, 12), (1, 0), (1, 8), (2, bits(float('nan'))),
                           (2, bits(float('inf'))), (3, 3), (4, 0), (4, 2), (2, -1), (2, 2**32)]:
            row = good[:]
            row[index] = bad
            invalid.append(row)
        invalid.append([11, 7, 'bad', 0, 1])
        for words in invalid:
            self.assertIsNone(damage.state(words, 11, 7), repr(words))
        self.assertIsNone(damage.state(good, 0, 7))
        self.assertIsNone(damage.state(good, 11, 0))
        self.assertEqual(damage.state(good, 11, 7)['severity'], 1)

    def test_polygon_normal_projection_and_opaque_source_unchanged(self):
        mesh, packet = fixture()
        original, raw = copy.deepcopy(mesh), bytes(packet)
        self.assertEqual(damage.projected_uv(mesh, packet), ((.875, 1.0625),) * 3)
        self.assertEqual(mesh, original)
        self.assertEqual(packet, raw)

    def test_strict_native_float_span_7_5(self):
        mesh, packet = fixture(7.5)
        self.assertEqual(damage.projected_uv(mesh, packet)[0], (.875, 1.0625))
        mesh['header'][27] = bits(7.5001)
        uv = damage.projected_uv(mesh, packet)[0]
        self.assertAlmostEqual(uv[0], .55625)
        self.assertAlmostEqual(uv[1], .584375)
        mesh['header'][27] = bits(7.5)
        mesh['header'][28] = bits(-1e-8)
        self.assertEqual(damage.projected_uv(mesh, packet)[0], (.875, 1.0625))

    def test_packet_bounded_mesh_above_legacy_polygon_limit(self):
        mesh, _ = fixture()
        polygons = 10923  # Above both old 8192-polygon and 32768-corner limits.
        mesh['header'][17:19] = [polygons, polygons * 3]
        mesh['polygons'] = [(9, i * 3) for i in range(polygons)]
        mesh['corners'] *= polygons
        offset = 256 + len(mesh['points']) * 12
        packet = bytearray(offset + polygons * 36)
        for i in range(polygons):
            struct.pack_into('<3f', packet, offset + i * 36 + 8, 1, 0, 0)
        self.assertEqual(damage.projected_uv(mesh, packet), ((.875, 1.0625),) * (polygons * 3))
        self.assertEqual(damage.projected_uv(mesh, packet[:-1]), ())

    def test_optional_bad_mapping_does_not_escape_or_change_mesh(self):
        base, packet = fixture()
        broken = [None, {}, dict(base, source_kind='break_piece')]
        for field, value in [('header', []), ('points', []), ('corners', []),
                             ('corners', [(99, (), ())] * 3), ('polygons', [(9, 1)]),
                             ('polygons', [(9, 0), (9, 0)]), ('points', [(float('nan'), 0, 0)] * 3)]:
            broken.append(dict(base, **{field: value}))
        for index, value in [(27, bits(float('inf'))), (29, 0), (29, 2), (16, 4), (17, 2), (18, 2)]:
            mesh = copy.deepcopy(base)
            mesh['header'][index] = value
            broken.append(mesh)
        for mesh in broken:
            before = copy.deepcopy(mesh)
            self.assertEqual(damage.projected_uv(mesh, packet), ())
            self.assertEqual(mesh, before)
        self.assertEqual(damage.projected_uv(base, packet[:-1]), ())
        self.assertEqual(damage.projected_uv(base, None), ())
        self.assertEqual(damage.projected_uv(base, b''), ())
        for normal, expected in [((0, -1, 0), (.6875, 1.0625)),
                                 ((0, 0, 1), (.6875, .875)),
                                 ((1, 1, 0), (.6875, .875))]:
            oriented = bytearray(packet)
            struct.pack_into('<3f', oriented, 256 + 36 + 8, *normal)
            self.assertEqual(damage.projected_uv(base, oriented), (expected,) * 3)
        bad_packet = bytearray(packet)
        struct.pack_into('<f', bad_packet, 256 + 36 + 8, float('nan'))
        self.assertEqual(damage.projected_uv(base, bad_packet), ())
        self.assertEqual(len(damage.projected_uv(base, packet)), 3)


if __name__ == '__main__':
    unittest.main()
