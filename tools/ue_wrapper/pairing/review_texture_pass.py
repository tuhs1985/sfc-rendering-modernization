"""Check every CPU-visible sample in the isolated texture preparation fixture."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import struct

FRAME=64*48*8*8
COLOURS=((255,0,0),(0,255,0),(0,0,255),(255,255,0),(0,255,255),(255,0,255))


def check_exposure(pixels,n,step):
    for i in range(n):
        offset=(16*64+12+18*i)*64
        sample=struct.pack('<4Bf',*COLOURS[i+(3 if step>=2 else 0)],255,.6)
        if pixels[offset:offset+64]!=sample*8:
            raise ValueError('Incorrect exposed texture version or depth')


def review(folder):
    draws=(folder/'draws.txt').read_bytes()
    records=draws.splitlines()
    source=folder/'textures.bin'
    if source.exists():
        raw=source.read_bytes()
    else:
        with gzip.open(folder/'textures.bin.gz','rb') as src:
            raw=src.read(48*FRAME+1)
    if len(records)!=36 or len(raw)!=48*FRAME:
        raise ValueError('Incomplete or extra render records')
    frames=iter(memoryview(raw)[i:i+FRAME] for i in range(0,len(raw),FRAME))
    total=0
    for n in range(1,4):
        refs={}
        for mode in range(3):
            for step in range(4):
                # New texture, reuse, update same surface, reuse.
                aux=0 if step%2 else n
                want=(n,mode,step,14 if aux else 0,2*aux+1,aux,aux,
                      n+(1 if mode==1 else 2),n if mode==2 else 0,0)
                if tuple(map(int,records.pop(0).split()))!=want:
                    raise ValueError(f'Unexpected bindings in {n}/{mode}/{step}')
                total+=aux
                original=next(frames)
                if mode!=2:
                    refs[mode,step]=original
                    if step%2 and original!=refs[mode,step-1]:
                        raise ValueError('Warm image changed')
                    if mode==1:
                        check_exposure(original,n,step)
                    else:
                        for i in range(n):
                            offset=(16*64+12+18*i)*64
                            if original[offset:offset+64]!=struct.pack('<4Bf',160,80,48,255,.25)*8:
                                raise ValueError('Expected occluding geometry')
                else:
                    side=next(frames)
                    if original!=refs[0,step] or side!=refs[1,step] or original==side:
                        raise ValueError('Private branch or untouched original differs from reference')
                    check_exposure(side,n,step)
    return dict(renders=36,texture_conversions=total,private_matches=12,original_matches=12,
                pairs_per_comparison=12*FRAME//8,draws_sha256=hashlib.sha256(draws).hexdigest(),
                samples_sha256=hashlib.sha256(raw).hexdigest(),can_replace=False,
                scope='Synthetic RGB565 textures and known draw boundaries before UI only')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    print(json.dumps(review(args.folder),indent=2))
