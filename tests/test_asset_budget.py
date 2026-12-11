import dataclasses
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/assets'))
from asset_budget import AssetBudget, DEFAULT_BUDGET, ScratchBudget, load_budget


class BudgetTests(unittest.TestCase):
    def test_retained_caches_grow_without_a_default_ceiling(self):
        self.assertEqual(DEFAULT_BUDGET.image_session_bytes, 0)
        self.assertEqual(DEFAULT_BUDGET.source_session_bytes, 0)
        dataclasses.replace(DEFAULT_BUDGET, image_session_bytes=0, source_session_bytes=0)

    def test_defaults_and_immutable(self):
        self.assertIs(load_budget(), DEFAULT_BUDGET)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            DEFAULT_BUDGET.mesh_bytes = 1

    def test_invalid_contract(self):
        for changes in ({'mesh_bytes': True}, {'mesh_bytes': 1},
                        {'encoded_image_bytes': 2**31}, {'definition_bytes': 0},
                        {'source_session_bytes': 2**32 + 1},
                        {'source_session_bytes': 32*1024**2, 'image_session_bytes': 16*1024**2,
                         'decoded_image_bytes': 16*1024**2},
                        {'decoded_image_bytes': 129*1024**2}, {'preparation_bytes': 1}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                dataclasses.replace(DEFAULT_BUDGET, **changes)

    def test_bounded_exact_toml(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'budget.toml'
            text = '[assets]\n' + ''.join(f'{f.name} = {getattr(DEFAULT_BUDGET,f.name)}\n'
                for f in dataclasses.fields(AssetBudget))
            path.write_text(text)
            self.assertEqual(load_budget(path), DEFAULT_BUDGET)
            for bad in (text+'extra=1\n', text.replace('mesh_bytes', 'other'),
                        text+'\n[other]\nx=1', ' '*16385):
                path.write_text(bad)
                with self.assertRaises(ValueError): load_budget(path)

    def test_reservation_release_and_close_wakes_waiter(self):
        scratch = ScratchBudget(10)
        entered = threading.Event(); cancelled = threading.Event()
        def waiter():
            entered.set()
            try:
                with scratch.reserve(1, wait=True): self.fail('closed reservation admitted')
            except ValueError: cancelled.set()
        with scratch.reserve(10):
            with self.assertRaises(ValueError):
                with scratch.reserve(1): pass
            thread = threading.Thread(target=waiter); thread.start()
            self.assertTrue(entered.wait(1))
            scratch.close(); thread.join(1)
            self.assertTrue(cancelled.is_set())
        self.assertEqual(scratch.used, 0)

    def test_exception_releases_reservation(self):
        scratch = ScratchBudget(10)
        with self.assertRaises(RuntimeError):
            with scratch.reserve(10): raise RuntimeError('decode')
        with scratch.reserve(10): self.assertEqual(scratch.used, 10)
        self.assertEqual(scratch.used, 0)

    def test_contended_worker_resumes_after_release(self):
        scratch = ScratchBudget(10)
        started = threading.Event(); admitted = threading.Event()
        def worker():
            started.set()
            with scratch.reserve(10, wait=True):
                self.assertLessEqual(scratch.used, scratch.limit)
                admitted.set()
        with scratch.reserve(10):
            thread = threading.Thread(target=worker); thread.start()
            self.assertTrue(started.wait(1))
            self.assertFalse(admitted.is_set())
            self.assertEqual(scratch.used, 10)
        thread.join(1)
        self.assertTrue(admitted.is_set())
        self.assertEqual(scratch.used, 0)
