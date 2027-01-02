"""Private hardware proof. No SFC instance or live observer used by this test."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zlib

from operation_trace import Survey,read,demand,unpack,frames,OPS
from stage_operations import BUILD,ROOT,HERE,preflight,sha,layer_receipt,stage_present,freeze

BIN=BUILD.parent/'hal'
SOURCE=ROOT/'tests/paired_translated.cpp'
RECORD=struct.Struct('<12I6Q6I')
CONTROLS=['full','plain','selective','hidden','stale','missing','dependent','clipped','swapped','after']
SAMPLES=64*48*8*8
PLANE=64*48*2
TRIALS=len(CONTROLS)*9
EXTENT=8+TRIALS*(RECORD.size+2*PLANE+2*SAMPLES)


def includes():
    text=SOURCE.read_text(encoding='utf8')
    marker='int main() try {\n'
    a,b=text.split(marker)
    return {'hal_helpers.inc':a[a.index('void check(HRESULT'):],
            'hal_setup.inc':b[:b.index('    auto obtain=module?')]}


def stage():
    layer_receipt.verify()
    demand(BIN.resolve()==BIN,'Unexpected GPU experiment path')
    BIN.mkdir(exist_ok=True,parents=True)
    for name,data in includes().items():
        (BIN/name).write_text(data,encoding='utf8')


@contextmanager
def gpu_samples(folder,enable):
    """Best-effort clock context. Never require a vendor utility or change power policy."""
    exe=shutil.which('nvidia-smi.exe') if enable else None
    if not exe:
        yield
        return
    with (folder/'gpu.csv').open('xb') as samples:
        cmd=[exe,'--query-gpu=timestamp,index,pstate,clocks.gr,utilization.gpu,memory.free',
             '--format=csv,noheader,nounits','-lms','250']
        try:
            process=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=samples,
                                     stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError:
            yield
            return
        try:
            yield
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=5)


def fixture(binary,headers,payload=None,*,timed=False):
    layer_receipt.verify()
    preflight(96*1024**2)
    for name,data in headers.items():
        demand((binary/name).read_text(encoding='utf8')==data,'Rebuild fixture')
    folder=Path(tempfile.mkdtemp(prefix='test-',dir=binary))
    print(folder,flush=True)
    pins=json.loads((ROOT/'artifacts/engine-pairing/native-control.json').read_bytes())['test']
    test=ROOT.parent/'SFC-Remix-Return-Test'
    for name in ('DDraw.dll','D3DImm.dll','dgVoodoo.conf','dxgi.dll','Split.addon32','translated.exe'):
        src=stage_present.FULL if name=='dxgi.dll' else test/name if name in pins else binary/name
        expected=stage_present.FULL_SHA if name=='dxgi.dll' else pins[name].lower() if name in pins else sha(src)
        demand(sha(src)==expected and not src.is_symlink(),'Different fixture dependency '+name)
        shutil.copyfile(src,folder/name)
        demand(sha(folder/name)==expected,'Bad isolated copy')
    (folder/'ReShade.ini').write_text('[GENERAL]\nNoDebugInfo=1\nNoReloadOnInit=1\n[ADDON]\nAddonPath=.\\\n',encoding='ascii')
    if payload is not None:
        (folder/'ships.bin').write_bytes(payload)
    bus=Survey()
    try:
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        env['SFC_PAIR_LAYER_BUS']=bus.name
        cmd=[str(folder/'translated.exe')]+(['--time'] if timed else [])
        with gpu_samples(folder,timed), subprocess.Popen(cmd,cwd=folder,env=env,
                              stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              creationflags=subprocess.CREATE_NO_WINDOW) as child:
            try:
                log=child.communicate(timeout=60)[0].decode(errors='replace')
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)
                raise
        (folder/'trial.txt').write_text(log,encoding='utf8')
        print(child.returncode,log[-240:])
        expected='Recorded complete 40' if payload is not None else f'Hardware completed {TRIALS} trials'
        if timed:
            expected='Recorded complete 672'
        demand(child.returncode==0 and expected in log,'Incomplete graphics test')
        route=bus.collect(folder,child.pid,[],fixture=True)
        freeze(folder/'route.json',route)
    finally:
        bus.close()
    return folder


def run():
    folder=fixture(BIN,includes())
    check(folder)
    return folder


def divergences(issued,observed,vertices,primitives,clip_input,same):
    """Each converted 565 plane round trip adds two four-vertex strips."""
    demand(issued>=0 and observed>=0 and issued%3==observed%3==0,'Incomplete triangle list')
    problems=[]
    if issued!=observed:
        problems.append('source')
    if vertices!=observed+8 or primitives!=observed//3+4 or clip_input!=primitives:
        problems.append('driver')
    if not same:
        problems.append('samples')
    return problems


def unpack_results(blob):
    demand(0<len(blob)<=EXTENT+65536,'HAL compressed size')
    z=zlib.decompressobj()
    try:
        data=z.decompress(blob,EXTENT+1)
    except zlib.error as exc:
        raise ValueError('Bad HAL compression') from exc
    demand(len(data)==EXTENT and z.eof and not z.unused_data and not z.unconsumed_tail,
           'HAL data missing or extended')
    return data


def results(data):
    demand(len(data)==EXTENT and data[:8]==b'SFCBHAL1','Frame stream identity')
    stride=RECORD.size+2*(PLANE+SAMPLES)
    output=[]
    for i in range(TRIALS):
        start=8+i*stride
        r=RECORD.unpack_from(data,start)
        demand(r[:4]==(i//30,i//10%3,i%10,i+1) and r[4]==6 and r[5],
               'Different epoch or traversal')
        output.append((r,memoryview(data)[start+RECORD.size:start+stride]))
    return output


def evaluate(data,graphics):
    records=results(data)
    device=set()
    distinct=set()
    stats={k:[] for k in CONTROLS}
    evidence=list(frames(graphics))
    demand(len(evidence)==len(records),'Missing offscreen route')
    for i,((r,pixels),commands) in enumerate(zip(records,evidence)):
        view,style,mode,epoch,visited,traversed,calls,indices,omitted,mixed,filtering,edited=r[:12]
        vertices,primitives,vs,ps,clip_in,clip_out,copies,leaks,witnesses,feature,vendor,native=r[12:]
        label=CONTROLS[mode]
        query=mode in (2,3,7,8)
        plain=query or mode==1
        expected=(4,24,18,1) if plain else (6,42,0,0)
        demand((calls,indices,omitted,mixed)==expected and filtering==int(query),
               'Unexpected route, omission or partial admission')
        device.add((feature,vendor))
        demand(vendor and vendor!=0x1414 and feature>=0xa100 and witnesses==1 and vs and ps,
               'Missing hardware statistics')
        demand((copies,leaks)==(int(mode==3),)*2,'Wrong hidden command injection')
        submitted=[e for e in commands if OPS[e.op]=='indexed']
        demand(len(submitted)==native and all(e.a and e.b and e.g==1 and not e.flags for e in submitted),
               'Unverified HAL submissions')
        demand(len([e for e in commands if e.op==1])==2,'Wrong 565 conversion count')
        observed=sum(e.f for e in submitted)
        full_index=i-mode
        original,full=records[full_index]
        reference,only=records[full_index+1]
        demand(original[5]==traversed,'CPU traversal changed')
        demand(only[:PLANE]!=full[:PLANE] and only[-SAMPLES:]!=full[-SAMPLES:],
               'Control and filtered reference do not differ')
        expected_image=only if plain else full
        bad=divergences(indices,observed,vertices,primitives,clip_in,pixels==expected_image)
        demand(bad=={3:['driver'],7:['source'],8:['samples']}.get(mode,[]),
               f'Unexpected divergence for {view}/{style}/{label} at {epoch}: {bad}')
        # Every frame includes a real lock/write/unlock. Validate the XOR
        # rectangle on the actual destination and the no-change store position.
        pre=pixels[:PLANE].cast('H')
        post=pixels[PLANE:2*PLANE].cast('H')
        demand(40<edited==sum(a!=b for a,b in zip(pre,post)) and pre[19*64+42]==post[19*64+42]
               and all((pre[64*y+x]^post[64*y+x])==0x3ff for x in range(12,22) for y in range(32,36)),
               'Wrong 565 edits')
        demand(pixels[2*PLANE:-SAMPLES]!=pixels[-SAMPLES:],'No foreground effect')
        if mode==3:
            demand(ps>reference[15],'The hidden negative did not shade')
        elif mode==7:
            demand(clip_out==reference[17] and ps==reference[15],'Unexpected clipped sample or workload')
        if mode==2:
            distinct.add(hashlib.sha256(pixels).hexdigest())
        stats[label].append(dict(source=indices,translated=observed,primitives=primitives,vs=vs,ps=ps,
                                 clip_out=clip_out,mixed=mixed,changed=edited,failures=bad))
    demand(len(device)==1 and len(distinct)==9,'No destination variation or changed device')
    return dict(trials=len(records),device=next(iter(device)),different_results=len(distinct),
                filtered_matches=9,restored=9,refused=27,driver_leaks=9,source_leaks=9,
                wrong_geometry=9,matched_color_depth_samples=9*64*48*8*2,stats=stats,
                game=False,live_suppression=False,sha256=hashlib.sha256(data).hexdigest())


def validate(folder):
    route=json.loads((folder/'route.json').read_bytes())
    result=read(folder,route)
    demand(result['frames']==result['routes']==route['paired_route']==TRIALS and
           not result['flags'] and not result['unsupported'] and not result['extra_written_dependencies']
           and not result['different_target_draws'] and not result['no_depth_draws'] and
           not result['to_display'] and route['fixture'],'Unaccounted HAL dependencies')
    metadata=json.loads((folder/'graphics-ops.json').read_bytes())
    graphics=unpack((folder/'graphics-ops.z').read_bytes(),metadata['bytes'])
    data=unpack_results((folder/'hal.z').read_bytes())
    return dict(callbacks=result,hardware=evaluate(data,graphics[:metadata['closed']]))


def check(folder):
    original=folder/'hal.bin'
    demand(original.stat().st_size==EXTENT,'Unexpected HAL extent')
    raw=original.read_bytes()
    packed=folder/'hal.z'
    if not packed.exists():
        with packed.open('xb') as f:
            f.write(zlib.compress(raw,level=5))
    demand(unpack_results(packed.read_bytes())==raw,'Hardware archive changed')
    report=validate(folder)
    freeze(folder/'result.json',report)
    demand(json.loads((folder/'result.json').read_bytes())==json.loads(json.dumps(validate(folder))),
           'Evidence review differs after compression')
    # Only retire our own disposable readback after comparing every byte.
    demand(original.resolve()==original and folder.parent==BIN and folder.name.startswith('test-')
           and original.read_bytes()==raw,'Unexpected readback path or contents')
    original.unlink()
    print(json.dumps({k:v for k,v in report['hardware'].items() if k!='stats'}))
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['source','run'])
    args=p.parse_args()
    if args.action=='source':
        stage()
    else:
        run()
