"""Test the one-frame indexed visibility pass against independent UE samples.

Run with the retained 3C lab and the built tests/ue_coverage_mesh.cpp executable.
No launch, installation or player profile required.
"""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np

from probe_fractional_coverage import W, H, compose, planes, triangles, raster


def inputs(scene, folder, shift, count):
    f = scene['frames'][0]
    vertices = np.asarray(scene['positions'])
    mat = np.array(f['projection']) @ f['view'] @ f['model']
    clip = np.c_[vertices, np.ones(len(vertices))] @ mat.T
    clip[:, 0] -= shift * clip[:, 3] * 2 / W
    indices = np.array([c[0] for c in scene['corners']], '<u4')[scene['indices']]
    # The source for both the solo and fleet tests is ONE unfiltered snapshot.
    mask, d, rgb = planes(folder, 80 + int(shift > 0), 1)
    both = compose(mask, d, rgb, f['projection'])
    width, height = (1920, 1080) if count == 6 else (W, H)
    owner = np.zeros((height, width), '<u4')
    z = np.ones_like(owner, '<f4')
    colour = np.full_like(owner, 0xffff00ff)
    transforms = []
    for i in range(count):
        x, y = ((i % 3)*610 + 85, (i//3)*480 + 108) if count == 6 else (47*i, 11*i)
        transforms.append((W/width, H/height, (2*x+W)/width-1, 1-(2*y+H)/height, .002*i, 0, 0, 0, 0))
        if count == 2:
            if i == 1:
                owner[:], z[:], colour[:] = both[0][0], both[1][0], both[2].view('<u4')[0, ..., 0]
            continue
        local = np.s_[y:y+H, x:x+W]
        owner[local][mask[0]] = i + 1
        p22, p23 = f['projection'][2][2:4]
        z[local][mask[0]] = -p22 + p23*(30500 / 15.897722721099854)/d[0][mask[0]] + .002*i
        rgba = np.full((H, W, 4), 255, 'u1')
        rgba[..., :3] = np.roll(rgb[0, ..., ::-1], i % 3, axis=-1)
        colour[local][mask[0]] = rgba.view('<u4')[..., 0][mask[0]]
    z[owner == 0] = 1.
    head = struct.pack('<5I', width, height, len(clip), len(indices), count)
    blob = head + clip.astype('<f4').tobytes() + indices.tobytes() + np.asarray(transforms, '<f4').tobytes()
    return blob, (colour, z, owner)


def audit_disagreements(scene, shift, ids, z, ref, depth, valid):
    # A rerender at a shifted projection can round a vertex differently.
    # Resolve questionable samples against the original triangles independently.
    from probe_fractional_coverage import SAMPLES
    f = scene['frames'][0]
    p = np.array(scene['positions'])
    clip = np.c_[p, np.ones(len(p))] @ (np.array(f['projection']) @ f['view'] @ f['model']).T
    faces = np.array([c[0] for c in scene['corners']])[scene['indices']].reshape(-1, 3)
    clip[:, 0] -= shift * clip[:, 3] * 2 / W
    clip = clip.astype('<f4')
    xy = clip[:, :2]/clip[:, 3:] * np.array([W/2, -H/2], '<f4') + np.array([W/2, H/2], '<f4')
    tri = (np.rint(xy[faces].astype(float)*256)/256)
    depths = (clip[:, 2]/clip[:, 3])[faces]
    q = (ids != ref) | (valid & (((z < .91) != (depth < .91)) | (abs(z-depth) > .00001)))
    if np.count_nonzero(q) > 64:
        raise ValueError('Unexpected disagreement count')
    for n, y, x in np.argwhere(q):
        pos = [x, y] + SAMPLES[n]/16
        hits = []
        for owner in (1, 2):
            xy = pos - np.array([47, 11])*(owner-1)
            r = tri - xy
            nxt = np.roll(r, -1, axis=1)
            cross = r[..., 0]*nxt[..., 1] - r[..., 1]*nxt[..., 0]
            det = cross.sum(1)
            with np.errstate(invalid='ignore', divide='ignore'):
                distance = cross * np.sign(det[:, None]) / np.linalg.norm(nxt-r, axis=2)
                projected = (np.roll(cross, -1, axis=1)*depths).sum(1)/det + .002*(owner-1)
            for i in np.flatnonzero((distance.min(1) >= -1/256) & (abs(det) > 1e-12)):
                hits.append((float(projected[i]), owner, float(distance[i].min())))
        certain = min([hit for hit in hits if hit[2] > 1/256] + [(1., 0, 0.)])
        mesh = (z[n,y,x], ids[n,y,x])
        if mesh[1] == 0:
            if certain[1]:
                raise ValueError('Dropped unambiguous coverage')
        elif not any(h[1] == mesh[1] and abs(h[0]-mesh[0]) < .00001 and h[0] <= certain[0]+.00001 for h in hits):
            raise ValueError(f'Mesh projection inconsistent at {n,y,x} {mesh} {sorted(hits)[:3]}')
        if ids[n,y,x] != ref[n,y,x] or (valid[n,y,x] and abs(z[n,y,x]-depth[n,y,x]) > .0001):
            if not any(abs(h[2]) <= 1/256 and h[0] <= certain[0]+.00001 for h in hits):
                raise ValueError('Difference away from a triangle boundary')
        if valid[n,y,x] and (z[n,y,x] < .91) != (depth[n,y,x] < .91):
            print('depth split, GPU / shifted / analytical', *[round(float(v), 9) for v in (z[n,y,x], depth[n,y,x], min(hits)[0])])
    print('checked disputed samples against projected triangles', q.sum())


def compare(path, source, truth, area, scene, shift):
    result = np.fromfile(path, '<u4').reshape(H, 2, W, 4, 3).transpose(1, 3, 0, 2, 4).reshape(8, H, W, 3)
    ids, z, colour = result[..., 0] & 255, result[..., 1].view('<f4'), result[..., 2]
    ref, depth, bgra = truth
    # Deliberately poison empty pixels. Never accept a clear or another owner's colour.
    if np.any((ids > 2) | ((ids > 0) & (colour == 0xffff00ff))):
        raise ValueError('Missing source colour or poisoned donor')
    for i in (1, 2):
        if not np.isin(colour[ids == i], source[0][source[2] == i]).all():
            raise ValueError('Invalid colour source')
    valid = (ids == ref) & (ids != 0)
    dz = abs(z[valid] - depth[valid])
    error = abs(colour.copy().view('u1').reshape(*ids.shape, 4)[valid, :3].astype(float) - bgra[valid, :3])
    edge = (ref != ref[:1]).any(0)
    outside = np.count_nonzero(ids != ref)
    occlusion = np.count_nonzero(((z < .91) != (depth < .91)) & valid)
    print('visibility differences', outside, 'depth p99/max', np.percentile(dz, [99, 100]),
          'occlusion differences', occlusion, 'edge RGB MAE', round(error[edge[None].repeat(8, 0)[valid]].mean(), 2))
    if outside > 80 or np.percentile(dz, 99) > .00001 or occlusion > 8:
        raise ValueError('Registration or depth drift')
    if area is not None:
        audit_disagreements(scene, shift, ids, z, ref, depth, valid)
        # Solo area is assessed only where the other ship cannot affect the pixel.
        pure = ((ref == 2) | (ids == 2)).any(0) == False
        mask = pure & ((area > 0) & (area < 1) | (area != (ids == 1).mean(0)))
        rmse = np.sqrt(np.mean(((ids == 1).mean(0)[mask] - area[mask])**2))
        print('uncontested silhouette RMSE %', round(rmse*100, 3))
        if rmse > .08:
            raise ValueError('Silhouette accuracy regressed')
    return result


def run(lab, exe):
    scene = json.loads((lab/'fca/scene.json').read_text())
    folder = lab/'paired'
    with tempfile.TemporaryDirectory(dir=lab) as work:
        root = Path(work)
        for count, shift in [(2, 0.), (2, .375), (6, 0.)]:
            blob, source = inputs(scene, folder, shift, count)
            with (root/'scene.bin').open('wb') as f:
                f.write(blob)
                for array in source:
                    array.tofile(f)
            print('ships', count, 'pan', shift, 'indexed bytes including transforms', len(blob), flush=True)
            subprocess.run([str(exe.resolve())], cwd=root, check=True, timeout=90)
            if count == 6:
                continue
            truth = compose(*planes(folder, 64 if shift == 0 else 72), scene['frames'][0]['projection'])
            area = raster(triangles(scene), 16, shift).reshape(H, 16, W, 16).mean((1, 3))
            a = compare(root/'fl101.bin', source, truth, area, scene, shift)
            b = compare(root/'fl110.bin', source, truth, None, scene, shift)
            if not np.array_equal(a, b):
                raise ValueError('Inconsistent between feature levels')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lab', type=Path)
    parser.add_argument('exe', type=Path)
    args = parser.parse_args()
    run(args.lab, args.exe)
