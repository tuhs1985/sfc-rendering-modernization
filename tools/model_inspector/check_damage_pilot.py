"""Check local Pilot 02 and scuff fixtures without launching the viewer or UE."""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from artwork import load, transform

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ue_wrapper"))
from damage_cards import read_pack


def check_orientations(maps):
    alpha = np.asarray(maps["color"])[:, :, 3]
    for channel in ("height", "normal", "roughness", "illumination"):
        np.testing.assert_array_equal(np.asarray(maps[channel])[:, :, 3], alpha)
    for turn in range(4):
        for mirror in (False, True):
            height = transform(maps["height"], turn, mirror)
            normal = transform(maps["normal"], turn, mirror, normal=True)
            dy, dx = np.gradient(np.asarray(height, dtype=float)[:, :, 0])
            normals = np.asarray(normal, dtype=float)[:, :, :2] / 127.5 - 1
            # Flat scuffs have no slope. Non-flat maps must face down-gradient.
            if np.any(dx) or np.any(dy):
                assert np.sum(dx * normals[:, :, 0] + dy * normals[:, :, 1]) < 0


def check_pilot(root):
    manifest = root / "pack.json"
    cards = read_pack(manifest, (0, 1))
    assert list(cards) == ["rupture-a", "phaser-a", "photon-a"]
    for index, tier in enumerate(("light", "medium", "heavy")):
        def sheet(channel):
            with Image.open(root / f"{tier}-{channel}.png") as image:
                assert image.size == (1024, 1024)
                return np.array(image)

        color = sheet("color")
        emission = sheet("emissive")
        height = sheet("height").astype(float)
        normal = sheet("normal-dx").astype(float)
        roughness = sheet("roughness")
        alpha = color[:, :, 3]
        blank = alpha == 0
        assert not emission[blank].any()
        assert np.all(height[blank] == 32768) and np.all(roughness[blank] == 128)
        assert not alpha[768:].any() and not alpha[:, 256:].any()
        brightness = color[:, :, :3].max(axis=2)
        assert np.any((alpha == 255) & (brightness == 0))
        assert np.any((brightness < 50) & (emission[:, :, 0] > 180))
        assert np.any((brightness > 85) & (emission[:, :, 0] == 0))

        for row, card in enumerate(cards.values()):
            cell = np.s_[256 * row:256 * (row + 1), :256]
            mask = alpha[cell]
            assert not mask[:8].any() and not mask[-8:].any()
            assert not mask[:, :8].any() and not mask[:, -8:].any()
            # The pilot builder uses gain 5 for both DirectX tangent axes.
            dy, dx = np.gradient(height[cell] / 65535)
            xyz = np.stack([-5 * dx, -5 * dy, np.ones_like(dx)], axis=-1)
            xyz /= np.linalg.norm(xyz, axis=-1, keepdims=True)
            np.testing.assert_allclose(normal[cell] / 127.5 - 1, xyz, atol=.0041)
            channels = np.dstack((color[cell][:, :, :3], np.full(mask.shape, 255),
                                  emission[cell], roughness[cell]))
            expected = channels / 255 * (mask[:, :, None] / 255)
            np.testing.assert_allclose(card.tiers[index], expected, atol=1e-6)
            chain = card.pyramids[index]
            assert len(chain) == 9
            np.testing.assert_allclose(chain[-1][0, 0], expected.mean(axis=(0, 1)), atol=1e-5)
            for lod in (0, 2, 3, 4.5, 8):
                samples = card.sample(np.array([[0., 0.], [100., 100.]]), index, lod)
                assert np.isfinite(samples).all() and not samples[1].any()

    for card in cards.values():
        for channel in (3, 4):
            assert np.all(np.diff([t[:, :, channel].sum() for t in card.tiers]) > 0)
    for card in load(manifest):
        for maps in card["levels"]:
            check_orientations(maps)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run with Python assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path, help="Pilot-02 directory")
    parser.add_argument("scuffs", type=Path, help="Scuffs-A-01 directory")
    args = parser.parse_args()
    check_pilot(args.pilot)
    scuffs = load(args.scuffs / "index.json")
    assert len(scuffs) == 16
    for card in scuffs:
        assert len(card["levels"]) == 1
        maps = card["levels"][0]
        assert not np.asarray(maps["illumination"])[:, :, :3].any()
        check_orientations(maps)
    print("PASS: nine pilot stages and sixteen static scuffs")
