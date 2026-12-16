"""Check local pilot and scuff fixtures without launching the viewer or UE."""
import argparse
import json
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


def check_projection(base, source, height, normal, alpha):
    """Reconstruct a 4x supersampled projection, including optional skin attenuation."""
    def raw(key, channels=4):
        data = np.fromfile(base / source[key], '<f4').reshape(256, 4, 256, 4, channels)
        assert np.isfinite(data).all()
        return data.astype(float)

    def weight(key):
        if key not in source:
            return 1.
        values = raw(key, 1)
        assert values.min() >= 0 and values.max() <= 1
        return values

    vectors = raw("normal")[..., :3] * 2 - 1
    if source.get("flip_backfaces"):
        vectors[vectors[..., 2] < 0] *= -1
    assert vectors[..., 2].min() >= 0
    relief = weight("normal_weight")
    vectors *= relief
    vectors[..., 2:3] += 1 - relief
    xyz = vectors.mean((1, 3))
    xyz /= np.linalg.norm(xyz, axis=-1, keepdims=True)
    surface = raw("surface")
    assert np.all(surface[..., 2] > 0)
    depth = (surface[..., :1] - .5) * weight("height_weight")
    expected = 32768 + source["gain"] * depth.mean((1, 3))[..., 0]
    live = alpha > 0
    np.testing.assert_allclose(height[live], expected[live], atol=.55, rtol=0)
    np.testing.assert_allclose(normal[live] / 127.5 - 1, xyz[live], atol=.0041, rtol=0)
    assert np.all(normal[~live] == [128, 128, 255])

    # Use full depth precision. Ignore flats, discontinuities and translucent soot.
    image = Image.fromarray(np.dstack((normal, alpha)).astype(np.uint8))
    for mirror in (False, True):
        for turn in range(4):
            def orient(array):
                return np.rot90(np.fliplr(array) if mirror else array, -turn)

            result = np.asarray(transform(image, turn, mirror, normal=True))
            np.testing.assert_array_equal(result[..., 3], orient(alpha))
            n = result[..., :3] / 127.5 - 1
            reference = orient(xyz).copy()
            if mirror:
                reference[..., 0] *= -1
            x, y, z = reference.transpose(2, 0, 1)
            rotated = np.stack(((x, y), (-y, x), (-x, -y), (y, -x))[turn] + (z,), axis=-1)
            mask = orient(live)
            np.testing.assert_allclose(n[mask], rotated[mask], atol=.0041, rtol=0)
            h = orient(height)
            dy, dx = np.gradient(h)
            for axis, grad in enumerate((dx, dy)):
                component = n[..., axis]
                valid = ((abs(grad) > 110) & (abs(grad) < 1900) & (h > 24000)
                         & (orient(alpha) > 230) & (abs(component) > .07))
                assert valid.sum() > 40
                assert np.mean(grad[valid] * component[valid] < 0) > .78


def check_pilot(root, bakes=None):
    sources = json.loads(bakes.read_text()) if bakes else {}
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
        if bakes:
            assert np.all(normal[blank] == [128, 128, 255])
            assert height.min() > 0 and height.max() < 65535
        brightness = color[:, :, :3].max(axis=2)
        assert np.any((alpha == 255) & (brightness == 0))
        assert np.any((brightness < 50) & (emission[:, :, 0] > 180))
        assert np.any((brightness > 85) & (emission[:, :, 0] == 0))

        for row, (key, card) in enumerate(cards.items()):
            cell = np.s_[256 * row:256 * (row + 1), :256]
            mask = alpha[cell]
            assert not mask[:8].any() and not mask[-8:].any()
            assert not mask[:, :8].any() and not mask[:, -8:].any()
            if bakes:
                check_projection(bakes.parent, sources.pop(f"{key}/{tier}"),
                                 height[cell], normal[cell], mask)
            else:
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

    assert not sources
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
    parser.add_argument("pilot", type=Path, help="Progressive pilot directory")
    parser.add_argument("scuffs", type=Path, help="Scuffs-A-01 directory")
    parser.add_argument('--bakes', type=Path, help='Raw projection manifest for a rebuilt pilot')
    args = parser.parse_args()
    check_pilot(args.pilot, args.bakes)
    scuffs = load(args.scuffs / "index.json")
    assert len(scuffs) == 16
    for card in scuffs:
        assert len(card["levels"]) == 1
        maps = card["levels"][0]
        assert not np.asarray(maps["illumination"])[:, :, :3].any()
        check_orientations(maps)
    print("PASS: nine pilot stages and sixteen static scuffs")
