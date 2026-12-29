"""Check bounded FCA temporal lab readbacks. No UE launch or profile writes."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image


def read(folder):
    frames = range(64, 80)
    history = [json.loads((folder / f'history-{i}.json').read_text(encoding='utf-8-sig'))
               for i in frames]
    expected = folder.name in ('taa', 'pan-taa', 'pan-reset')
    phases = {(p['jx'], p['jy']) for p in history}
    if any(p['taa_rt'] != expected for p in history) or len(phases) != (8 if expected else 1):
        raise ValueError(f'{folder.name} unexpected temporal history')
    if not expected and phases != {(0, 0)}:
        raise ValueError('Jitter active without TAA')
    print(folder.name, 'history frames', sum(p['taa_rt'] for p in history), 'jitter phases', len(phases))
    if not folder.name.startswith('pan-'):
        return

    def plane(label):
        return np.stack([np.fromfile(folder / f'{label}-{i}.raw', '<f4').reshape(288, 512) for i in frames])

    owners, depth = plane('id'), plane('z')
    if set(np.unique(owners)) != {0, 1} or not np.isfinite(depth).all():
        raise ValueError('Invalid numerical planes for single FCA')
    mask = owners == 1
    if not mask.any(axis=(1, 2)).all() or np.array_equal(mask[0], mask[-1]):
        raise ValueError('Missing ship or motion')
    rgb = []
    for i in frames:
        with Image.open(folder / f'still-{i}00000.bmp') as image:
            rgb.append(np.array(image.convert('RGB'), dtype=np.float32))
    rgb = np.stack(rgb)
    if rgb.shape != mask.shape + (3,) or not rgb[mask].any():
        raise ValueError('Invalid colour output')
    padded = np.pad(mask, ((0, 0), (1, 1), (1, 1)))
    fringe = ~mask & (padded[:, :-2, 1:-1] | padded[:, 2:, 1:-1] |
                      padded[:, 1:-1, :-2] | padded[:, 1:-1, 2:])
    print('outer neighbours above 8/255', int((rgb[fringe].max(axis=1) > 8).sum()),
          'of', int(fringe.sum()), 'mean RGB', round(float(rgb[fringe].mean()), 2))
    return owners.view('<u4'), depth.view('<u4')


def check(root):
    read(root / 'off')
    read(root / 'taa')
    baseline = read(root / 'pan-off')
    for name in ('pan-taa', 'pan-reset'):
        for label, ref, actual in zip(('owner', 'depth'), baseline, read(root / name)):
            if not np.array_equal(ref, actual):
                raise ValueError(f'{name} changed {label} bits')
    print('PASS moving FCA owner and depth readbacks match bitwise')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
