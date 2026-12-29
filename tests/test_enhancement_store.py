"""Exercise the real selection file, including interruption and stale inputs."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ('src/rendering/ue', 'src/assets', 'src/transport')]
import enhancement_store as store

MODEL = 'assets/models/ship/ship.mod'
IMAGE = 'assets/models/ship/hull.bmp'
BRK = 'assets/models/ship/ship_brk.mod'


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='Ship été ')
        self.addCleanup(self.temp.cleanup)
        self.game = Path(self.temp.name)
        self.wrapper = self.game / 'SFCUE'
        self.wrapper.mkdir()
        self.library = store.Library(self.wrapper)
        (self.game / MODEL).parent.mkdir(parents=True)
        for name in (MODEL, IMAGE, BRK):
            (self.game / name).write_bytes(name.encode())

    def recipe(self, name=MODEL, kind='mesh', **extra):
        return store.recipe(kind, name, store.digest((self.game/name).read_bytes()), **extra)

    def build(self, recipes, value=b'initial', mods=()):
        with self.library.build(mods) as b:
            for r in recipes:
                b.put(r, value)
            return b.publish()

    def test_dependency_scope_and_alias(self):
        hull = self.recipe()
        other = self.recipe(lod=1)
        base = self.recipe(IMAGE, 'image')
        a = self.recipe(IMAGE, 'roughness', options={'gamma': 1})
        b = self.recipe(IMAGE, 'roughness', options={'gamma': 2})
        brk = self.recipe(BRK, 'piece', part='0', inputs={'parent': hull['source']})
        self.assertEqual(hull, store.recipe('mesh', MODEL.upper().replace('/', '\\'), hull['source']))
        self.build([hull, base, a, brk])
        s = self.library.open()
        for r in [hull, base, a, brk]:
            self.assertEqual(b'initial', s.get(r)[0])
        self.assertIsNone(s.get(other))
        self.assertIsNone(s.get(b))
        self.assertIsNone(s.get(dict(hull, producer='different')))
        self.assertIsNone(s.get(dict(brk, inputs={'parent': 'b'*64})))
        (self.game/IMAGE).write_bytes(b'X'*len(IMAGE))
        self.assertIsNone(s.get(self.recipe(IMAGE, 'image')))
        self.assertEqual(b'initial', s.get(hull)[0])
        (self.game/BRK).unlink()
        self.assertIsNone(s.match_file(self.game, brk))
        self.assertEqual(b'initial', s.match_file(self.game, hull)[0])

    def test_atomic_switch_cancel_reuse_rollback_and_pinned_reader(self):
        first = self.recipe()
        old = self.build([first])
        pinned = self.library.open()
        second = self.recipe(lod=1)
        with self.assertRaises(InterruptedError), self.library.build([]) as b:
            b.put(second, b'other')
            b.publish(cancelled=lambda: True)
        self.assertEqual(old, self.library.open().key)
        with self.library.build([]) as b:
            self.assertTrue(b.reuse(first))
            self.assertTrue(b.reuse(second))
            new = b.publish()
        self.assertNotEqual(old, new)
        self.assertEqual(b'other', self.library.open().get(second)[0])
        self.assertIsNone(pinned.get(second))
        self.assertEqual(old, self.library.rollback())
        self.assertIsNone(self.library.open().get(second))
        self.assertEqual(new, self.library.rollback())
        with self.library.build([]) as b:
            self.assertTrue(b.reuse(second))
            self.assertTrue(b.reuse(first))
            self.assertEqual(new, b.publish())
        self.assertEqual(old, self.library.rollback())

    def test_real_replacement_failure_does_not_change_marker(self):
        old = self.build([self.recipe()])
        replace = store.os.replace
        def fail(src, dst):
            if Path(dst) == self.library.marker:
                raise PermissionError('locked')
            return replace(src, dst)
        with patch.object(store.os, 'replace', fail), self.assertRaises(PermissionError):
            self.build([self.recipe(lod=1)])
        self.assertEqual(old, self.library.open().key)
        self.assertEqual([], list(self.library.root.rglob('*.pending')))

    def test_corruption_is_local_and_failed_rollback_is_safe(self):
        first, second = self.recipe(), self.recipe(lod=1)
        self.build([first])
        with self.library.build([]) as b:
            b.put(second, b'new')
            key = b.publish()
        self.library.blob(store.digest(b'initial')).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.library.rollback()
        self.assertEqual(key, self.library.open().key)
        self.assertEqual(b'new', self.library.open().get(second)[0])
        with self.library.build([]) as b:
            self.assertFalse(b.reuse(first))
            b.put(first, b'initial')
            self.assertTrue(b.reuse(second))
            b.publish()
        self.library.blob(store.digest(b'initial')).unlink()
        self.assertIsNone(self.library.open().get(first))
        self.assertEqual(b'new', self.library.open().get(second)[0])

    def test_new_objects_verified_before_publish_no_parallel_writers(self):
        old = self.build([self.recipe()])
        with self.library.build([]) as b:
            with self.assertRaises(OSError), self.library.build([]):
                self.fail('second writer')
            b.put(self.recipe(lod=1), b'new')
            self.library.blob(store.digest(b'new')).write_bytes(b'bad')
            with self.assertRaises(ValueError):
                b.publish()
        self.assertEqual(old, self.library.open().key)

    def test_refuse_unsafe_paths_before_io(self):
        for candidate in ('../foo', '//server/share', '\\root', 'Z:m', 'a/b.', 'a/b ',
                          'aux.txt', 'a/COM1.foo', 'one:stream', 'a//b', 'a/./b', 'a\x00b'):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                store.relative(candidate)
        for name in ('outside.mod', 'assets/../bad.mod', 'assets/models/con.mod'):
            with self.assertRaises(ValueError):
                store.recipe('mesh', name, '0'*64)
        for order in (['a','A'], ['../pack'], ['c:'], ['mod/evil'], ['NUL']):
            with self.assertRaises(ValueError), self.library.build(order):
                self.fail('invalid mod')
        with self.assertRaises(ValueError):
            store.Library(self.game)
        self.assertFalse((self.game/'data').exists())
        self.assertFalse(self.library.marker.exists())

    def test_move_wrapper_and_reject_missing_or_corrupt_index(self):
        r = self.recipe()
        key = self.build([r])
        path = self.game/'Another folder'
        self.wrapper.rename(path)
        moved = store.Library(path)
        self.assertEqual(b'initial', moved.open().get(r)[0])
        raw = moved.manifest(key).read_bytes()
        self.assertNotIn(str(self.game).encode(),raw)
        moved.manifest(key).write_bytes(raw+b' ')
        self.assertIsNone(moved.open())
        moved.marker.write_text('{"active":"../outside"}')
        self.assertIsNone(moved.open())

    def test_empty_selection_no_implicit_folder_or_partial_publication(self):
        self.assertIsNone(self.library.open())
        self.assertFalse(self.library.root.exists())
        with self.library.build([]) as b, self.assertRaises(ValueError):
            b.publish()
        self.assertIsNone(self.library.open())

    def test_single_switch_pins_damage_and_supports_legacy_rollback(self):
        directory = self.wrapper/'data/curved-layouts/v2-library'
        directory.mkdir(parents=True)
        old = b'{ "schema":"sfc.ue.damage-selection.v2", "name":"Legacy" }'
        marker = directory/'selected.json'
        marker.write_bytes(old)
        self.assertIsNone(self.library.open())
        damage = dict(schema='sfc.ue.damage-selection.v2', name='New')
        with self.library.build() as b:
            b.put(self.recipe(), b'geometry')
            key = b.publish(damage=damage)
        state = store.document(marker.read_bytes())
        self.assertEqual(key,state.pop('enhancements')['active'])
        self.assertEqual(damage,state)
        self.assertEqual(damage,self.library.open().damage)
        self.library.rollback()
        self.assertEqual(old,marker.read_bytes())
        self.assertIsNone(self.library.open())

    def test_rollback_revalidates_external_atlas_before_switch(self):
        with self.library.build() as b:
            b.put(self.recipe(), b'geometry')
            raw=b'previous atlas'
            path=self.library.marker.parent/(store.digest(raw)+'.atlas')
            path.write_bytes(raw)
            b.attach(path)
            b.publish()
        active=self.build([self.recipe(lod=1)])
        path.write_bytes(b'wrong')
        with self.assertRaises(ValueError):
            self.library.rollback()
        self.assertEqual(active,self.library.open().key)

    def test_do_not_stage_below_redirected_directory(self):
        dst=self.game/'original'
        dst.mkdir()
        try:
            (self.wrapper/'data').symlink_to(dst,target_is_directory=True)
        except OSError:
            self.skipTest('No symbolic link permission')
        with self.assertRaises(ValueError):
            self.build([self.recipe()])
        self.assertFalse(list(dst.iterdir()))
