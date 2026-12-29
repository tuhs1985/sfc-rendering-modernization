"""3Y replay. Compile only in an isolated copy of the interior AA lab."""
import argparse
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from check_internal_smaa import setup, shared_geometry, packet, run, unpack

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT/'artifacts'
LAB = ART/'ue-interior-lab'
CASES = {'match': (ART/'rim26/match', ART/'rim26/match'),
         'bright': (ART/'rim26', ART/'rim26'),
         'aft': (ART/'ue-motion-lab', LAB/'aft'),
         'bow': (LAB/'bow', LAB/'forward')}


def replay(case, out, ticks, bench, guarded):
    lab, data = CASES[case]
    args = SimpleNamespace(exe=out/'inside.exe', lab=lab)
    if b'ship_interior_aa.hlsl' not in args.exe.read_bytes():
        raise ValueError('Rebuild replay with file-based shader loading')
    rim = case in ('match', 'bright')
    with shared_geometry(lab) as (header, scene), tempfile.TemporaryDirectory(dir=out) as tmp:
        temp = Path(tmp)
        setup(ROOT.parent/'SFC-Remix-Return-Test/reshade-shaders', temp)
        shader = temp/'ship_interior_aa.hlsl'
        original = shader.read_text()
        anchor = 'result=lerp(current.rgb,result,amount);'
        if original.count(anchor) != 1:
            raise ValueError('Adaptive source changed')
        trial = original.replace(anchor, anchor+'\n'+(ROOT/'tests/ue_depth_blend.hlsl').read_text())
        if guarded:
            trial = original
            out = out/'guarded'
            out.mkdir(exist_ok=True)
        shader.write_text(trial)
        for tick in ticks:
            pose = header+packet(lab, scene, tick)
            if bench:
                for i in (0,1,1,0,0,1):
                    args.exe = temp.parent/('guard.exe' if guarded and i else 'inside.exe')
                    shader.write_text(trial if i else original)
                    rows = run(args,temp,pose,200,tick,110,'time6')
                    memory = next(int(x.split()[1]) for x in rows if x.startswith('bytes '))
                    start = next(k for k,r in enumerate(rows) if r.startswith('bytes '))+1
                    times = np.array([r.split() for r in rows[start:start+48]],float)
                    if times.shape != (48,2):
                        raise ValueError('Incomplete GPU timestamps')
                    print(case,tick,i,memory,*np.median(times,axis=0),flush=True)
                continue
            stress = not rim and tick in (64,69)
            if guarded:
                args.exe = temp.parent/'guard.exe'
            for scale in ([200] if rim else [200,150]):
                name = 'd3d' if rim else 'large-' if scale == 200 else 'internal-'
                with np.load(data/f'{name}{tick}.npz') as ref:
                    packed, control = ref['packed'], ref['adaptive']
                    # Use today's donor tie rule for both sides. The archived
                    # shader could round diagonal ties differently at 2x.
                    if guarded and scale==200:
                        args.exe = temp.parent/'inside.exe'
                        run(args,temp,pose,scale,tick,110,'verify')
                        cp, control = unpack(temp/'adaptive.bin')
                        np.testing.assert_array_equal(cp,packed)
                        base, bends = [unpack(temp/(m+'.bin'))[1] for m in ('base','creases')]
                        args.exe = temp.parent/'guard.exe'
                    else:
                        base, bends = ref['base'],ref['creases']
                    for level in ([110,101] if stress else [110]):
                        lines = run(args,temp,pose,scale,tick,level,'stress' if stress else 'verify')
                        if stress and sum(x.startswith('layers,') for x in lines)!=14:
                            raise ValueError('Missing layer cases')
                        p, rgb = unpack(temp/'adaptive.bin')
                        np.testing.assert_array_equal(p,packed)
                        np.testing.assert_array_equal(unpack(temp/'base.bin')[1],base)
                        np.testing.assert_array_equal(unpack(temp/'creases.bin')[1],bends)
                        if level == 110:
                            first = rgb
                        else:
                            np.testing.assert_array_equal(first,rgb)
                    changed = np.any(rgb!=control,1)
                    if guarded and np.any(changed & ((p>>24)!=8)):
                        raise ValueError(('Boundary colour changed',tick,scale,np.unique(p[changed]>>24,return_counts=True)))
                    if guarded and scale==150:
                        np.testing.assert_array_equal(rgb,control)
                        np.savez_compressed(out/f'{case}-{scale}-{tick}',i=np.where(changed)[0],rgb=rgb[changed])
                        print(case,scale,tick,len(p),'unchanged',flush=True)
                        continue
                    if not changed.any():
                        raise ValueError('Candidate had no effect')
                    shifted = np.any(control!=ref['adaptive'],1)
                    np.savez_compressed(out/f'{case}-{scale}-{tick}',i=np.where(changed)[0],rgb=rgb[changed],
                                        idx=np.where(shifted)[0],control=control[shifted])
                    print(case,scale,tick,len(p),changed.sum(),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case',choices=CASES)
    parser.add_argument('--bench',action='store_true')
    parser.add_argument('--guarded',action='store_true')
    parser.add_argument('--ticks',type=int,nargs='+')
    options = parser.parse_args()
    folder = ART/'rim28/replay'
    folder.mkdir(parents=True,exist_ok=True)
    replay(options.case,folder,options.ticks or range(64,68 if options.case in ('match','bright') else 80),options.bench,options.guarded)
