"""Standalone UE 5.8 AtlasProof comparison. Scratch files only, never the source probe."""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile
import shutil

import numpy as np

from artwork import load, transform


def cases(cards):
    for card in cards:
        for turns,mirror in [(0,False),(1,False),(1,True)]:
            sheets=[]
            for level in card['levels']:
                rgba=np.asarray(transform(level['color'],turns,mirror),np.float32)/255
                rgb=np.asarray(transform(level['illumination'],turns,mirror),np.float32)/255
                rough=np.asarray(transform(level['roughness'],turns,mirror),np.float32)/255
                alpha=rgba[:,:,3:4]
                sheets.append((alpha,rgba[:,:,:3]*alpha,rgb[:,:,:3]*alpha,rough[:,:,:1]*alpha))
            # Each dispatch compares coverage, one colour and emission channel, and roughness.
            for c in range(3):
                yield card['id'], turns, mirror, c, np.stack([
                    np.concatenate([a,b[:,:,c:c+1],e[:,:,c:c+1],r],axis=2) for a,b,e,r in sheets])


def write_job(stream,art):
    _,h,w,_=art.shape
    if max(w,h)>512:
        raise ValueError('This exact texel comparison supports cells up to 512 pixels')
    stream.write(struct.pack('<I',48+art.nbytes))
    for i in range(3):
        stream.write(struct.pack('<4I',3+i*w*h,w,h,0))
    stream.write(art.tobytes())
    stream.write(struct.pack('<2I',512,512))
    y,x=np.indices((512,512),dtype=np.float32)
    stream.write(np.stack([(x+.5)/512,(y+.5)/512],axis=2).tobytes())
    xy=np.stack([(x+.5)/w,(y+.5)/h],axis=2)
    coord=np.zeros((512,512,4),dtype='<u2')
    coord[:h,:w,:2]=np.rint(xy[:h,:w]*65535)
    coord[:h,:w,2:]=[65535,1]
    stream.write(coord.tobytes())


def compare(root,pack,probe,editor):
    cards=load(pack)
    jobs=list(cases(cards))
    if len(jobs)>32:
        raise ValueError('Select a pilot with up to three stamps')
    for name in ['AtlasProof.uproject','Binaries/Win64/UnrealEditor.modules','Binaries/Win64/UnrealEditor-AtlasProof.dll']:
        (root/name).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(probe/name,root/name)
    shutil.copytree(probe/'Shaders',root/'Shaders')
    folder=root/'Saved/Atlas/Cards'
    folder.mkdir(parents=True)
    with (folder/'lookup.bin').open('wb') as stream:
        stream.write(struct.pack('<2I',0x324b4c44,len(jobs)))
        for *_,art in jobs:
            write_job(stream,art)
    subprocess.run([editor,root/'AtlasProof.uproject','-run=DamageAtlas','-AllowCommandletRendering',
                    '-unattended','-nop4','-nosound','-NoSplash','-NoAssetRegistryCache','-NoCrashDialog',
                    '-d3d12','-stdout','-CardLookupOnly'],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,
                   check=True,timeout=180)
    log=(root/'Saved/Logs/AtlasProof.log').read_text(errors='replace')
    if 'Engine Version: 5.8.' not in log:
        raise ValueError('Unexpected UE version')
    worst=0
    for i,(key,t,m,c,art) in enumerate(jobs):
        _,h,w,_=art.shape
        samples=np.fromfile(folder/f'lookup-{i}.bin','<f4').reshape(6,512,512,4)
        expected=art[[0,1,2,1,0,2]].copy()
        expected[5]*=[1,1,2,.5]
        error=float(np.abs(samples[:,:h,:w]-expected).max())
        if not np.isfinite(error) or error>0.02 or samples[:,h:].any() or samples[:,:,w:].any():
            raise ValueError((key,t,m,c,error))
        worst=max(worst,error)
    print(f'UE 5.8 D3D12: {len(jobs)} comparisons, six stages, max absolute error {worst:.6f}')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for arg in ('pack','probe','editor'):
        parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    scratch=Path(__file__).resolve().parents[2]/'artifacts/inspector'
    scratch.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        root=Path(tmp)
        try:
            compare(root,args.pack,args.probe,args.editor)
        except Exception:
            if (root/'Saved/Logs/AtlasProof.log').exists():
                print((root/'Saved/Logs/AtlasProof.log').read_text(errors='replace')[-1200:])
            raise
