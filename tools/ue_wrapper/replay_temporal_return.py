"""Check paired UE numeric planes and replay actual TAA colours through the x86 compositor."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from audit_temporal_return import ROOT, SHIPS, BASE, read_input
from check_internal_smaa import unpack
from measure_player_return import packet, shared_geometry
from score_internal_smaa import load_frame, receipt, TICKS


def rgb(r):
    return r[:,1].copy().view('u1').reshape(-1,4)[:,:3].astype('i2')


def split(r, w, h, previous, cut):
    idx = r[:,0]&0xffffff
    y,x = divmod(idx,w)
    tags = r[:,0]>>24
    depth = r[:,2].view('<f4')
    owner = np.zeros(w*h,'u1')
    z = np.zeros(w*h,'f4')
    owner[idx],z[idx] = tags,depth
    safe = (x>=2)&(x<w-2)&(y>=2)&(y<h-2)
    for delta in (-2,-1,1,2):
        for step in (1,w):
            pos = (idx.astype('i4')+delta*step).clip(0,w*h-1)
            safe &= (owner[pos]==tags)&(np.abs(z[pos]-depth)<.01*depth)
    interior = np.zeros(w*h,bool)
    interior[idx] = safe
    keep = safe.copy()
    exposed = np.zeros(len(r),bool)
    if previous is None or cut:
        keep[:] = False
    else:
        prev,old,mask = previous
        exposed = (prev[idx]!=0)&(prev[idx]!=tags)
        keep &= (prev[idx]==tags)&mask[idx]&(np.abs(old[idx]-depth)<.01*depth)
    return (owner,z,interior),keep,exposed,~safe


def render(folder, scale, tick, pose, prev, dest):
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        result = subprocess.run([ROOT/'native.exe',folder,str(scale),str(tick),'101','native'],
                                input=pose,cwd=tmp,capture_output=True,timeout=45)
        if result.returncode:
            raise RuntimeError(result.stdout[-400:],result.stderr[-300:])
        packed,colour = unpack(Path(tmp)/'native.bin')
        if not np.array_equal(packed,prev):
            raise ValueError('Native visibility changed')
        return colour


def replay(name, scale):
    source,old = (BASE, SHIPS/'aft') if name=='aft' else (SHIPS/'bow', SHIPS/'forward')
    raw = ROOT/name
    dest = raw/f'replay{scale}'
    dest.mkdir()
    meta = receipt(old, name=='bow')
    w,h = 1920*scale//100,1080*scale//100
    state = None
    with shared_geometry(source) as (header,scene), tempfile.TemporaryDirectory(dir=dest) as tmp:
        work = Path(tmp)
        (work/f'scale{scale}').mkdir()
        for tick in TICKS:
            a,b = read_input(source,scale,tick),read_input(raw,scale,tick)
            if not np.array_equal(a[:,::2],b[:,::2]):
                raise ValueError('Temporal capture changed owners or depth')
            state,keep,_,edge = split(a,w,h,state,tick in (68,69,74,76,78))
            mixed = a.copy()
            mixed[keep,1] = b[keep,1]
            path = work/f'scale{scale}/frame-{tick}.bin'
            packed,baseline = load_frame(old,tick,'internal' if scale==150 else 'large',meta)
            pose = header+packet(source,scene,tick)
            # The native replay accepts raw filenames only. Materialize one
            # verified frame in the existing scratch directory for both paths.
            b.tofile(path)
            taa = render(work,scale,tick,pose,packed,dest)
            mixed.tofile(path)
            guarded = render(work,scale,tick,pose,packed,dest) if keep.any() else baseline[:,0]
            path.unlink()
            edge_delta = (rgb(b)-rgb(a))[edge]
            np.savez(dest/f'{tick}.npz',packed=packed,taa=taa,guarded=guarded,
                     count=len(a),kept=keep.sum(),edge=len(edge_delta),
                     shift=edge_delta.sum(dtype='i8'),edge_abs=np.abs(edge_delta).sum(dtype='i8'))
            print(name,scale,tick,len(a),round(keep.mean(),3),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases',nargs='+')
    for case in parser.parse_args().cases:
        angle,scale = case.split(':')
        replay(angle,int(scale))
