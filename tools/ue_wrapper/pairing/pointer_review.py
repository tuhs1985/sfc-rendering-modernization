"""Compare selected diagnostic game pixels to the copied game's own cursor files offline."""
import argparse
import json
from pathlib import Path
import statistics
import struct

import numpy as np
from PIL import Image

SIDE, LIMIT = 192, 24
HEADER = struct.Struct('<4I4Q16i')
MAGIC = 0x31525053


def templates(root):
    # The installed SFC set uses indexed, 32-pixel DIBs with a bottom-up AND mask.
    for path in sorted(root.glob('*.cur')):
        data=path.read_bytes()
        if len(data)!=2238:
            continue
        fields=struct.unpack_from('<HHHBBBBHHII',data)
        if (fields[:7]!=(0,2,1,32,32,0,0) or max(fields[7:9])>=32 or fields[9:]!=(2216,22)
                or struct.unpack_from('<IiiHHI',data,22)!=(40,32,64,1,8,0)):
            continue
        with Image.open(path) as icon:
            if icon.size!=(32,32):
                continue
            rgb=np.asarray(icon.convert('RGB'))
        mask=~np.unpackbits(np.frombuffer(data[-128:],np.uint8).reshape(32,4)[::-1],axis=1).astype(bool)
        if mask.sum()>=128:
            yield path.stem,rgb,mask,fields[7:9]


def locate(rgb,templates):
    """Cheap sparse prefilter, then score every opaque pixel. Refuse ambiguous results."""
    h,w=rgb.shape[:2]
    if min(h,w)<32:
        return None
    pixels=rgb.astype(np.int16)
    candidates=[]
    for name,image,mask,hot in templates:
        ys,xs=np.nonzero(mask)
        target=image.astype(np.int16)
        coarse=np.zeros((h-31,w-31),np.int32)
        count=12
        for i in np.linspace(0,len(xs)-1,count,dtype=int):
            x,y=xs[i],ys[i]
            coarse+=np.abs(pixels[y:y+h-31,x:x+w-31]-target[y,x]).sum(axis=2,dtype=np.int32)
        # Work remains bounded even in a solid area. Keep multiple local minima.
        for index in np.argpartition(coarse.ravel(),min(11,coarse.size-1))[:12]:
            y,x=map(int,divmod(int(index),w-31))
            if coarse[y,x]>count*3*40:
                continue
            err=float(np.abs(pixels[y+ys,x+xs]-target[ys,xs]).mean())
            candidates.append((err,x+hot[0],y+hot[1],name))
    if not candidates:
        return None
    best,x,y,name=min(candidates)
    if best>19 or any(e<best+4 and (abs(x-a)>1 or abs(y-b)>1) for e,a,b,_ in candidates):
        return None
    return dict(kind=name,tip=[x,y],error=round(best,3))


def capture_rows(raw):
    stride=HEADER.size+SIDE*SIDE*4
    if not raw or len(raw)%stride or len(raw)>LIMIT*stride:
        raise ValueError('Incomplete or unbounded pointer check')
    previous=0
    for start in range(0,len(raw),stride):
        magic,version,fmt,kind,clock,source,seen,still,*v=HEADER.unpack_from(raw,start)
        x,y,mx,my,tx,ty,nx,ny,left,top,width,height,cw,ch,dpi,other=v
        if (magic!=MAGIC or version!=1 or fmt not in (28,87) or kind not in (1,2,3)
                or not (clock>previous and source and seen and still<=clock)
                or not (0<=x<=width-SIDE and 0<=y<=height-SIDE and x<=mx<x+SIDE and y<=my<y+SIDE)
                or not (0<=tx<cw and 0<=ty<ch)):
            raise ValueError('Unknown pointer check, location or clock')
        previous=clock
        color=np.frombuffer(raw,np.uint8,SIDE*SIDE*4,start+HEADER.size).reshape(SIDE,SIDE,4)[:,:,:3]
        if fmt==87:
            color=color[:,:,::-1]
        yield dict(kind=kind,clock=clock,source=source,seen=seen,still=still,
                   origin=[x,y],point=[mx,my],routed=[tx,ty],native=[nx,ny],client_offset=[left,top],
                   image=[width,height],client=[cw,ch],dpi=[dpi,other]),color


