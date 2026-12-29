"""Offline FCA fractional coverage probe. Inputs and GPU fixture stay local."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from probe_ship_downsampling import SAMPLES

W, H = 512, 288


def triangles(scene):
    frame = scene['frames'][0]
    p = np.array(scene['positions'])
    ids = np.array([corner[0] for corner in scene['corners']])[scene['indices']]
    mat = np.array(frame['projection']) @ frame['view'] @ frame['model']
    clip = np.c_[p, np.ones(len(p))] @ mat.T
    if np.any(clip[:, 3] <= 0) or frame['viewport'] != [0, 0, W, H]:
        raise ValueError('Expected the centred offline FCA view')
    xy = clip[:, :2] / clip[:, 3:] * [W/2, -H/2] + [W/2, H/2]
    return xy[ids].reshape(-1, 3, 2)


def raster(tris, scale, offset):
    """Independent projected triangle union, pixel-centred, no colour or mips."""
    width, height = int(W*scale), int(H*scale)
    mask = np.zeros((height, width), bool)
    # Horizontal spans at sample centres. Use half-open edges.
    for tri in (tris - [offset, 0]) * scale - .5:
        a, b, c = sorted(tri, key=lambda v: v[1])
        for lo, hi in ((a, b), (b, c)):
            y0 = max(0, int(np.ceil(lo[1])))
            y1 = min(height, int(np.ceil(hi[1])))
            if y0 >= y1:
                continue
            y = np.arange(y0, y1)
            def x(u, v):
                return np.ceil(u[0] + (y-u[1]) * (v[0]-u[0]) / (v[1]-u[1])).astype(int).clip(0, width)
            left, right = x(a, c), x(lo, hi)
            for row, start, end in zip(y, np.minimum(left, right), np.maximum(left, right)):
                mask[row, start:end] = True
    return mask


def existing(tris, percent, offset):
    mask = raster(tris, percent/100, offset)
    if percent == 100:
        return mask.astype(float)
    def index(n, sample):
        return (np.arange(n)*16+sample)*percent//1600
    return np.mean([mask[np.ix_(index(H, sy), index(W, sx))] for sx, sy in SAMPLES], axis=0)


def planes(folder, first, count=8):
    ticks = range(first, first+count)
    def read(key):
        return np.stack([np.fromfile(folder/f'{key}-{i}.raw', '<f4').reshape(H, W) for i in ticks])
    ids, z = read('id'), read('z')
    rgb = []
    for i in ticks:
        with Image.open(folder/f'still-{i}00000.bmp') as img:
            rgb.append(np.array(img.convert('RGB')))
    mask = ids == 1
    if set(np.unique(ids)) != {0., 1.} or not np.all(np.isfinite(z[mask]) & (z[mask] > 0)):
        raise ValueError('Invalid sample planes')
    return mask, z, np.stack(rgb)


def metrics(tris, folder, first, offset):
    mask, depth, rgb = planes(folder, first)
    # Check capture orientation and sample order independently of the resolve.
    expected = np.stack([raster(tris - (point/16 - .5), 1, offset) for point in SAMPLES])
    disagreement = np.sum(mask != expected, axis=(1, 2))
    print('sample mismatches vs projected triangles', disagreement.tolist())
    if disagreement.max() > 8:
        raise ValueError('FCA projection/sample registration changed')
    truth = raster(tris, 16, offset).reshape(H, 16, W, 16).mean((1, 3))
    estimates = {str(p): existing(tris, p, offset) for p in (100, 125, 150, 200)}
    estimates['UE8'] = mask.mean(0)
    edge = (truth > 0) & (truth < 1)
    for result in estimates.values():
        edge |= result != truth
    print('offset', offset, 'edge pixels', edge.sum(), 'partial UE pixels',
          ((mask.sum(0) > 0) & (mask.sum(0) < 8)).sum())
    for name, result in estimates.items():
        delta = result[edge]-truth[edge]
        print(name, 'coverage RMSE %', round(100*np.sqrt(np.mean(delta**2)), 3),
              'absolute error (pixel equivalents)', round(abs(delta).sum(), 2))
    return mask, depth, rgb


def prepare_gpu(lab):
    # A lab-only copy exposes the D3D sample write mask, normally all ones.
    # No release input changes, and an unexpected source shape stops the test.
    root = Path(__file__).resolve().parents[2]
    source = (root/'tools/remix_runtime/ship_replacement_compositor.h').read_text()
    for old, new in [('UINT scale=100){', 'UINT scale=100,UINT sampleMask=0xffffffff){'),
                     ('blend.Get(),nullptr,0xffffffff', 'blend.Get(),nullptr,sampleMask')]:
        if source.count(old) != 1:
            raise ValueError('Review the changed compositor before running')
        source = source.replace(old, new)
    header = lab/'coverage_compositor.h'
    if header.exists() and header.read_text() != source:
        raise ValueError('Use a fresh fixture directory')
    if not header.exists():
        header.write_text(source)


# Private CPU reference, no runtime ABI. Keep full precision in every exception.
EDGE = np.dtype([('index', '<u4'), ('owner', '<u4', 8), ('z', '<f4', 8),
                 ('colour', 'u1', (8, 4))])
DEPTH = np.dtype([('index', '<u4'), ('z', '<f4', 8)])
LIMIT = 1024 * 1024  # Deliberately small lab bound for this fixture only.


def pack_edges(identity, centre, samples, limit=LIMIT):
    # A silhouette may cross a pixel without touching its centre.
    edge = (samples[0] != centre[0]).any(0)
    varying = ~edge & (samples[1] != centre[1]).any(0)
    count, count_z = int(edge.sum()), int(varying.sum())
    if count * EDGE.itemsize + count_z * DEPTH.itemsize > limit:
        return None
    rows = np.empty(count, dtype=EDGE)
    rows['index'] = np.flatnonzero(edge)
    for name, values in zip(('owner', 'z', 'colour'), samples):
        rows[name] = values[:, edge].swapaxes(0, 1)
    extra = np.empty(count_z, dtype=DEPTH)
    extra['index'] = np.flatnonzero(varying)
    extra['z'] = samples[1][:, varying].T
    return identity, count, count_z, rows.tobytes() + extra.tobytes()


def unpack_edges(identity, centre, packet):
    if packet is None or packet[0] != identity:
        return centre
    _, count, count_z, raw = packet
    split = count * EDGE.itemsize
    if min(count, count_z) < 0 or len(raw) > LIMIT or len(raw) != split + count_z * DEPTH.itemsize:
        return centre
    rows = np.frombuffer(raw, dtype=EDGE, count=count)
    extra = np.frombuffer(raw, dtype=DEPTH, offset=split)
    index, depth_index = rows['index'], extra['index']
    for loc in (index, depth_index):
        if np.any(loc >= W*H) or np.any(loc[1:] <= loc[:-1]):
            return centre
    if np.intersect1d(index, depth_index).size or np.any(centre[0].ravel()[depth_index] == 0):
        return centre
    if (rows['owner'] > 2).any():
        return centre
    for z in (rows['z'][rows['owner'] != 0], extra['z']):
        if not np.all(np.isfinite(z) & (z > 0) & (z < 1)):
            return centre
    restored = []
    for name, values in zip(('owner', 'z', 'colour'), centre):
        full = np.repeat(values, 8, axis=0)
        full[:, index // W, index % W] = rows[name].swapaxes(0, 1)
        restored.append(full)
    restored[1][:, depth_index // W, depth_index % W] = extra['z'].T
    return tuple(restored)


def sparse_reference(identity, centre, samples):
    packet = pack_edges(identity, centre, samples)
    if packet is None or not packet[1] or not packet[2]:
        raise ValueError('Expected bounded edge and depth sets')
    key, count, count_z, raw = packet
    corrupt = np.frombuffer(raw, dtype=EDGE, count=count).copy()
    corrupt['owner'][0, 0] = 999
    bad = [None, (key, count, count_z, raw[:-1]), pack_edges(identity, centre, samples, 1),
           (key, count, count_z, corrupt.tobytes() + raw[count*EDGE.itemsize:])]
    for i in range(len(key)):
        stale = key[:i] + (None,) + key[i+1:]
        bad.append((stale, count, count_z, raw))
    for candidate in bad:
        if unpack_edges(identity, centre, candidate) is not centre:
            raise ValueError('Incomplete or stale input accepted')
    restored = unpack_edges(identity, centre, packet)
    edge = (samples[0] != centre[0]).any(0)
    for full, src in zip(restored[:2], samples[:2]):
        if not np.array_equal(full, src):
            raise ValueError('Ownership or depth changed')
    if not np.array_equal(restored[2][:, edge], samples[2][:, edge]):
        raise ValueError('Edge colour mismatch')
    if not np.all(restored[2][:, ~edge] == centre[2][:, ~edge]):
        raise ValueError('Interior colour mismatch')
    mismatch = (centre[1] <= np.float32(.91)) != (samples[1] <= np.float32(.91))
    print('edge records', count, 'depth records', count_z, 'extra bytes', len(raw),
          'fallbacks', len(bad), 'interior depth errors avoided', int(mismatch[:, ~edge].sum()))
    return restored


def compose(mask, depth, rgb, projection):
    # Same depth conversion as ue_output_normalizer.h and ue_scene_units.h.
    p22, p23 = projection[2][2:4]
    d = np.full(mask.shape, np.inf, dtype='<f4')
    d[mask] = -p22 + p23*(30500 / 15.897722721099854)/depth[mask]
    if not np.all((d[mask] > 0) & (d[mask] < 1)):
        raise ValueError('Bad projected depth')
    # A second instance translated in screen space. Tint to reveal owner bleed.
    second = np.roll(d, (11, 47), (1, 2))
    second[:, :11, :] = np.inf
    second[:, :, :47] = np.inf
    second += .002
    owners = np.where(second < d, 2, mask).astype('<u4')
    z = np.minimum(d, second)
    other = np.roll(rgb[..., ::-1], (11, 47), (1, 2))
    straight = np.where((owners == 2)[..., None], other, rgb)
    # Poison unused colour so a missing owner test cannot silently pass.
    bgra = np.full((*mask.shape, 4), 255, np.uint8)
    bgra[..., :3] = np.where((owners != 0)[..., None], straight[..., ::-1], 255)
    return owners, z, bgra


def fixture(file, owners, z, bgra):
    mixed = (owners == 1).any(0) & (owners == 2).any(0)
    visible = owners != 0
    changes = (owners != owners[:1]).any(0)
    print('mixed pixels', mixed.sum(), 'owner boundaries', changes.sum(),
          'samples blocked by native depth', (visible & (z > .91)).sum())
    if not mixed.any() or not (visible & (z > .91)).any() or not (visible & (z < .91)).any():
        raise ValueError('Fixture does not challenge visibility')
    for n in range(8):
        bgra[n].tofile(file)
        np.where(visible[n], z[n], 0).astype('<f4').tofile(file)
        owners[n].tofile(file)
    for background in ([0, 0, 0], [255, 255, 255], [255, 0, 0]):
        for limit in (1., .91, None):
            # A native foreground edge hides specific sample positions.
            if limit is None:
                limit = np.array([0 if (0x65 >> n) & 1 else 1 for n in range(8)])[:, None, None]
            keep = visible & (z <= np.float32(limit))
            result = np.where(keep[..., None], bgra, [*background, 255]).mean(0)
            np.rint(result).astype(np.uint8).tofile(file)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab', type=Path)
    parser.add_argument('--gpu', type=Path, help='Path to compiled offline GPU fixture')
    parser.add_argument('--header', action='store_true', help='Prepare the lab header for compilation')
    args = parser.parse_args()
    if args.header:
        prepare_gpu(args.lab)
        return
    scene = json.loads((args.lab/'fca/scene.json').read_text())
    tris = triangles(scene)
    projection = scene['frames'][0]['projection']
    folder = args.lab/'paired'
    for first, shift in ((64, 0.), (72, .375)):
        case = metrics(tris, folder, first, shift)
        dense = compose(*case, projection)
        centre = compose(*planes(folder, 80 + int(shift > 0), 1), projection)
        # Lab generation 1, with the two eight-position batches standing in for frames.
        identity = (scene['session'], scene['owner_epoch'], 1, first, W, H, shift)
        sparse = sparse_reference(identity, centre, dense)
        if args.gpu:
            import subprocess
            import tempfile
            with tempfile.TemporaryDirectory(dir=args.lab) as tmp:
                data = Path(tmp)/'reference.bin'
                for inputs in (dense, sparse):
                    with data.open('wb') as file:
                        fixture(file, *inputs)
                    subprocess.run([str(args.gpu.resolve()), data.name], cwd=tmp, timeout=45, check=True)


if __name__ == '__main__':
    main()
