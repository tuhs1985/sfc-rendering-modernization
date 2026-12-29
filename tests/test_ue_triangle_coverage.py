"""The optional edge pass is independent of prepared material data and saved settings."""
import struct
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
import uuid
import zlib

ROOT = Path(__file__).resolve().parents[1]
for folder in ('src/transport', 'src/rendering/ue'):
    sys.path.insert(0, str(ROOT / folder))
import appearance_profile as ap


class ProfileTests(unittest.TestCase):
    def test_independent_and_missing(self):
        original = ap.defaults()
        original['values'].pop('quality_aa', None)
        self.assertEqual(ap.validate(original)['values']['quality_aa'], 'Off')
        self.assertNotIn('quality_aa', original['values'])
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for scale in ('100%', '125%', '150%', '200%'):
                original['values']['quality_scale'] = scale
                for mode in ('Off', 'Triangle coverage'):
                    original['values']['quality_aa'] = mode
                    source = folder / 'original.json'
                    ap.save_atomic(source, original)
                    before = source.read_bytes()
                    env = {'SFC_UE_APPEARANCE_PROFILE': str(source)}
                    snap = ap.load(ap.snapshot_from_environment(env, folder))
                    self.assertEqual(snap, original)
                    self.assertEqual(ap.spatial_scale(snap), scale[:-1])
                    self.assertEqual(ap.triangle_coverage(snap), mode != 'Off')
                    self.assertEqual(source.read_bytes(), before)
            original['values']['quality_aa'] = 'SMAA'
            with self.assertRaises(ValueError):
                ap.validate(original)
        self.assertFalse(ap.triangle_coverage(None))


class GeometryTests(unittest.TestCase):
    def setUp(self):
        import triangle_geometry as tri
        self.tri = tri
        self.session = 'Local\\SFCBridge_' + uuid.uuid4().hex
        self.content = uuid.uuid4().hex * 2
        self.asset = SimpleNamespace(
            positions=[(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)],
            corners=[(x, 0, 0, 0) for x in (0, 2, 1, 2, 1, 3)],
            groups=[(2,), (1,)], polygons=[(1, 0), (2, 3)])

    def test_indexed_groups_and_missing(self):
        self.assertEqual(struct.unpack_from('<6I', self.tri.encode(self.asset)[2], 48),
                         (2, 1, 3, 0, 2, 1))
        self.asset.indices_by_group = ((1, (0, 1, 2)), (2, (5, 4, 3)))
        self.assertEqual(struct.unpack_from('<6I', self.tri.encode(self.asset)[2], 48),
                         (3, 1, 2, 0, 2, 1))
        self.asset.corners[2] = (11,)
        with self.assertRaises(ValueError):
            self.tri.encode(self.asset)

    def test_current_user_mapping_and_retirement(self):
        pool = self.tri.GeometryPool(self.session, 123)
        self.addCleanup(pool.close)
        self.assertTrue(pool.submit(self.content, self.asset))
        self.assertFalse(pool.submit(self.content, self.asset))
        pool.drain()
        self.assertEqual(pool.ready, 1)
        name = self.tri.mapping_name(self.session, 123, self.content)
        size = 80 + 48 + 24
        reader = self.tri.GeometryMap(name, size)
        try:
            self.assertEqual(reader.validate(), 1)
            pid, nv, ni, crc, digest = struct.unpack('<4I32s', reader.read(32, 48))
            self.assertEqual((pid, nv, ni, digest.hex()), (123, 4, 6, self.content))
            self.assertEqual(zlib.crc32(reader.read(80, size - 80)), crc)
            self.assertFalse(reader.writable)
            with self.assertRaises(OSError):
                self.tri.GeometryMap(self.tri.mapping_name(self.session, 124, self.content), size)
        finally:
            reader.close()
        pool.close()
        with self.assertRaises(OSError):
            self.tri.GeometryMap(name, size)

    def test_bad_optional_geometry_does_not_raise_on_render_path(self):
        self.asset.positions = []
        pool = self.tri.GeometryPool(self.session, 123)
        self.addCleanup(pool.close)
        pool.submit(self.content, self.asset)
        pool.drain()
        self.assertEqual((pool.ready, pool.failed), (0, 1))


if __name__ == '__main__':
    unittest.main()
