"""Actual original-image reads stay bounded to the opened file, preserving pixels."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for part in ('src/rendering/ue', 'src/runtime', 'src/assets', 'src/transport'):
    sys.path.insert(0, str(ROOT / part))
from source_reader import SourceReader


class ImageReadTests(unittest.TestCase):
    def test_default_retention_accepts_images_past_previous_session_limits(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            Image.new('RGB',(3,2)).save(Path(folder)/'a.bmp')
            reader=SourceReader(NS(retain_assets=False,name='Local\\SFCBridge_'+'a'*32),folder,42)
            try:
                reader.image_bytes=2*1024**3
                reader.asset_bytes=4*1024**3
                reader._image('a.bmp')
                self.assertEqual(reader.image_bytes,2*1024**3+24)
            finally:reader.close()

    def test_session_capacity_is_distinct_from_single_image_capacity(self):
        import dataclasses
        from PIL import Image
        from asset_budget import DEFAULT_BUDGET
        with tempfile.TemporaryDirectory() as folder:
            for name in ('a.bmp','b.bmp'):Image.new('RGB',(3,2)).save(Path(folder)/name)
            budget=dataclasses.replace(DEFAULT_BUDGET,decoded_image_bytes=24,image_session_bytes=40)
            reader=SourceReader(NS(retain_assets=False,name='Local\\SFCBridge_'+'a'*32,
                asset_budget=budget),folder,42)
            try:
                reader._image('a.bmp')
                with self.assertRaisesRegex(ValueError,'Decoded image session budget.*24.*24.*40'):
                    reader._image('b.bmp')
                self.assertEqual(reader.image_bytes,24)
                self.assertNotIn('b.bmp',reader.images)
            finally:reader.close()

    def test_default_budget_keeps_distinct_small_image_workers_parallel(self):
        import concurrent.futures
        import threading
        from PIL import Image
        from source_reader import texture as decode
        with tempfile.TemporaryDirectory() as folder:
            for name in ('a.bmp', 'b.bmp'): Image.new('RGB', (3, 2)).save(Path(folder)/name)
            reader = SourceReader(NS(retain_assets=False, name='Local\\SFCBridge_'+'a'*32), folder, 42)
            gate = threading.Barrier(2)
            def concurrent_decode(*args, **kwargs):
                gate.wait(2)
                return decode(*args, **kwargs)
            def worker(name):
                reader._worker.preparing = True
                try:return reader._image(name)
                finally:reader._worker.preparing = False
            with patch('source_reader.texture', concurrent_decode):
                with concurrent.futures.ThreadPoolExecutor(2) as pool:
                    self.assertEqual(len(list(pool.map(worker, ('a.bmp', 'b.bmp')))), 2)
            self.assertEqual(reader._scratch.used, 0)

    def test_reader_rejects_oversized_header_before_pixel_loading(self):
        import dataclasses
        from PIL import Image
        from asset_budget import DEFAULT_BUDGET
        with tempfile.TemporaryDirectory() as folder:
            Image.new('RGB', (10, 10)).save(Path(folder)/'image.bmp')
            reader = SourceReader(NS(retain_assets=False, name='Local\\SFCBridge_'+'a'*32,
                asset_budget=dataclasses.replace(DEFAULT_BUDGET, decoded_image_bytes=399)), folder, 42)
            with patch('PIL.BmpImagePlugin.BmpImageFile.load', side_effect=AssertionError('loaded')):
                with self.assertRaises(ValueError):reader._image('image.bmp')
            self.assertEqual(reader._scratch.used, 0)

    def test_explicit_budget_preserves_narrow_image_above_4096(self):
        from PIL import Image
        from asset_budget import DEFAULT_BUDGET
        with tempfile.TemporaryDirectory() as folder:
            image = Image.new('RGB', (4097, 1), (12, 34, 56))
            image.save(Path(folder)/'large.bmp')
            reader = SourceReader(NS(retain_assets=False, name='Local\\SFCBridge_'+'a'*32,
                                     asset_budget=DEFAULT_BUDGET), folder, 42)
            result = reader._image('large.bmp')
            self.assertEqual((result.width, result.height), (4097, 1))
            self.assertEqual(result.bgra, image.convert('RGBA').tobytes('raw', 'BGRA'))
            self.assertEqual(reader._scratch.used, 0)

    def test_decoded_bound_checked_before_loading_pixels(self):
        import io
        from PIL import Image
        from scene_bundle import texture
        raw = io.BytesIO(); Image.new('RGB', (10, 10)).save(raw, format='BMP')
        with patch('PIL.BmpImagePlugin.BmpImageFile.load', side_effect=AssertionError('loaded')):
            with self.assertRaises(ValueError): texture(raw.getvalue(), max_decoded_bytes=399)

    def test_failed_decode_releases_scratch_and_retry_works(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'image.bmp'; path.write_bytes(b'bad')
            reader = SourceReader(NS(retain_assets=False, name='Local\\SFCBridge_'+'a'*32), folder, 42)
            with self.assertRaises(OSError): reader._image('image.bmp')
            self.assertEqual(reader._scratch.used, 0)
            Image.new('RGB', (1, 1)).save(path)
            reader._image('image.bmp')
            self.assertEqual(reader._scratch.used, 0)

    def test_retained_budget_does_not_overshoot(self):
        import dataclasses
        import concurrent.futures
        import threading
        from PIL import Image
        from asset_budget import DEFAULT_BUDGET
        with tempfile.TemporaryDirectory() as folder:
            for name in ('a.bmp', 'b.bmp'): Image.new('RGB', (2, 2)).save(Path(folder)/name)
            budget = dataclasses.replace(DEFAULT_BUDGET, decoded_image_bytes=16,
                image_session_bytes=16)
            reader = SourceReader(NS(retain_assets=False, name='Local\\SFCBridge_'+'a'*32,
                                     asset_budget=budget), folder, 42)
            def load(name):
                try: reader._image(name); return True
                except ValueError: return False
            from source_reader import texture as decode
            gate = threading.Barrier(2)
            def concurrent_decode(*args, **kwargs):
                result = decode(*args, **kwargs)
                gate.wait(2)
                return result
            with patch('source_reader.texture', concurrent_decode):
                with concurrent.futures.ThreadPoolExecutor(2) as pool:
                    self.assertEqual(sum(pool.map(load, ('a.bmp', 'b.bmp'))), 1)
            self.assertEqual(reader.image_bytes, 16)

    def test_explicit_encoded_bound_rejects_before_read(self):
        from scene_bundle import resolve_image
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'image.bmp'; path.write_bytes(b'1234')
            self.assertEqual(resolve_image(folder, 'image.bmp', max_encoded_bytes=4), path)
            with self.assertRaises(ValueError):resolve_image(folder, 'image.bmp', max_encoded_bytes=3)

    def exercise(self, declared_size=None):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'original.bmp'
            image = Image.new('RGB', (3, 2))
            image.putdata([(255, 0, 0), (0, 255, 0), (0, 0, 255),
                           (10, 20, 30), (40, 50, 60), (70, 80, 90)])
            image.save(path)
            raw = path.read_bytes(); expected = image.convert('RGBA').tobytes('raw', 'BGRA')
            reader = SourceReader(NS(retain_assets=False, name='Local\\SFCBridge_' + 'a' * 32), folder, 42)
            requests = []; opened = Path.open

            class Stream:
                def __init__(self, stream): self.stream = stream
                def __enter__(self): self.stream.__enter__(); return self
                def __exit__(self, *args): return self.stream.__exit__(*args)
                def __getattr__(self, name): return getattr(self.stream, name)
                def read(self, size=-1): requests.append(size); return self.stream.read(size)

            def open_file(file, *args, **kwargs):
                return Stream(opened(file, *args, **kwargs))

            with patch.object(Path, 'open', open_file):
                if declared_size is None:
                    result = reader._image('original.bmp')
                    self.assertIs(reader._image('original.bmp'), result)
                else:
                    with patch.object(os, 'fstat', return_value=NS(st_size=declared_size(len(raw)))):
                        with self.assertRaises(ValueError):
                            reader._image('original.bmp')
                    self.assertFalse(reader.images)
                    return requests
            self.assertEqual(requests[-1], len(raw) + 1)
            self.assertTrue(all(0 <= size <= len(raw)+1 for size in requests))
            self.assertEqual((result.width, result.height), (3, 2))
            self.assertEqual(result.bgra, expected)
            self.assertEqual(result.original_sha256, hashlib.sha256(raw).hexdigest())
            self.assertEqual(result.decoded_sha256, hashlib.sha256(expected).hexdigest())
            self.assertEqual(reader.image_bytes, len(expected))

    def test_read_matches_actual_image_size_and_preserves_original_pixels(self):
        self.exercise()

    def test_growth_after_opened_size_snapshot_is_rejected(self):
        self.exercise(lambda size: size - 1)

    def test_truncation_after_opened_size_snapshot_is_rejected(self):
        self.exercise(lambda size: size + 1)

    def test_oversized_opened_file_is_rejected_before_allocation(self):
        self.assertEqual(self.exercise(lambda _: 128 * 1024 * 1024 + 1), [])


if __name__ == '__main__':
    unittest.main()
