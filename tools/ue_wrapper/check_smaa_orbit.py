"""Move the real FCA nacelle across the saucer in independent offscreen views."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

import numpy as np

from check_internal_smaa import check
from check_smaa import setup, read_input
from measure_player_return import packet, shared_geometry
from qualify_ship_surfaces import BASE
from review_internal_smaa import emit
from sample_internal_reference import capture


def rotate(obj, degrees):
    # Rotate the view around the ship's origin. Keep lighting and model fixed.
    c,s = np.cos(np.deg2rad(degrees)),np.sin(np.deg2rad(degrees))
    delta = np.array([[c,0,s,0],[0,1,0,0],[-s,0,c,0],[0,0,0,1]])
    for frame in obj['frames']:
        model = np.array(frame['model'])
        frame['view'] = (frame['view'] @ model @ delta @ np.linalg.inv(model)).tolist()


def parts(frame, records):
    """FCA-only diagnostic landmarks, never supplied to the filter or the player."""
    p = np.array(frame['projection'])
    depth = records[:,2].view('f4') * (15.89772272/30500)
    index = records[:,0]&0xffffff
    y,x = divmod(index,2880)
    point = np.array([((x+.5)/1440-1)*depth/p[0,0], (1-(y+.5)/810)*depth/p[1,1],
                      -depth, np.ones_like(depth)])
    local = np.linalg.inv(np.array(frame['view'])@frame['model']) @ point
    # These separated volumes select the near engine and the top of the disc.
    # Ignore ambiguous points, including the pylon and fairings.
    tube = (local[0]<-.5)&(local[1]>1.68)&(local[2]>2.3)
    disc = (local[0]>.6)&(local[1]>.95)&(local[1]<1.7)
    if tube.sum()<5000 or disc.sum()<10000:
        raise ValueError('Missing observed parts')
    tag = np.zeros(2880*1620,'u1')
    tag[index[tube]]=1
    tag[index[disc]]=2
    return tag


def orbit(args):
    args.output.mkdir()
    asset = (BASE/'fca/scene.json').read_bytes()
    profile = BASE/'sample16.json'
    fingerprint = hashlib.sha256(profile.read_bytes()).hexdigest()
    previous = None
    changes = []
    digests = set()
    with (args.output/'orbit.jsonl').open('x',encoding='utf-8') as log:
        for n,degrees in enumerate(range(-5,6)):
            with tempfile.TemporaryDirectory(dir=args.output) as temp:
                root = Path(temp)
                obj = json.loads(asset)
                rotate(obj,degrees)
                shutil.copytree(BASE/'fca', root/'fca')
                scene = root/'fca/scene.json'
                scene.write_text(json.dumps(obj,separators=(',',':')),encoding='utf-8')
                capture(args.engine,scene,profile,root,args.output/f'ue-{n}.log',150)
                records = read_input(root,150,64)
                if hashlib.sha256(profile.read_bytes()).hexdigest()!=fingerprint:
                    raise ValueError('Calibration changed')
                labels = parts(obj['frames'][0],records)
                counts = [0,0] if previous is None else [
                    int(((previous==a)&(labels==b)).sum()) for a,b in [(1,2),(2,1)]]
                previous = labels
                changes.append(sum(counts))
                setup(args.source,root)
                case = argparse.Namespace(lab=root,exe=args.exe)
                with shared_geometry(root) as (header,live):
                    row,arrays = check(case,root,header+packet(root,live,64),150,64,101,False)
                if row['digest'] in digests:
                    raise ValueError('Repeated frame')
                digests.add(row['digest'])
                for key in ('base','high','adaptive','creases'):
                    emit(args.output/f'{n}-{key}.png',arrays['packed'],arrays[key])
                row.update(degrees=degrees, nacelle_to_saucer=counts[0], saucer_to_nacelle=counts[1],
                           source=hashlib.sha256(records.tobytes()).hexdigest(), profile=fingerprint)
                print(json.dumps(row),file=log,flush=True)
                print(n,degrees,counts,row['digest'][:12],flush=True)
    if not sum(changes):
        raise ValueError('Did not observe a real same-owner crossing')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('engine','source','exe','output'):
        p.add_argument(name,type=lambda v: Path(v).resolve())
    orbit(p.parse_args())
