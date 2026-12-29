"""Export actual native render buffers and the local side-by-side viewer."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from check_internal_smaa import W, H, MODES, LARGE, KEYS
from score_internal_smaa import receipt, load_frame, TICKS


def emit(path, packed, colour):
    # The return shader cleared to 21,33,61. Do not apply a second colour
    # transform, rescale, sharpen or introduce alpha on the resolved pixels.
    raw = np.empty((W*H, 3), 'u1')
    raw[:] = [21,33,61]
    raw[packed&0xffffff] = colour
    Image.fromarray(raw.reshape(H,W,3)).save(path, compress_level=3)


def export(source, output, alternate):
    metadata = receipt(source, alternate)
    scores = json.loads((source/'quality.json').read_text())
    output.mkdir()
    for tick in TICKS:
        for mode in ('internal','alone','large'):
            packed, rgb = load_frame(source,tick,mode,metadata)
            keys = MODES if mode=='internal' else ('alone',) if mode=='alone' else LARGE
            for j, key in enumerate(keys):
                name = '200-'+key if mode=='large' else key
                emit(output/f'{tick}-{name}.png',packed,rgb[:,MODES.index(key) if mode=='large' else j])
    return dict(detail=scores['summary']['all.detail']['rms'], motion=scores['summary']['all.motion']['rms'])


def gallery(primary, angle, output):
    output.mkdir()
    values = {name: export(path, output/name, name=='bow')
              for name,path in [('stern', primary), ('bow',angle)]}
    data = dict(keys=KEYS, scores=values)
    template = Path(__file__).with_name('internal_smaa.html').read_text(encoding='utf-8')
    (output/'compare.html').write_text(template.replace('__RESULTS__',json.dumps(data)),encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('primary','angle','output'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    gallery(args.primary,args.angle,args.output)
