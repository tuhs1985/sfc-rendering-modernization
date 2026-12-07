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
            self.assertEqual(requests, [len(raw) + 1])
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
