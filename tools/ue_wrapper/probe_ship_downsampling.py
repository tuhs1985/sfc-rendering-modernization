"""Offline spatial resolve probe. No player, profiles, UE or game assets."""
import numpy as np

# gate_fixture.h, positions in sixteenths relative to the pixel's upper left.
SAMPLES = np.array([[9, 5], [7, 11], [13, 9], [5, 3],
                    [3, 13], [1, 7], [11, 15], [15, 1]])


def area(t, slope):
    """Exact fraction of a unit pixel satisfying x + slope*y <= t."""
    if slope < 0:
        return area(t - slope, -slope)
    if slope == 0:
        return t.clip(0, 1)
    def primitive(x):
        return np.maximum(x, 0)**2 - np.maximum(x - 1, 0)**2
    return ((primitive(t) - primitive(t - slope)) / (2 * slope)).clip(0, 1)


def footprint(percent):
    # Include every fractional phase of even-sized viewports at these scales.
    period = 100 // int(np.gcd(percent, 100))
    for y in range(period):
        for x in range(period):
            origin = np.array([x, y])
            addresses = (16 * origin + SAMPLES) * percent // 1600
            # A one-native-pixel tent radius spans four texel centres per axis at 2x.
            ix, iy = np.meshgrid(np.arange(-2, 4), np.arange(-2, 4))
            cells = np.stack([ix.ravel(), iy.ravel()], axis=1) + origin * percent // 100
            lo = cells * 100 / percent - origin
            hi = lo + 100 / percent
            centres = (lo + hi) / 2
            current = (addresses[:, None, :] == cells).all(axis=2).mean(axis=0)
            box = np.maximum(0, np.minimum(1, hi) - np.maximum(0, lo)).prod(axis=1)
            tent = np.maximum(0, 1 - abs(centres - 0.5)).prod(axis=1)
            weights = np.stack([current, box, tent / tent.sum()])
            assert np.allclose(weights.sum(axis=1), 1)
            if percent == 200:
                assert np.allclose(box, current)
                assert np.count_nonzero(tent) == 16
            used = weights.max(axis=0) > 0
            yield centres[used], weights[:, used]


def resolve(values, visible, weights):
    # Single planar owner. Exclude other owners, holes and depth discontinuities.
    # Reuse current sample visibility even if the kernel sees different coverage.
    coverage = visible @ weights[0]
    total = visible @ weights.T
    colour = (values * visible) @ weights.T
    result = np.divide(colour, total, out=np.zeros_like(colour), where=total > 0)
    return np.where(total > 0, result * coverage[:, None], colour[:, :1])


def probe(percent, kind):
    errors, peaks = [], []
    # Sweep a feature over the pixel in 1/32-pixel increments.
    t = np.arange(-64, 129) / 32
    for centres, weights in footprint(percent):
        for slope in (-1, -.75, -.5, -.25, -.125, 0, .125, .25, .5, .75, 1):
            for axis in (0, 1):
                d = t[:, None] - centres[:, axis] - slope * centres[:, 1-axis]
                truth = area(t, slope)
                inside = d >= 0
                if kind != 'edge':
                    truth -= area(t - .65, slope)
                    inside &= d < .65
                if kind == 'paint':
                    pixels = resolve(inside.astype(float), np.ones_like(inside), weights)
                else:
                    # Bright sentinel outside the owner must never leak into the result.
                    pixels = resolve(np.where(inside, 1., 99.), inside, weights)
                    assert np.allclose(pixels, pixels[:, :1])
                errors.append(pixels - truth[:, None])
                peaks.append(pixels.max(axis=0))
    error = np.stack(errors)
    def rms(a):
        return np.sqrt((a*a).mean(axis=(0, 1)))
    return np.stack([rms(error), rms(np.diff(error, axis=1)), np.mean(peaks, axis=0)])


if __name__ == '__main__':
    assert np.allclose(area(np.array([0., .5, 1., 2.]), 1), [0, .125, .5, 1])
    print('scale feature method RMS_error RMS_step_error mean_peak (percent of full contrast)')
    for scale in (125, 150, 200):
        for feature in ('edge', 'strut', 'paint'):
            metrics = probe(scale, feature)
            for name, row in zip(('current', 'box', 'tent'), metrics.T):
                print(scale, feature, name, *(f'{n*100:.3f}' for n in row))
