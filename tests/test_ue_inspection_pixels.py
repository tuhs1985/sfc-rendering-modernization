"""Offline checks for the preview's raw-target colour contract."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/ue_wrapper'))
import qualify_inspection as inspection


class InspectionPixels(unittest.TestCase):
    def setUp(self):
        self.raw = np.zeros((128, 192, 3), dtype=np.uint8)
        self.raw[68:120, 12:180] = np.arange(32, 200, dtype=np.uint8)[None, :, None]
        self.raw[78:86, 35:90] = (8, 13, 21)
        self.raw[85:100, 120:170] = (245, 127, 20)

    def test_preserves_rgb_and_excludes_exit_button(self):
        window = self.raw.copy()
        window[8:48, 12:140] = 255
        result = inspection.compare_pixels(self.raw, window)
        self.assertEqual(result['coverage_iou'], 1)
        self.assertEqual(result['rgb_mean_abs'], 0)
        self.assertGreater(result['rgb_pixels'], 8000)

    def test_letterbox_and_pixel_centres(self):
        # An exact 2:1 reduction samples halfway between four source pixels.
        raw = np.tile(self.raw, (2, 2, 1))
        fitted = raw.reshape(128, 2, 192, 2, 3).mean(axis=(1, 3)).round().astype('uint8')
        for y, x in ((0, 37), (15, 0)):
            window = np.pad(fitted, ((y, y), (x, x), (0, 0)))
            self.assertLessEqual(inspection.compare_pixels(raw, window)['rgb_p95_abs'], 0.5)

    def test_slate_snaps_both_edges_of_fractional_fit(self):
        # 192x128 at width 193 gives an ideal height of 128 2/3. The image
        # spans 19 2/3 to 148 1/3, so Slate draws exactly 128 rows.
        rows = np.where(np.arange(128) % 2, 45, 197).astype('uint8')
        source = np.broadcast_to(rows[:, None, None], (128, 192, 3))
        window = np.zeros((168, 193, 3), dtype=np.uint8)
        window[20:148] = rows[:, None, None]
        self.assertLess(inspection.compare_pixels(source, window)['rgb_mean_abs'], .01)

    def test_double_encoding_fails_even_with_identical_silhouette(self):
        raw = np.where(self.raw > 25, self.raw, 0).astype('uint8')
        x = raw / 255.0
        bright = np.rint(255 * np.where(x <= .0031308, x * 12.92, 1.055 * x**(1/2.4) - .055)).astype('uint8')
        self.assertTrue(np.array_equal(raw.max(2) > 25, bright.max(2) > 25))
        with self.assertRaisesRegex(ValueError, 'RGB'):
            inspection.compare_pixels(raw, bright)

    def test_wrong_channel_and_crushed_shadows_fail(self):
        for modified in (self.raw[:, :, ::-1], np.where(self.raw < 65, 0, self.raw)):
            with self.subTest(), self.assertRaises(ValueError):
                inspection.compare_pixels(self.raw, modified)

    def test_missing_or_misplaced_image_fails(self):
        black = np.zeros_like(self.raw)
        for raw, window in ((black, black), (self.raw, black), (self.raw, np.roll(self.raw, 35, axis=0))):
            with self.subTest(), self.assertRaisesRegex(ValueError, 'placement'):
                inspection.compare_pixels(raw, window)


if __name__ == '__main__':
    unittest.main()