def verify_fixture(raw,points,native_corners=None):
    """The synthetic producer alternates its source pattern on every Present."""
    from proof import reference
    events=[r for r in capture_rows(raw) if r[0]['kind']==1]
    if not points or len(events)!=len(points):
        raise ValueError('Unexpected count of left clicks')
    for (event,region),expected in zip(events,points):
        if (event['point']!=list(expected) or event['routed']!=event['point'] or
                event['native']!=event['point'] or event['client_offset']!=[0,0] or
                event['image']!=[1920,1080] or event['client']!=event['image']):
            raise ValueError('Unexpected clicked pixel')
        x,y=event['origin']
        if [x,y]!=[min(max(v-SIDE//2,0),size-SIDE) for v,size in zip(expected,event['image'])]:
            raise ValueError('Click outside its image patch')
        frame=np.frombuffer(reference(1920,1080,(event['source']-1)%2),np.uint8).reshape(1080,1920,4)
        wanted=frame[y:y+SIDE,x:x+SIDE,2::-1]
        if native_corners is not None and expected[1]==0 and expected[0] in (0,1919):
            raw_pair=native_corners(event['source'])
            if not raw_pair or len(raw_pair)!=2*SIDE*SIDE*4:
                raise ValueError('Missing post-overlay native corners')
            pair=np.frombuffer(raw_pair,np.uint8).reshape(SIDE,2*SIDE,4)
            offset=SIDE if x else 0
            native=pair[:,offset:offset+SIDE,:3]
            if not np.array_equal(native[-64:],wanted[-64:]):
                raise ValueError('Native corner has the wrong test pattern')
            wanted=native
        if not np.array_equal(wanted,region):
            raise ValueError(f"Wrong pixels at source {event['source']}")
    return len(events)


def classify(rows):
    stable=[r for r in rows if r.get('delta') is not None and r['frame_match'] and r['stable']]
    result=dict(total=len(rows),usable=len(stable))
    if stable and all({'tip','native','routed','client_offset'}<=r.keys() for r in stable):
        origins=dict.fromkeys(tuple(r['client_offset']) for r in stable)
        result.update(exact_native_tips=sum(r['native']==r['tip'] for r in stable),
                      exact_routed_tips=sum(r['routed']==r['tip'] for r in stable),
                      client_origins=[list(v) for v in origins])
    if len(stable)<4:
        return dict(result,status='too few samples')
    y=[r['point'][1] for r in stable]
    if max(y)-min(y)<200:
        return dict(result,status='too little spread')
    shift=[statistics.median(axis) for axis in zip(*(r['delta'] for r in stable))]
    scatter=max(abs(x-m) for r in stable for x,m in zip(r['delta'],shift))
    status='variable' if scatter>2 else ('aligned' if max(map(abs,shift))<=1 else 'stable translation')
    return dict(result,status=status,median_px=shift,worst_residual_px=scatter)


def review(path,folder,hz):
    if not hz or path.stat().st_size>LIMIT*(HEADER.size+SIDE*SIDE*4):
        raise ValueError('Invalid frequency or sample capacity')
    icons=list(templates(folder))
    rows=[]
    for info,pixels in capture_rows(path.read_bytes()):
        hit=locate(pixels,icons)
        if hit:
            tip=[a+b for a,b in zip(hit['tip'],info['origin'])]
            info.update(cursor=hit['kind'],error=hit['error'],tip=tip,
                        delta=[a-b for a,b in zip(tip,info['point'])])
        info.update(frame_match=info['source']==info['seen'],stable=info['still']>=hz//5)
        rows.append(info)
    return dict(summary=classify(rows),events=rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run',type=Path)
    a=p.parse_args()
    from native_control import TEST
    hz=json.loads((a.run/'presentation.json').read_bytes())['timing']['frequency']
    print(json.dumps(review(a.run/'presentation/user/Saved/pointer.bin',TEST/'Assets/Mouse',hz),indent=2))
