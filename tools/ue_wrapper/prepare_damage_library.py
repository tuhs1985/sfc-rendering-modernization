"""Development v2 worker. Build a verified candidate without touching v1 selection."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src/rendering/ue'),str(ROOT/'src/assets')]
import damage_library as lib
import damage_identity as mod
from damage_projection import METRES_PER_UNIT
from damage_resources import PAIRS

BASE=ROOT/'artifacts/ue-foundation/data/curved-layouts'
RESERVE=64*1024*1024


def output(label):
    if not label.isascii() or not label.replace('-','').replace('_','').isalnum():
        raise ValueError('Invalid library label')
    path=lib.safe(BASE/('v2-'+label))
    path.mkdir(parents=True,exist_ok=True)
    return lib.safe(path)


def artwork(game):
    return [lib.digest(lib.safe(game/'Assets/Textures'/n).read_bytes())
            for pair in PAIRS for n in pair]


def source(game,name):
    alias=lib.alias(name)
    if not alias.startswith('assets/models/'):
        raise ValueError('Model outside Assets/Models')
    path=lib.safe(game/alias)
    return path.read_bytes()


def reserve(directory,amount):
    if shutil.disk_usage(directory).free < RESERVE+amount:
        raise OSError('Insufficient space for damage preparation')


def peak_memory():
    if os.name!='nt':
        return None
    fields=(ctypes.c_size_t*12)()
    fields[0]=ctypes.sizeof(fields)
    ok=ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(fields),ctypes.sizeof(fields))
    return fields[1] if ok else None


def worker(game,directory,request):
    import library_layout
    start=time.monotonic()
    raw=source(game,request['path'])
    if lib.digest(raw)!=request['source']:
        raise ValueError('Model changed during preparation')
    geometry=mod.read(raw)[request['lod']]
    key=lib.layout_key(geometry,request['lod'],METRES_PER_UNIT,request['family'],
                       request['images'],request['variant'],request['profile'])
    if key!=request['key'] or artwork(game)!=request['images']:
        raise ValueError('Stale request')
    if 'layout' in request:
        sha=request['layout']
        layout=lib.read_layout(directory,key,sha,len(geometry.polygons))
        address,size=atlas_payload(game,directory,geometry,request['profile'],request['family'],sha,layout)
        if artwork(game)!=request['images']:
            raise ValueError('Changed artwork')
        return dict(atlas=address,size=size,seconds=time.monotonic()-start)
    with tempfile.TemporaryDirectory(dir=directory) as work:
        data=library_layout.generate(game,work,geometry,request['profile'],request['variant'],
                                     request['family'],request['images'])
    payload=lib.encode(dict(data,schema=lib.SCHEMA,key=key))
    reserve(directory,len(payload))
    sha=lib.store(directory,payload)
    lib.read_layout(directory,key,sha,len(geometry.polygons))
    return dict(sha=sha,seconds=time.monotonic()-start,cpu=time.process_time(),
                peak_bytes=peak_memory(),size=len(payload),charts=len(data['charts']),
                residual=data['residual'])


def emit(**fields):
    print(json.dumps(fields),flush=True)


def run_one(args,directory,request,stop):
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',
             TMP=str(directory),TEMP=str(directory))
    command=[sys.executable,'-B',str(Path(__file__).resolve()),'--worker','--game',str(args.game),
             '--label',args.label]
    with subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,env=env) as child:
        try:
            pending=lib.encode(request)
            while True:
                if stop.exists():
                    raise InterruptedError('Cancelled')
                try:
                    out,err=child.communicate(input=pending,timeout=.2)
                    break
                except subprocess.TimeoutExpired:
                    pending=None
            if child.returncode:
                raise RuntimeError(err.decode(errors='replace')[-600:])
            return json.loads(out)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()


def atlas_payload(game,directory,g,profile,family,sha,layout):
    import library_atlas as atlas
    import damage_lookup as lookup
    import roster_census as rc
    import numpy as np
    with tempfile.TemporaryDirectory(dir=directory) as work:
        rc.initialize_art(lib.encode(profile),rc.manifest(game,work))
    masks=rc.masks[:,:,3*family:3*family+3]
    indices=[[g.corners[start+i][0] for i in range(3)] for _,start in g.polygons]
    xyz=np.asarray(g.points)[indices]*METRES_PER_UNIT
    span=np.ptp(xyz,axis=(0,1)).max()
    density=min(16.,2./lib.scar_factor(span,family))
    tex,corners=atlas.build(xyz,layout,density,atlas.guarded_support(masks,rc.q.sample),fit=True)
    raw=lookup.encode(sha,tex,corners)
    lookup.decode(raw,sha,len(g.polygons))
    reserve(directory,len(raw))
    address=lib.digest(raw)
    lib.atomic(directory/(address+'.atlas'),raw)
    return address,len(raw)


def overflow_token(sha,policy='1024x4096-half-step05-v1'):
    # Only deterministic exhaustion of every allowed packing rate is reusable.
    return b'!'+lib.digest(lib.encode([lib.checked(sha),policy])).encode('ascii')


def prepare(args,directory,*,families=None,stop=None):
    import damage_lookup as lookup
    if not args.models or not args.profile or args.reserve<0:
        raise ValueError('Supply a profile and model paths')
    profile=json.loads(args.profile.read_bytes())
    images=artwork(args.game)
    stop=stop or directory/('cancel-'+uuid4().hex)
    emit(state='start',cancel=str(stop),total=len(args.models))
    rows=[]
    rejected=[]
    files={}
    validated={}
    for index,name in enumerate(args.models):
        family=args.family if families is None else families[name]
        if stop.exists():
            raise InterruptedError('Cancelled')
        emit(state='model',path=name,completed=index,total=len(args.models))
        try:
            raw=source(args.game,name)
            geometries=mod.read(raw)
        except (ValueError,FileNotFoundError) as exc:
            rejected.append(name)
            emit(state='unsupported',path=name,reason=str(exc))
            continue
        file_sha=lib.digest(raw)
        files[name]=file_sha
        count=getattr(args,'variants',1) if family==0 else 1
        for lod,g,variant in ((i,geometry,args.variant+offset)
                              for i,geometry in enumerate(geometries) for offset in range(count)):
            if stop.exists():
                raise InterruptedError('Cancelled')
            key=lib.layout_key(g,lod,METRES_PER_UNIT,family,images,variant,profile)
            checkpoint=lib.safe(directory/('done-'+key))
            faces=len(g.polygons)
            try:
                with checkpoint.open('rb') as stream:
                    sha=lib.checked(stream.read(65).decode('ascii'))
                lib.read_layout(directory,key,sha,faces)
                emit(state='reuse',path=name,lod=lod)
            except (FileNotFoundError,ValueError,KeyError,TypeError,IndexError):
                reserve(directory,args.reserve)
                req=dict(path=name,source=file_sha,lod=lod,key=key,images=images,
                         profile=profile,family=family,variant=variant)
                emit(state='building',path=name,lod=lod)
                result=run_one(args,directory,req,stop)
                if 'unsupported' in result:
                    rejected.append(name)
                    emit(state='unsupported',path=name,lod=lod,reason=result['unsupported'])
                    continue
                sha=result['sha']
                lib.read_layout(directory,key,sha,faces)
                lib.atomic(checkpoint,sha.encode('ascii'))
                emit(state='built',path=name,lod=lod,**result)
            link=lib.safe(directory/('atlas2-'+sha))
            try:
                with link.open('rb') as stream:
                    token=stream.read(66)
                if token==overflow_token(sha):
                    rejected.append(name)
                    emit(state='unsupported',path=name,lod=lod,reason='Atlas overflow',cached=True)
                    continue
                address=lib.checked(token.decode('ascii'))
                lookup.read(directory,sha,faces,address)
            except (FileNotFoundError,ValueError):
                emit(state='rasterizing',path=name,lod=lod)
                req=dict(path=name,source=file_sha,lod=lod,key=key,images=images,
                         profile=profile,family=family,variant=variant,layout=sha)
                result=run_one(args,directory,req,stop)
                if 'unsupported' in result:
                    if result['unsupported']=='Atlas overflow':
                        lib.atomic(link,overflow_token(sha))
                    rejected.append(name)
                    emit(state='unsupported',path=name,lod=lod,reason=result['unsupported'])
                    continue
                address=result['atlas']
                lookup.read(directory,sha,faces,address)
                lib.atomic(link,address.encode('ascii'))
                emit(state='rasterized',path=name,lod=lod,**result)
            validated[key,sha,address]=faces
            rows.append(lib.entry(name,file_sha,lod,family,variant,key,sha,address))
    if not rows:
        raise ValueError('No usable entries')
    reserve(directory,args.reserve+len(rows)*1024)
    marker=lib.index(directory,rows)
    if (artwork(args.game)!=images or json.loads(args.profile.read_bytes())!=profile or
        any(lib.digest(source(args.game,k))!=v for k,v in files.items())):
        raise ValueError('Inputs changed before publication')
    for (key,sha,address),faces in validated.items():
        lookup.read(directory,sha,faces,address)
        lib.read_layout(directory,key,sha,faces)
    if stop.exists():
        raise InterruptedError('Cancelled')
    lib.atomic(directory/'candidate.json',lib.encode(marker))
    emit(state='complete',completed=len(args.models),entries=len(rows),unsupported=len(set(rejected)))
    return marker,profile,images,files,set(rejected)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game',type=Path,required=True)
    p.add_argument('--profile',type=Path)
    p.add_argument('--label',default='candidate')
    p.add_argument('--family',type=int,choices=range(3),default=0)
    p.add_argument('--variant',type=int,default=0)
    p.add_argument('--reserve',type=int,default=0,help='Additional free bytes required')
    p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('models',nargs='*')
    args=p.parse_args()
    directory=output(args.label)
    if args.worker:
        try:
            emit(**worker(args.game,directory,json.load(sys.stdin)))
        except ValueError as exc:
            if str(exc) not in ('No supported placements','No supported charts','Invalid hull span',
                                    'Oversized atlas face','Atlas overflow','Empty atlas','Atlas tag overflow'):
                raise
            emit(unsupported=str(exc))
    else:
        prepare(args,directory)


if __name__=='__main__':
    try:
        main()
    except InterruptedError:
        emit(state='cancelled')
        sys.exit(2)
