"""Compare the three inspector orbit runs, including actual WPF image content."""
import json
from pathlib import Path

import numpy as np
from PIL import Image


def compare(folder):
    rows = []
    reference = None
    for mode in ('cpu', 'file', 'gpu'):
        stem = 'orbit-' + mode
        result = json.loads((folder / (stem + '.json')).read_text(encoding='utf-8-sig'))
        if result['mode'] != mode or result['useGpu'] != (mode != 'cpu'):
            raise ValueError('Unexpected transport for ' + mode)
        if min(result['Bins']) == 0 or result['Last'] < 9000:
            raise ValueError('Delivery interrupted on ' + mode)
        if rows and any(result[k] != rows[0][k] for k in ('Width','Height')):
            raise ValueError('Mismatched render sizes')
        images = []
        for suffix in ('initial','end'):
            with Image.open(folder / (stem + '-' + suffix + '.png')) as image:
                images.append(np.asarray(image.convert('RGB'),dtype=np.float32))
        start,end = images
        # Calibrated for the FCA / Pilot-01 orbit. Allow small lighting variation.
        motion = float(np.abs(end-start).mean())
        if motion < 1 or (start.max(axis=2)>20).mean() < .01:
            raise ValueError('Blank or frozen '+mode)
        if reference is None:
            reference = start
        if start.shape != reference.shape:
            raise ValueError('Mismatched WPF sizes')
        error = float(np.abs(start-reference).mean())
        if error > 1:
            raise ValueError('Initial image diverged from CPU on '+mode)
        rows.append(dict(result,initial_rgb_error=error,orbit_change=motion))
    return rows


if __name__ == '__main__':
    print(json.dumps(compare(Path(__file__).resolve().parents[2]/'artifacts/inspector/checks'),indent=2))
