"""Offline Device3 experiment for the observed WORK texture preparation bursts.

Only burst order and viewport shapes come from the recording. The synthetic
art, screen tiles, typed packets, repeated uses and updates are test inputs.
"""
import argparse
import configparser
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import zlib

import hardware_operations as hal
from operation_trace import demand
from stage_operations import freeze, preflight, ROOT, sha

FULL,PLAIN,EARLY,KEEP,LOST,WRONG=range(6)
MODES=('full','reference','source','preserve','dropped','wrong_range')
BURSTS=23
WARM,EDIT,REVEAL,AGAIN=range(BURSTS,BURSTS+4)
COUNT=116
LAYOUT=struct.Struct('<4I')
RECORD=struct.Struct('<12I')
SAMPLES=64*48*8
RAW=(SAMPLES*8+RECORD.size)*(AGAIN+1)*len(MODES)
FIELDS='visited accepted indices attempted callbacks conversions linked dropped submitted primitives vendor invocations'
IDENTITY='4b66eba88b6f3ea24500736143dadb03be348b96227b9f850e2447a41f9a8b5b'
LAB=hal.BIN.parent/'routes'
BUILD=LAB/'reuse'
SOURCE=ROOT/'tests/exclusive_texture_reuse.cpp'
CONFIG=b'[GENERAL]\r\nNoDebugInfo=1\r\nNoReloadOnInit=1\r\n[ADDON]\r\nAddonPath=.\\\r\n'
INPUTS=('DDraw.dll','D3DImm.dll','dgVoodoo.conf','dxgi.dll')


def schedule(report):
    """Pin only the exercise. Never give the test child a path into game data."""
    order={}
    layout=[]
    for t in report['textures']['targets']:
        group=order.setdefault(t['produced'][0],len(order))
        # Assign a deliberately artificial whole-world test case to these 21
        # items. All remaining first uses mix a world tile with a UI tile.
        solo=int(next(iter(t['positions'])).startswith('candidate_'))
        layout.append(LAYOUT.pack(group,*t['viewport'],solo))
    data=b''.join(layout)
    demand(len(layout)==COUNT and len(order)==BURSTS and
           hashlib.sha256(data).hexdigest()==IDENTITY,'Wrong schedule')
    return data


