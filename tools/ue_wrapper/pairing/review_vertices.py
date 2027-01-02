"""Independent synthetic Device3 application vs. its observed D3D11 triangles, offline only."""
import argparse
from collections import Counter
import gzip
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess

import layer_receipt
import layer_survey
import stage_layers as lab
from stage_present import sha
import translated_review as ref

HEADER=struct.Struct('<7IiI')
VERTEX=struct.Struct('<4fII2f')


def quad(x,y,w,h,z,colour):
    # Independent pre-translation inputs of paired_translated.cpp.
    return [VERTEX.pack(x+(w if i&1 else 0),y+(h if i&2 else 0),z,1,colour,0,0,0)
            for i in (0,1,2,2,1,3)]


def scene(view,mode):
    a=quad(2,2,50,41,.85,0xff306018)
    b=quad(5.25+4*view,5.5,36,36,.5,0xffc82020)
    start=a if mode==1 else b+a if mode==9 else a+b
    return (start+quad(2,9,50,23,.65,0xff101060)+quad(22,15,20,20,.25,0xff1830c0)
            +quad(2,23,53,16,.45,0x80402080)+quad(60,0,3,4,.01,0xff604020))


def compare(draws,expected):
    actual=[v for draw in draws for v in draw]
    if actual!=expected:
        raise ValueError('Translated vertex sequence differs from source')


def verify_fixture(folder,*,ships=False):
    prefix='mesh-' if ships else 'vertex-'
    if folder.parent!=lab.LAB or not re.fullmatch(prefix+'[0-9]{8}-[0-9]{6}-[0-9]{6}',folder.name):
        raise ValueError('Use a fresh isolated vertex proof folder')
    parent=layer_receipt.verify()['offscreen']
    expected=json.loads((lab.LAB/parent/'result.json').read_bytes())['inputs']
    inputs=json.loads((folder/'inputs.json').read_text(encoding='utf-8-sig'))
    shared=['dxgi.dll','DDraw.dll','D3DImm.dll','dgVoodoo.conf']
    addons={'Vertices.addon32'}
    if not ships:
        shared+=['translated.exe','Split.addon32']
        addons.add('Split.addon32')
    for name in shared:
        if sha(folder/name)!=expected[name].lower():
            raise ValueError('Changed reference binary')
        inputs[name]=expected[name]
    compiled=[lab.ROOT/'tests/paired_vertex_probe.cpp',lab.HERE/'verify_vertices.ps1',
              folder/'Vertices.addon32',folder/'ReShade.before.ini']
    if ships:
        compiled+=[lab.ROOT/'tests/paired_ship_submit.cpp',folder/'ships.exe']
    for path in compiled:
        if sha(path)!=inputs[path.name].lower():
            raise ValueError('Changed proof input')
    if (sha(folder/'ReShade.ini')!=sha(folder/'ReShade.before.ini') or
            {f.name for f in folder.glob('*.addon32')}!=addons):
        raise ValueError('Changed test configuration')
    return parent,inputs


def run(folder):
    parent,inputs=verify_fixture(folder)
    bus=layer_survey.Survey()
    try:
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        env.update(SFC_PAIR_LAYER_BUS=bus.name,SFC_VERTEX_LAB='1')
        with (folder/'trace.txt').open('xb') as out,(folder/'error.txt').open('xb') as err:
            with subprocess.Popen([str(folder/'translated.exe')],cwd=folder,env=env,stdout=out,stderr=err,
                                  creationflags=subprocess.CREATE_NO_WINDOW) as child:
                try:
                    rc=child.wait(timeout=45)
                except subprocess.TimeoutExpired:
                    child.kill()
                    raise
        if rc:
            raise ValueError((folder/'error.txt').read_text(errors='replace')[-500:])
        route=bus.collect(folder,child.pid,[],fixture=True)
    finally:
        bus.close()
    if (route['discarded'] or route['other_thread_events'] or route['records']!=324
            or route['complete_to_buffer'] or route['paired_route']!=324):
        raise ValueError('Incomplete observer sequence')
    raw=folder/'scenes.bin'
    with raw.open('rb') as stream:
        comparison=ref.review(stream)
    with raw.open('rb') as src,gzip.open(folder/'scenes.bin.gz','xb',compresslevel=4) as dst:
        shutil.copyfileobj(src,dst)
    with gzip.open(folder/'scenes.bin.gz','rb') as stream:
        if ref.review(stream)!=comparison:
            raise ValueError('Compressed scene mismatch')
    raw.unlink()  # Generated scratch stream only, retained and verified in compressed form.
    lab.freeze(folder/'source.json',dict(parent=parent,inputs=inputs,comparison=comparison,callbacks=route,
                                        vertices=sha(folder/'vertices.bin'),can_replace=False))


def review(folder):
    info=layer_receipt.recorded(folder,'source.json',offscreen=True)
    if sha(folder/'vertices.bin')!=info['vertices']:
        raise ValueError('Changed vertex evidence')
    with gzip.open(folder/'scenes.bin.gz','rb') as raw:
        control=ref.review(raw)
    if control!=info['comparison'] or control['renders']!=324:
        raise ValueError('Changed independent references')
    counts=Counter()
    with gzip.open(folder/'scenes.bin.gz','rb') as raw,(folder/'vertices.bin').open('rb') as stream:
        if raw.read(8)!=b'SFC51RT4':
            raise ValueError('Expected paired scene ledger')
        for number in range(324):
            mode=number%len(ref.MODES)
            if mode<2:
                raw.read(64*48*4)
            view,hud,m,mask,issued,rejected,n=ref.ROW.unpack(raw.read(ref.ROW.size))
            steps=list(ref.ROW.iter_unpack(raw.read(ref.ROW.size*n)))
            if mode>=7:
                raw.read(ref.SPANS.size)
            raw.read(ref.FRAME*(2 if mode<2 else 4))
            draws=[]
            for step,op,num,*tail in steps:
                if op!=2:
                    continue
                counts['draws']+=1
                ordinal,num_seen,stride,width,vo,io,start,base,first=HEADER.unpack(stream.read(HEADER.size))
                if (ordinal!=counts['draws'] or num!=num_seen or stride!=VERTEX.size or width not in (2,4)):
                    raise ValueError(f'Unexpected vertex layout {ordinal=} {num_seen=} {stride=} {width=}')
                counts['nonzero_offsets']+=int(bool(vo or io or start or base or first))
                draws.append([stream.read(stride) for i in range(num)])
                counts['vertices']+=num
            compare(draws,scene(view,mode))
            counts['scenes']+=1
            if mode>=7:
                counts['merged' if len(draws[0])==12 else 'split']+=1
            if mode in (8,9):
                try:
                    compare(draws,scene(view,17-mode))
                except ValueError:
                    counts['swapped_distinct']+=1
                else:
                    raise ValueError('Equal-count owner swap escaped detection')
        if stream.read(1) or raw.read(1):
            raise ValueError('Trailing evidence')
    return dict(counts=counts,can_replace=False,scope='Known synthetic application only. Synchronous diagnostic.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--run',action='store_true')
    args=parser.parse_args()
    if args.run:
        run(args.folder.resolve())
    print(json.dumps(review(args.folder)))
