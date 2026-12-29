"""Development v2 worker. Build a verified candidate without touching v1 selection."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from contextlib import ExitStack
import threading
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
sys.path[:0]=[str(Path(__file__).resolve().parent),str(ROOT/'src/rendering/ue'),str(ROOT/'src/assets'),str(ROOT/'src/runtime')]
import damage_library as lib
import damage_identity as mod
from damage_projection import METRES_PER_UNIT
from damage_resources import PAIRS

BASE=ROOT/'artifacts/ue-foundation/data/curved-layouts'
RESERVE=64*1024*1024


def output(label,wrapper=None):
    if not label.isascii() or not label.replace('-','').replace('_','').isalnum():
        raise ValueError('Invalid library label')
    base=BASE
    if wrapper is not None:
        from enhancement_store import Library, local
        base=local(Library(wrapper).wrapper,'data/curved-layouts')
    path=lib.safe(base/('v2-'+label))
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


def worker(game,directory,request,cache=None,scratch=None):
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
        address,size=atlas_payload(game,directory,geometry,request['profile'],request['family'],sha,layout,scratch)
        if artwork(game)!=request['images']:
            raise ValueError('Changed artwork')
        return dict(atlas=address,size=size,seconds=time.monotonic()-start)
    if cache is not None:
        cache.bind((request['source'],request['lod'],request['family'],
                    lib.digest(lib.encode([request['profile'],request['images']]))))
    if 'cards' in request:
        import damage_selection as selection
        from damage_surface_preparation import SurfacePreparation
        from card_placement import Unsupported
        profile=request['profile']
        pack=selection.cards.Pack(Path(request['cards']),SurfacePreparation(profile)._feather)
        pack.placement=selection.lookup.DIRECT
        if selection.binding_key(request,pack)!=request['binding']:
            raise ValueError('Changed damage card footprint')
        charts=[]
        try:
            selection.bind(directory,request,geometry,pack,profile,Path(request['stop']),
                           cache=cache,winning=charts)
        except Unsupported as exc:
            return dict(unsupported=str(exc))
        data=selection.fallback_charts(charts,pack,len(geometry.polygons))
    else:
        with tempfile.TemporaryDirectory(dir=scratch or directory) as work:
            data=library_layout.generate(game,work,geometry,request['profile'],request['variant'],
                                         request['family'],request['images'],cache=cache)
    payload=lib.encode(dict(data,schema=lib.SCHEMA,key=key))
    reserve(directory,len(payload))
    sha=lib.store(directory,payload)
    lib.read_layout(directory,key,sha,len(geometry.polygons))
    return dict(sha=sha,seconds=time.monotonic()-start,cpu=time.process_time(),
                peak_bytes=peak_memory(),size=len(payload),charts=len(data['charts']),
                residual=data['residual'])


def emit(**fields):
    print(json.dumps(fields),flush=True)


def available_memory():
    if os.name!='nt':
        return None
    fields=(ctypes.c_uint64*8)()
    fields[0]=ctypes.sizeof(fields)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(fields)):
        return min(fields[2],fields[4])  # available physical and commit bytes
    return None


def worker_count(free):
    if free is not None and free<1024**3:
        raise MemoryError('Low memory. Close other applications and resume preparation.')
    return 2 if free is not None and free>=6*1024**3 else 1


def schedule(names,job):
    """Keep the queue bounded. Join in input order regardless of finish order."""
    names=list(names)
    results=[None]*len(names)
    pending={}
    abort=threading.Event()
    next_job=0
    with ThreadPoolExecutor(max_workers=worker_count(available_memory())) as pool:
        try:
            while next_job<len(names) or pending:
                limit=worker_count(available_memory())
                while len(pending)<limit and next_job<len(names):
                    pending[pool.submit(job,names[next_job],abort)]=next_job
                    next_job+=1
                for done in wait(pending,return_when=FIRST_COMPLETED).done:
                    results[pending.pop(done)]=done.result()
        finally:
            abort.set()
            for task in pending:
                task.cancel()
    return results


class HullWorker:
    """Lazily open one process per cold hull. Never wait on a blocked pipe at cancellation."""
    def __init__(self,args,directory,stop,abort):
        self.args,self.directory,self.stop,self.abort=args,directory,stop,abort
        self.child=None
        self.cpu_only=os.environ.get('SFC_DAMAGE_CPU_ONLY')=='1'
        self.stack=ExitStack()

    def __enter__(self):
        return self

    def __exit__(self,*exc):
        try:
            if self.child is not None and self.child.poll() is None:
                if exc[0] is None:
                    self.child.stdin.close()
                    try:
                        self.child.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        pass
                if self.child.poll() is None:
                    self.child.kill()
                    self.child.wait()
        finally:
            self.stack.close()

    def check(self):
        if self.abort.is_set() or self.stop.exists():
            raise InterruptedError('Cancelled')
        worker_count(available_memory())

    def start(self):
        args=self.args
        scratch=self.stack.enter_context(tempfile.TemporaryDirectory(dir=self.directory))
        self.err=self.stack.enter_context(tempfile.TemporaryFile(dir=scratch))
        self.io=self.stack.enter_context(ThreadPoolExecutor(max_workers=1))
        env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',
                 TMP=scratch,TEMP=scratch)
        if self.cpu_only:
            env['SFC_DAMAGE_CPU_ONLY']='1'
        command=[sys.executable,'-I','-B','-X','utf8',str(Path(__file__).resolve()),'--stream',
                 '--game',str(args.game),'--label',args.label]
        if getattr(args,'wrapper',None):
            command.extend(['--wrapper',str(args.wrapper)])
        self.child=self.stack.enter_context(subprocess.Popen(command,stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=self.err,env=env,bufsize=0))

    def call(self,req):
        try:
            return self._request(req)
        except (BrokenPipeError,ChildProcessError):
            self.check()
            if self.cpu_only:
                raise
            # A native driver failure can terminate the child before Python
            # sees an exception. Retry only the unfinished request once.
            self.cpu_only=True
            self.__exit__(ChildProcessError,None,None)
            self.child=None
            return self._request(req)

    def _request(self,req):
        self.check()
        if self.child is None:
            self.start()
        req=dict(req,reuse=getattr(self.args,'variants',1)>1 and not req['family']
                 and worker_count(available_memory())==2)
        def exchange():
            data=memoryview(lib.encode(req)+b'\n')
            while data:
                n=self.child.stdin.write(data)
                if not n:
                    raise BrokenPipeError('Hull worker input closed')
                data=data[n:]
            return self.child.stdout.readline()
        task=self.io.submit(exchange)
        while not task.done():
            self.check()
            wait([task],timeout=.2)
        self.check()
        data=task.result()
        if not data:
            self.err.seek(0)
            raise ChildProcessError(self.err.read().decode(errors='replace')[-600:] or 'Hull worker exited')
        return json.loads(data)


def run_one(args,directory,request,stop):
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',
             TMP=str(directory),TEMP=str(directory))
    command=[sys.executable,'-I','-B','-X','utf8',str(Path(__file__).resolve()),'--worker','--game',str(args.game),
             '--label',args.label]
    if getattr(args,'wrapper',None):
        command.extend(['--wrapper',str(args.wrapper)])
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


def atlas_payload(game,directory,g,profile,family,sha,layout,scratch=None):
    import library_atlas as atlas
    import damage_lookup as lookup
    import layout_inputs as rc
    from damage_resources import manifest
    import numpy as np
    with tempfile.TemporaryDirectory(dir=scratch or directory) as work:
        rc.initialize_art(lib.encode(profile),manifest(game,work))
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


def prepare(args,directory,*,families=None,stop=None,progress=None,custom=None):
    report=progress or emit
    import damage_lookup as lookup
    if not args.models or not args.profile or args.reserve<0:
        raise ValueError('Supply a profile and model paths')
    profile=json.loads(args.profile.read_bytes())
    images=artwork(args.game)
    stop=stop or directory/('cancel-'+uuid4().hex)
    if progress is None:
        report(state='start',cancel=str(stop),total=len(args.models))
    rows=[]
    rejected=[]
    files={}
    validated={}
    lock=threading.Lock()
    completed=0
    def report(**item):
        with lock:
            if item['state']=='model':
                item['completed']=completed
            (progress or emit)(**item)
    def publish(path,data):
        with lock:
            lib.atomic(path,data)
    def job(name,abort):
        nonlocal completed
        with HullWorker(args,directory,stop,abort) as session:
            result=hull(name,session)
        with lock:
            completed+=1
        return result
    def hull(name,session):
        rows,rejected,files,validated=[],[],{},{}
        family=args.family if families is None else families[name]
        if stop.exists():
            raise InterruptedError('Cancelled')
        report(state='model',path=name,total=len(args.models))
        try:
            raw=source(args.game,name)
            geometries=mod.read(raw)
        except (ValueError,FileNotFoundError) as exc:
            rejected.append(name)
            report(state='unsupported',path=name,reason=str(exc))
            return rows,rejected,files,validated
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
            if custom is not None and not family:
                pack,status=custom
                row=dict(key=key)
                binding=lookup.binding_key(row,pack)
                saved=lib.safe(directory/('card-fallback-v1-'+binding))
                result='reused'
                try:
                    lookup.read_binding(directory,row,pack,faces)
                    # Older libraries have an independently built stock layout.
                    if not saved.exists() and checkpoint.exists():
                        saved=checkpoint
                    with saved.open('rb') as stream:
                        prior=lib.checked(stream.read(65).decode('ascii'))
                    lib.read_layout(directory,key,prior,faces)
                except (FileNotFoundError,ValueError,KeyError,TypeError,IndexError):
                    reserve(directory,args.reserve)
                    report(state='placing',path=name,lod=lod,variant=variant)
                    response=session.call(dict(path=name,source=file_sha,lod=lod,key=key,
                        images=images,profile=profile,family=family,variant=variant,
                        cards=str(args.pack.absolute()),binding=binding,stop=str(stop)))
                    if 'unsupported' in response:
                        result=None
                        report(state='unsupported',path=name,lod=lod,variant=variant,
                               reason=response['unsupported']+'. Using SFC damage.')
                    else:
                        result='mapped'
                        lookup.read_binding(directory,row,pack,faces)
                        lib.read_layout(directory,key,response['sha'],faces)
                        saved=lib.safe(directory/('card-fallback-v1-'+binding))
                        publish(saved,response['sha'].encode('ascii'))
                        report(state='built',path=name,lod=lod,variant=variant,**response)
                with lock:
                    status[name,lod,variant]=result
                if result:
                    checkpoint=saved
            try:
                with checkpoint.open('rb') as stream:
                    sha=lib.checked(stream.read(65).decode('ascii'))
                lib.read_layout(directory,key,sha,faces)
                if custom is None or family or result!='mapped':
                    report(state='reuse',path=name,lod=lod,variant=variant)
            except (FileNotFoundError,ValueError,KeyError,TypeError,IndexError):
                reserve(directory,args.reserve)
                req=dict(path=name,source=file_sha,lod=lod,key=key,images=images,
                         profile=profile,family=family,variant=variant)
                report(state='building',path=name,lod=lod,variant=variant)
                result=session.call(req)
                if 'unsupported' in result:
                    rejected.append(name)
                    report(state='unsupported',path=name,lod=lod,variant=variant,reason=result['unsupported'])
                    continue
                sha=result['sha']
                lib.read_layout(directory,key,sha,faces)
                publish(checkpoint,sha.encode('ascii'))
                report(state='built',path=name,lod=lod,variant=variant,**result)
            link=lib.safe(directory/('atlas2-'+sha))
            try:
                with link.open('rb') as stream:
                    token=stream.read(66)
                if token==overflow_token(sha):
                    rejected.append(name)
                    report(state='unsupported',path=name,lod=lod,variant=variant,reason='Atlas overflow',cached=True)
                    continue
                address=lib.checked(token.decode('ascii'))
                lookup.read(directory,sha,faces,address)
            except (FileNotFoundError,ValueError):
                report(state='rasterizing',path=name,lod=lod,variant=variant)
                req=dict(path=name,source=file_sha,lod=lod,key=key,images=images,
                         profile=profile,family=family,variant=variant,layout=sha)
                result=session.call(req)
                if 'unsupported' in result:
                    if result['unsupported']=='Atlas overflow':
                        publish(link,overflow_token(sha))
                    rejected.append(name)
                    report(state='unsupported',path=name,lod=lod,variant=variant,reason=result['unsupported'])
                    continue
                address=result['atlas']
                lookup.read(directory,sha,faces,address)
                publish(link,address.encode('ascii'))
                report(state='rasterized',path=name,lod=lod,variant=variant,**result)
            validated[key,sha,address]=faces
            rows.append(lib.entry(name,file_sha,lod,family,variant,key,sha,address))
        return rows,rejected,files,validated

    for batch,bad,digests,checks in schedule(args.models,job):
        rows.extend(batch)
        rejected.extend(bad)
        files.update(digests)
        validated.update(checks)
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
    report(state='complete',completed=len(args.models),entries=len(rows),unsupported=len(set(rejected)))
    return marker,profile,images,files,set(rejected)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game',type=Path,required=True)
    p.add_argument('--profile',type=Path)
    p.add_argument('--label',default='candidate')
    p.add_argument('--wrapper',type=Path)
    p.add_argument('--family',type=int,choices=range(3),default=0)
    p.add_argument('--variant',type=int,default=0)
    p.add_argument('--variants',type=int,choices=range(1,5),default=1)
    p.add_argument('--reserve',type=int,default=0,help='Additional free bytes required')
    p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('--stream',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('models',nargs='*')
    args=p.parse_args()
    directory=output(args.label,args.wrapper)
    if args.worker or args.stream:
        import damage_acceleration
        cache=None
        if args.stream and worker_count(available_memory())==2:
            damage_acceleration.enable()
        for line in (sys.stdin if args.stream else [sys.stdin.read()]):
            request=json.loads(line)
            if args.stream and request.get('reuse'):
                if cache is None:
                    import library_layout
                    cache=library_layout.VariantGeometry()
            else:
                cache=None
            try:
                result=worker(args.game,directory,request,cache,
                              tempfile.gettempdir() if args.stream else None)
                emit(**result,compute=damage_acceleration.status())
            except ValueError as exc:
                cache=None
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