def verify_counts(row,total,solo,mode,*,reuse=False,edit=False,deferred=0):
    """Derive acceptance and executed primitives independently from the fixture recipe."""
    early=mode in (PLAIN,EARLY)
    n=total-solo if early else total
    indices=6*total if reuse else 6*(total-solo if early else 2*total-solo)
    remaining=indices if mode==FULL else 6*(total-solo)
    expected=dict(visited=total,accepted=n,callbacks=n,indices=indices,
                  attempted=indices,submitted=remaining)
    for k,v in expected.items():
        demand(row[k]==v,f'Wrong {k}: {row[k]} vs {v}')
    converted=row['conversions']
    dropped=total if edit and mode==LOST else 0
    demand(converted==row['linked'] and dropped==row['dropped'],'Lost texture link')
    required=(deferred if early else 0) if reuse else (total-solo if early else total)
    demand(converted==required,'Unexpected offscreen work')
    demand(row['primitives']==remaining//3+2*(converted-dropped),'Independent GPU work disagrees')


def prepare():
    preflight(96*1024**2)
    hal.layer_receipt.verify()
    demand(BUILD.resolve()==BUILD,'Unexpected test directory')
    BUILD.mkdir(parents=True,exist_ok=True)
    for name,data in hal.includes().items():
        (BUILD/name).write_text(data,encoding='utf8')


def inputs():
    parent=hal.layer_receipt.verify()['offscreen']
    demand(re.fullmatch(r'translated-\d{8}-\d{6}-\d{6}',parent),'Unexpected parent')
    source=ROOT/'artifacts/engine-pairing/layers'/parent
    pins=json.loads((source/'result.json').read_bytes())['inputs']
    for name in INPUTS:
        demand(sha(source/name)==pins[name].lower(),'Changed parent')
    for name,data in hal.includes().items():
        demand((BUILD/name).read_text(encoding='utf8')==data,'Rebuild fixture setup')
    return source


def test(path):
    demand(path.resolve()==path and path.parent==LAB and path.is_file() and
           path.stat().st_size<=1024**2,'Expected a reviewed route inventory')
    contents=path.read_bytes()
    demand(path.name=='work-001-'+hashlib.sha256(contents).hexdigest()[:12]+'.json',
           'Unexpected route report digest')
    data=schedule(json.loads(contents))
    preflight(96*1024**2)
    source=inputs()
    folder=Path(tempfile.mkdtemp(prefix='test-',dir=BUILD))
    print(folder,flush=True)
    for name in INPUTS+('translated.exe','Split.addon32'):
        src=(source if name in INPUTS else BUILD)/name
        demand(src.resolve()==src,'Unexpected lab input')
        shutil.copyfile(src,folder/name)
        demand(sha(src)==sha(folder/name),'Private copy mismatch')
    (folder/'schedule.bin').write_bytes(data)
    (folder/'ReShade.ini').write_bytes(CONFIG)
    sources=(SOURCE,SOURCE.with_name('paired_sample_readback.h'),SOURCE.with_name('paired_translated.h'),
             hal.SOURCE,Path(__file__),Path(__file__).with_name('build_texture_reuse.ps1'))
    deps={p.name:sha(p) for p in (*sources,*folder.iterdir())}
    freeze(folder/'inputs.json',deps)
    env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
    with (folder/'draws.txt').open('xb') as log:
        proc=subprocess.run([str(folder/'translated.exe')],cwd=folder,env=env,timeout=120,
                            stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    demand(proc.returncode==0,'See private draws.txt. Status '+str(proc.returncode))
    samples=folder/'samples.bin'
    demand(samples.stat().st_size==RAW,'Incomplete readback')
    raw=samples.read_bytes()
    packed=folder/'samples.z'
    with packed.open('xb') as dst:
        dst.write(zlib.compress(raw))
    demand(zlib.decompress(packed.read_bytes())==raw==samples.read_bytes(),'Sample archive mismatch')
    samples.unlink()  # This run's verified, redundant private scratch file only.
    return folder


def compressed(folder):
    import numpy as np
    archive=folder/'samples.z'
    demand(archive.is_file() and archive.resolve()==archive and
           0<archive.stat().st_size<2*RAW,'Unexpected archive')
    stream=zlib.decompressobj()
    data=stream.decompress(archive.read_bytes(),RAW+1)
    demand(len(data)==RAW and stream.eof and not stream.unused_data and not stream.unconsumed_tail,
           'Partial or trailing samples')
    types=np.dtype([('stats','<u4',12),('pixels','<u4',(48,64,8,2))])
    rows=np.frombuffer(data,types).reshape(len(MODES),AGAIN+1)
    return rows['stats'],rows['pixels'],hashlib.sha256(data).hexdigest()


def pixels(frames):
    import numpy as np
    diff=np.count_nonzero(frames!=frames[PLAIN],axis=(2,3,4))
    demand(not np.any(diff[[EARLY,KEEP]]),'Source or retained output changed')
    demand(not np.any(diff[FULL,[WARM,REVEAL,AGAIN]]) and
           np.all(diff[FULL,:BURSTS].sum(axis=0)>0) and np.all(diff[FULL,EDIT]>0),
           'Missing independent world or reuse control')
    demand(np.array_equal(frames[PLAIN,REVEAL],frames[PLAIN,AGAIN]) and
           np.array_equal(frames[LOST,REVEAL],frames[PLAIN,WARM]) and
           np.array_equal(frames[LOST,AGAIN],frames[PLAIN,WARM]) and
           not np.any(diff[LOST,:REVEAL]) and np.all(diff[LOST,REVEAL:,0]>0) and
           not np.any(diff[LOST,:,1]),'Version loss control did not isolate a stale colour')
    demand(np.all(diff[WRONG,:BURSTS].sum(axis=0)>0) and not np.any(diff[WRONG,BURSTS:]),
           'Same-count wrong-side control failed')
    # Interior sample well away from coverage and UV boundaries. Require both
    # the update and an untouched, non-background sample on every tile.
    original,updated=frames[PLAIN,WARM],frames[PLAIN,REVEAL]
    colours=set()
    for i in range(COUNT):
        x,y=2+i%12*5,2+i//12*4
        first=original[y,x,0,0]
        demand(np.all(original[y,x,:,0]==first) and np.all(updated[y,x,:,0]!=first)
               and np.all(original[y,x+2,:,0]==first) and np.all(updated[y,x+2,:,0]==first)
               and np.all(original[y,x,:,1]!=original[47,63,0,1]),'Missing tile or partial update')
        colours.add(int(first))
    demand(len(colours)==COUNT,'An input aliased another tile')
    return dict(tiles=len(colours),pairs_per_mode=(AGAIN+1)*SAMPLES,
                pre_scene_differences=diff[EARLY].sum(axis=0).tolist(),
                preserve_differences=diff[KEEP].sum(axis=0).tolist(),
                stale_differences=diff[LOST,REVEAL:].tolist(),
                wrong_range_differences=diff[WRONG].sum(axis=0).tolist())


def review(folder):
    demand(folder.resolve()==folder and folder.parent==BUILD,'Unexpected result folder')
    pins=json.loads((folder/'inputs.json').read_bytes())
    source=inputs()
    demand(all(pins[name]==sha(source/name) for name in INPUTS),'Mismatched translation stack')
    demand(sha(Path(__file__).with_name('build_texture_reuse.ps1'))==pins['build_texture_reuse.ps1'],
           'Changed build recipe')
    # ReShade fills in defaults on exit. Pin the exact bytes supplied to the
    # child and independently verify that its local copy kept the active keys.
    config=configparser.ConfigParser(interpolation=None)
    config.read(folder/'ReShade.ini',encoding='utf-8-sig')
    demand(pins['ReShade.ini']==hashlib.sha256(CONFIG).hexdigest()
           and config['ADDON']['AddonPath']=='.\\' and config['GENERAL']['NoDebugInfo']=='1'
           and config['GENERAL']['NoReloadOnInit']=='1','Wrong isolated configuration')
    for name in (*INPUTS,'translated.exe','Split.addon32','schedule.bin'):
        demand((folder/name).resolve()==folder/name and sha(folder/name)==pins[name],'Changed test input')
    demand(pins['schedule.bin']==IDENTITY,'Unverified workload')
    for name in ('exclusive_texture_reuse.cpp','paired_sample_readback.h','paired_translated.h',
                 'paired_translated.cpp'):
        demand(sha(ROOT/'tests'/name)==pins[name],'Changed fixture source')
    layout=list(LAYOUT.iter_unpack((folder/'schedule.bin').read_bytes()))
    stats,frames,digest=compressed(folder)
    counts={}
    vendors=set()
    for mode,name in enumerate(MODES):
        first=Counter()
        data=[]
        for phase,values in enumerate(stats[mode]):
            row=dict(zip(FIELDS.split(),values.tolist(),strict=True))
            vendors.add(row['vendor'])
            batch=[r for r in layout if phase>=BURSTS or r[0]==phase]
            solo=sum(r[3] for r in batch) if phase<BURSTS else COUNT if phase==EDIT else 0
            deferred=sum(r[3] for r in layout) if phase==WARM else COUNT if phase==REVEAL else 0
            verify_counts(row,len(batch),solo,mode,reuse=phase in (WARM,REVEAL,AGAIN),
                          edit=phase==EDIT,deferred=deferred)
            demand(bool(row['invocations'])==bool(row['primitives']),'Unexpected shader work')
            if phase<BURSTS:
                first.update(row)
            else:
                data.append(row['conversions']-row['dropped'])
        counts[name]=dict(cold=first['conversions'],after=data,returned=first['accepted'],
                          indices=first['indices'],through=first['submitted'],
                          triangles=first['primitives'])
    demand(len(vendors)==1 and not vendors.intersection({0,0x1414}),'No consistent hardware device')
    report=dict(schedule=IDENTITY,observer=pins['Split.addon32'],application=pins['translated.exe'],
        vendor=next(iter(vendors)),statistics=counts,samples=pixels(frames),raw_sha256=digest,
        graphics_verified='synthetic Device3 client only',suppression_allowed=False)
    dest=folder/'verified.json'
    if not dest.exists():
        freeze(dest,report)
    demand(json.loads(dest.read_bytes())==report,'Prior comparison mismatch')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','run','review'])
    parser.add_argument('name',nargs='?')
    args=parser.parse_args()
    if args.action=='prepare' and not args.name:
        prepare()
    elif args.action=='run' and re.fullmatch(r'work-001-[a-f0-9]{12}\.json',args.name or ''):
        folder=test(LAB/args.name)
        print(json.dumps(review(folder),indent=2))
    elif args.action=='review' and re.fullmatch('test-[a-z0-9_]{8}',args.name or ''):
        print(json.dumps(review(BUILD/args.name),indent=2))
    else:
        parser.error('Provide the route inventory name for run or the isolated test name for review.')
