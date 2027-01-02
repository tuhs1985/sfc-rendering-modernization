"""Run the isolated UE-only skirmish proof. No live source or desktop input."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from types import SimpleNamespace
import uuid
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parent))
import world_replay as source
from world_replay import require
import stage_world

WIDTH,HEIGHT=1920,1080
BYTES=4*(2*WIDTH)*(2*HEIGHT)
RESOLVE=source.LAB/'bin/resolve.exe'

def expected(views):
    return {f"scene-{v['scene']}.{ext}" for v in views for ext in ('bgra.z','depth.z','ids.z','txt')}

def outcome(code,names,views):
    require(code==0 and names==expected(views),'UE failed or did not produce the exact requested planes and receipts')

def receipt(view,text,retired):
    parts=[int(t) for t in text.split()]
    require(len(parts)>=7 and parts[:5]==[view['frame'],view['scene'],view['mission'],2*WIDTH,2*HEIGHT]
            and parts[5]>=3 and parts[6]==retired and
            parts[7:]==[d[k] for d in view['draws'] for k in ('owner','revision','ordinal')],
            'Wrong view, dimensions, retirement, membership or order')
    return parts[5]

def unpack(data,size=BYTES):
    stream=zlib.decompressobj()
    try:
        result=stream.decompress(data,size+1)
    except zlib.error as exc:
        raise ValueError('Invalid UE readback') from exc
    require(len(result)==size and stream.eof and not stream.unused_data and not stream.unconsumed_tail,
            'Short, excessive or concatenated UE readback')
    return result

def environment():
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('SFC_')}
    env['SFC_UE_SHIP_SCALE']='200'
    return env

@contextmanager
def geometry(assets):
    from triangle_geometry import GeometryPool
    identity=uuid.uuid4().hex
    header=struct.pack('<5I',*(int(identity[i:i+8],16) for i in range(0,32,8)), os.getpid())
    pool=GeometryPool('Local\\SFCBridge_'+identity,os.getpid())
    try:
        contents=set()
        for a in assets.values():
            content=a['asset']['content']
            if 'asset_reference' in a:
                continue
            asset=SimpleNamespace(positions=a['positions'],corners=a['corners'],
                                  indices_by_group={0:a['indices']},groups=[(0,)])
            pool.submit(content,asset)
            contents.add(content)
        pool.drain()
        require(contents=={a['asset']['content'] for a in assets.values()} and pool.ready==len(contents),
                'Offline AA geometry unavailable')
        yield header
    finally:
        pool.close()

def floats(matrix):
    return struct.pack('<16f',*(x for row in matrix for x in row))

def resolve_packet(header,assets,view,planes,sky=None):
    wire=bytearray(header)
    wire+=struct.pack('<II',view['scene'],len(view['draws']))
    wire+=floats(view['view'])+floats(view['projection'])+struct.pack('<4I',*view['viewport'])
    for draw in view['draws']:
        a=assets[draw['owner']]
        binding=a['source_binding']
        wire+=struct.pack('<4I32s',draw['owner'],draw['revision'],binding['model'],binding['source'],
                          bytes.fromhex(a['asset']['content']))
        wire+=floats(draw['model'])
    return b''.join([wire,*planes,sky or b''])


def resolve(header,assets,view,planes,sky=None):
    payload=resolve_packet(header,assets,view,planes,sky)
    args=[str(RESOLVE)]+(['--sky'] if sky is not None else [])
    result=subprocess.run(args,input=payload,capture_output=True,cwd=source.LAB,
                          env=environment(),timeout=35,creationflags=subprocess.CREATE_NO_WINDOW)
    require(result.returncode==0 and len(result.stdout)==4*WIDTH*HEIGHT,
            f"World output failed ({result.returncode}) {result.stderr[:220]!r}")
    return result.stdout

def projected_vertices(asset,view,draw):
    """Coordinates on the 2x UE target before a viewport offset is applied."""
    import numpy as np
    xyz=np.asarray(asset['positions'],dtype=np.float64)
    clip=np.c_[xyz,np.ones(len(xyz))]@(np.array(view['projection'])@view['view']@draw['model']).T
    require(np.isfinite(clip).all() and (clip[:,3]>0).all(),'Fixture requires camera plane clipping')
    u,v=(clip[:,:2]/clip[:,3,None]).T
    w,h=view['viewport'][2:]
    coordinates=np.c_[(1+u)*w,(1-v)*h,clip[:,3]*30500./15.897722721099854]
    return coordinates


def project(asset,view,draw):
    coordinates=projected_vertices(asset,view,draw)
    return coordinates.min(axis=0),coordinates.max(axis=0)


def tiny_footprint(points,corners,indices,observed):
    """Check every covered pixel centre for a small, isolated, opaque mesh.
    The geometric tip of a narrow triangle can extend beyond its last sample.
    Boundary ties and partially hidden objects stay unverified on mismatch.
    """
    import numpy as np
    require(0<len(indices)<=768 and len(indices)%3==0 and np.isfinite(points).all(),
            'Need a small triangle mesh')
    left,top=np.floor(points[:,:2].min(axis=0)).astype(int)
    right,bottom=np.ceil(points[:,:2].max(axis=0)).astype(int)
    require(0<=left<right<=observed.shape[1] and 0<=top<bottom<=observed.shape[0]
            and (right-left)*(bottom-top)<=16384,'Need an unclipped small object')
    yy,xx=np.mgrid[top:bottom,left:right]+.5
    predicted=np.zeros(xx.shape,bool)
    for i in range(0,len(indices),3):
        a,b,c=[points[corners[j][0],:2] for j in indices[i:i+3]]
        def edge(u,v):
            return (v[0]-u[0])*(yy-u[1])-(v[1]-u[1])*(xx-u[0])
        p,q,r=edge(a,b),edge(b,c),edge(c,a)
        predicted|=((p>0)&(q>0)&(r>0))|((p<0)&(q<0)&(r<0))
    count=int(predicted.sum())
    require(count and observed.sum()==count and np.array_equal(predicted,observed[top:bottom,left:right]),
            f'Unexpected sample footprint. Expected {count}, found {observed.sum()}')
    return count

def check_occlusion(view,alone,full,ids,index):
    import numpy as np
    from world_break import depth_test
    counts=depth_test(view,alone,full,ids,index)
    require(counts['visible'] and not any(counts[k] for k in ('holes','extra','farther','changed','ties'))
            and counts['nearer']==counts['hidden'],'Occlusion not explained by strictly nearer geometry')
    p=view['projection'][2]
    with np.errstate(divide='ignore',invalid='ignore'):
        z=np.float32(-p[2])+np.float32(p[3]*30500./15.897722721099854)/alone
    _,_,w,h=view['viewport']
    solid=np.isfinite(alone)&(alone>0)&(z>=0)&(z<1)
    solid[2*h:]=False
    solid[:,2*w:]=False
    return solid,counts


def check_pixels(view,assets,planes,output,*,isolated=None):
    import numpy as np
    _,depth,ids=planes
    d=np.frombuffer(depth,'<f4').reshape(HEIGHT*2,WIDTH*2)
    rows=np.frombuffer(ids,'<f4').reshape(d.shape)
    p=view['projection'][2]
    with np.errstate(divide='ignore',invalid='ignore'):
        z=np.float32(-p[2])+np.float32(p[3]*30500./15.897722721099854)/d
    valid=np.isfinite(d)&(d>0)&(z>=0)&(z<1)
    x,y,w,h=view['viewport']
    full=int(valid.sum())
    valid[2*h:]=False
    valid[:,2*w:]=False
    require(np.isin(rows[valid],np.arange(len(view['draws']))).all(),'Unexpected UE owner index')
    rgb=(np.frombuffer(output,'<u4').reshape(HEIGHT,WIDTH)&0xffffff)!=0
    active=rgb[y:y+h,x:x+w]
    require(active.sum()==rgb.sum(),'Resolved colour escaped viewport')
    remaining=active.copy()
    rows_out=[]
    for index,draw in enumerate(view['draws']):
        a=assets[draw['owner']]
        ref=next(t for t in assets.values() if t['asset']['content']==a['asset']['content'] and 'positions' in t)
        lo,hi=project(ref,view,draw)
        expected=np.r_[np.maximum(lo[:2],0),np.minimum(hi[:2],[2*w,2*h])]
        hit=valid&(rows==index)
        sy,sx=np.nonzero(hit)
        item=dict(owner=draw['owner'],model=a['asset']['model'],samples=len(sx))
        if np.any(expected[:2]>=expected[2:]):
            require(not len(sx),'Offscreen owner reached active image')
            item.update(outside=True)
        else:
            require(len(sx)>0,'Projected ship missing from depth')
            actual=np.array([sx.min(),sy.min(),sx.max()+1,sy.max()+1])
            reference=actual
            depths=d[hit]
            if isolated and draw['owner'] in isolated:
                raw=unpack(isolated[draw['owner']].read_bytes())
                alone=np.frombuffer(raw,'<f4').reshape(d.shape)
                mask,item['occlusion']=check_occlusion(view,alone,d,rows,index)
                dy,dx=np.nonzero(mask)
                reference=np.array([dx.min(),dy.min(),dx.max()+1,dy.max()+1])
                depths=alone[mask]
            delta=float(np.abs(reference-expected).max())
            if delta>2.5 and len(ref.get('indices',())) in range(3,769) and 'occlusion' not in item:
                item['matched_centres']=tiny_footprint(projected_vertices(ref,view,draw),
                                                       ref['corners'],ref['indices'],hit)
            require((delta<=2.5 or 'matched_centres' in item) and depths.min()>=lo[2]-2 and depths.max()<=hi[2]+2,
                    f"Projected owner or depth mismatch at frame {view['frame']}, owner {draw['owner']}")
            left,top,right,bottom=actual
            window=np.s_[max(0,top//2-1):(bottom+1)//2+1,max(0,left//2-1):(right+1)//2+1]
            count=int(active[window].sum())
            require(count>0,'Ship missing from AA output')
            remaining[window]=False
            item.update(outside=False,edge_error=round(delta,5),box=actual.tolist(),lit_pixels=count)
        rows_out.append(item)
    require(not remaining.any(),'Unexplained pixels outside projected ships')
    return dict(ships=rows_out,inactive_samples=full-int(valid.sum()))

def inventory(folder):
    defs=folder/'definitions'
    files=[folder/'scene.json',*defs.iterdir()]
    require(all(p.resolve()==p and p.is_file() for p in files),'Unexpected world input')
    return {p.name:source.sha(p) for p in files}

def inventory_files(folder):
    files=list(folder.iterdir())
    require(all(p.resolve()==p and p.is_file() for p in files),'Unexpected offline file')
    return {p.name:source.sha(p) for p in files}


def launch(defs,out,*,backdrop=False,damage=None):
    args=[str(stage_world.HOST),'-game','-RenderOffscreen','-unattended','-nosound','-NoSplash',
          '-NoCrashDialog','-NoWrite','-nop4','-SFCDiagnostics','-SFCWorldReplay','-windowed',
          '-ResX=1280','-ResY=800',f'-UserDir={source.LAB/"user"}','-SFCWorldBackdrop' if backdrop else f'-SFCAppearance={source.PROFILE}',
          f'-SFCOutput={out}',f'-SFCDefinitionDirectory={defs}']
    if damage is not None:
        require(not backdrop and damage.is_file() and damage.resolve()==damage,'Invalid damage input')
        args.append(f'-SFCWorldDamage={damage}')
    code=subprocess.run(args,env=environment(),cwd=source.LAB,timeout=140,
                        creationflags=subprocess.CREATE_NO_WINDOW).returncode
    if (out/'rejected.txt').is_file():
        with (out/'rejected.txt').open('rb') as failure:
            raise ValueError(f"UE rejected the world: {failure.read(700)!r}")
    return code


def run(folder,include_ordnance=True,*,matched=False):
    from PIL import Image
    require(folder.parent==source.LAB and folder.resolve()==folder and not folder.exists(),
            'Use a fresh world proof directory')
    source.preflight(520*1024**2)
    host=stage_world.verify()
    helper=source.sha(RESOLVE)
    frames=source.VIEWS
    if include_ordnance or matched:
        import world_ordnance
        frames=sorted(set(source.VIEWS+world_ordnance.EXTRA))
    data=source.prepare(folder,frames)
    if include_ordnance:
        world_ordnance.extend(folder,data)
    before=inventory(folder)
    defs=folder/'definitions'
    views=data['views']
    out=folder/'planes'
    out.mkdir()
    code=launch(defs,out)
    outcome(code,{p.name for p in out.iterdir()},views)
    require(all(p.resolve()==p and p.is_file() and p.stat().st_size<=BYTES+65536 for p in out.iterdir()),
            'Unexpected readback file')
    assets={a['owner_epoch']:a for a in (json.loads((defs/name).read_bytes()) for name in data['definitions'])}
    first_mission={p['owner'] for v in views if v['mission']==1 for p in v['draws']}
    report=[]
    image_dir=folder/'images'
    image_dir.mkdir()
    with geometry(assets) as header:
        for v in views:
            name=f"scene-{v['scene']}"
            attempts=receipt(v,(out/(name+'.txt')).read_text(encoding='utf8'),len(first_mission) if v['mission']==2 else 0)
            planes=[unpack((out/f'{name}.{ext}.z').read_bytes()) for ext in ('bgra','depth','ids')]
            pixels=resolve(header,assets,v,planes)
            stats=check_pixels(v,assets,planes,pixels)
            image=image_dir/f"frame-{v['frame']:04}.png"
            Image.frombytes('RGB',(WIDTH,HEIGHT),pixels,'raw','BGRX').save(image)
            report.append(dict(frame=v['frame'],scene=v['scene'],mission=v['mission'],viewport=v['viewport'],
                               attempts=attempts,png=source.sha(image),**stats))
    require(inventory(folder)==before and stage_world.verify()==host and source.sha(RESOLVE)==helper
            and source.sha(source.PROFILE)==source.PROFILE_SHA,'World proof inputs changed')
    source.preflight()
    summary=dict(host=host,resolve=helper,inputs=before,
                 planes={p.name:source.sha(p) for p in sorted(out.iterdir())},results=report)
    with (folder/'verified.json').open('x',encoding='utf8') as f:
        json.dump(summary,f,indent=2)
    print(folder,len(report),'calibrated UE ship views verified')

if __name__=='__main__':
    if (len(sys.argv) not in (2,3) or (len(sys.argv)==3 and sys.argv[2] not in ('--ships-only','--matched-control'))
            or not re.fullmatch('trial-[0-9]{3}',sys.argv[1])):
        raise SystemExit('Usage: render_world.py trial-NNN [--ships-only | --matched-control] (new trial number)')
    run(source.LAB/sys.argv[1],len(sys.argv)==2,matched='--matched-control' in sys.argv)
