"""Development-only MOD census. No Blender, GPU, live capture or layout publication."""
import argparse
from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import time

import numpy as np
import qualify_wrap_skin as w
import qualify_wrap_mapping as q
from check_fca_coverage import visible_samples
from damage_projection_alignment import Mesh
from damage_surface_preparation import SurfacePreparation
from damage_resources import manifest, PAIRS
from damage_footprint import alpha
from damage_surface import build
from PIL import Image

READER_SHA = 'a5534a7595b196de2d613da503b4bc4f33d2b4eed119189894f65f0814617df1'
OUT = w.ROOT / 'artifacts/ue-foundation/roster-census'
from layout_inputs import STATIONS


def reader(path):
    if w.digest(path.read_bytes()) != READER_SHA:
        raise ValueError('Review the updated Blender reader before use')
    spec = importlib.util.spec_from_file_location('mod_format',path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


from layout_inputs import catalog, inventory, directions, expose


def geometry(game,name,module):
    path = (game/name).resolve()
    if not path.is_relative_to((game/'Assets/Models').resolve()):
        raise ValueError('Redirected model')
    raw = path.read_bytes()
    chunks = [(o,n) for tag,o,n in module.inspect(raw) if tag==b'MOD0']
    if not chunks:
        raise ValueError('Missing geometry')
    offset,size = chunks[0]
    obj = module.inspect_geometry(raw[offset+8:offset+8+size])
    faces = [[c['index'] for c in f['corners']] for f in obj['polygons']]
    if not faces or any(len(f)!=3 for f in faces) or not np.isfinite(obj['vertices']).all():
        raise ValueError('Expected finite triangle mesh')
    return Mesh(obj['vertices'],faces),obj,w.digest(raw),len(chunks)


def verify(game,module):
    checks = {}
    for row in json.loads(w.AUDIT.read_bytes())['results']:
        mesh,obj,_,_ = geometry(game,row['model'],module)
        path = w.ROOT/row['packet']
        raw = path.read_bytes()
        if w.digest(raw)!=row['packet_sha256']:
            raise ValueError('Changed packet')
        packet = w.decode_mesh(raw,path.with_suffix('.json').read_bytes())
        corners = [c for poly in obj['polygons'] for c in poly['corners']]
        comparisons = dict(positions=mesh.positions==list(packet['points']),
            materials=[(f['material'],3*i) for i,f in enumerate(obj['polygons'])]==list(packet['polygons']),
            indices=[c['index'] for c in corners]==[c[0] for c in packet['corners']],
            uv=[c['uv'] for c in corners]==[c[2] for c in packet['corners']],
            normals=[struct.unpack_from('<3f',c['raw'],4) for c in corners]==[c[1] for c in packet['corners']])
        checks[row['model']] = comparisons
    return checks


def crossings(xyz,labels):
    """Count component pairs with positive-length transverse intersections."""
    labels = np.asarray(labels)
    low,high = xyz.min(1),xyz.max(1)
    normal = np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    normal /= np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-20)
    order = low[:,0].argsort()
    end = np.searchsorted(low[order,0],high[:,0],side='right')
    result = set()
    for pos,i in enumerate(order):
        js = order[pos+1:end[i]]
        js = js[(labels[js]!=labels[i]) & (high[js]>=low[i]).all(1) & (low[js]<=high[i]).all(1)]
        if not len(js):
            continue
        da = (xyz[i]-xyz[js,:1]) @ normal[js,:,None]
        db = (xyz[js]-xyz[i,0]) @ normal[i]
        ok = (da.min((1,2))<-1e-8)&(da.max((1,2))>1e-8)&(db.min(1)<-1e-8)&(db.max(1)>1e-8)
        for j,left,right in zip(js[ok],da[ok,:,0],db[ok]):
            pair = tuple(sorted((labels[i],labels[j])))
            if pair in result:
                continue
            axis = np.cross(normal[i],normal[j])
            axis /= np.linalg.norm(axis)
            def interval(face,dist):
                p = face@axis
                hits = [p[k]+(p[k-1]-p[k])*dist[k]/(dist[k]-dist[k-1])
                        for k in range(3) if (dist[k]>0)!=(dist[k-1]>0)]
                return min(hits),max(hits)
            a,b = interval(xyz[i],left)
            c,d = interval(xyz[j],right)
            if min(b,d)-max(a,c)>1e-7:
                result.add(pair)
    return len(result)


def peak_mb():
    class Memory(ctypes.Structure):
        _fields_ = [('size',ctypes.c_uint32),('faults',ctypes.c_uint32),
                    ('peak',ctypes.c_size_t),('rest',ctypes.c_size_t*8)]
    if os.name!='nt':
        return None
    memory = Memory()
    memory.size = ctypes.sizeof(memory)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(memory),memory.size):
        raise ctypes.WinError()
    return round(memory.peak/2**20,2)


def initialize(module_path,profile,art):
    global module, options, footprint, masks
    module = reader(module_path)
    initialize_art(profile,art)


def initialize_art(profile,art):
    import layout_inputs as inputs
    global options,footprint,masks
    inputs.initialize_art(profile,art)
    options,footprint,masks=inputs.options,inputs.footprint,inputs.masks


def scan(game,name):
    start = time.perf_counter()
    mesh,_,sha,lods = geometry(game,name,module)
    pts,faces,_ = w.split_fans(mesh.positions,mesh.triangles)
    topology = w.topology(pts,faces)
    xyz = np.asarray(pts)[faces]*w.METRES_PER_UNIT
    cross = np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    area = np.linalg.norm(cross,axis=1)/2
    normal = cross/np.maximum(2*area[:,None],1e-20)
    hinges = [(u[0][0],u[1][0]) for u in w.edges(faces).values() if len(u)==2]
    pairs = np.asarray(hinges,dtype=int).reshape(-1,2)
    angles = np.degrees(np.arccos(np.clip((normal[pairs[:,0]]*normal[pairs[:,1]]).sum(1),-1,1)))
    contacts = crossings(xyz,topology['component_ids'])
    rng = np.random.default_rng(732)
    ids = rng.choice(len(area),12000,p=area/area.sum())
    bary = rng.dirichlet([1,1,1],len(ids))
    points = np.einsum('ij,ijk->ik',bary,xyz[ids])
    exterior = expose(xyz,points,ids,24)
    before = time.perf_counter()
    layout = build(mesh,**options,footprint=footprint)
    done = time.perf_counter()
    uv = np.array(layout.uv,dtype=np.float32).reshape(-1,3,2)
    region = np.array(layout.regions)[::3]
    total = np.zeros(9)
    pixels = 0
    for index,weights in visible_samples(xyz,280,12):
        painted = region[index]>=0
        tex = np.einsum('ij,ijk->ik',weights[painted],uv[index[painted]])
        total += q.sample(masks,tex,region[index[painted]]).sum(0)
        pixels += len(index)
    levels = (100*total/pixels).round(4).reshape(3,3)
    geometry_key = hashlib.sha256()
    for array, dtype in ((mesh.positions,'<f8'),(mesh.triangles,'<u4')):
        geometry_key.update(struct.pack('<Q',len(array)))
        geometry_key.update(np.asarray(array,dtype=dtype).tobytes())
    return dict(path=name,sha256=sha,geometry_key=geometry_key.hexdigest(),
                occupied_triangles=int((region>=0).sum()),rejects=layout.stats.get('reasons',{}),
                lods=lods,triangles=len(faces),
                span_m=np.ptp(xyz,axis=(0,1)).round(3).tolist(),
                area_m2=round(area.sum(),3),reachable_m2=round(area.sum()*exterior.mean(),3),
                components=len(topology['components']),crossing_pairs=contacts,
                open_edges=topology['boundary_edges'],nonmanifold=len(topology['nonmanifold_edges']),
                sharp_edges=int((angles>45).sum()),hinges=len(angles),
                marks=len(layout.placements),sizes_m=layout.stats.get('physical_tile_quantiles_m',[]),
                fits=dict(Counter(round(mark.tile,3) for mark in layout.placements)),
                ship=levels[0].tolist(),station=levels[1].tolist(),organic=levels[2].tolist(),
                layout_s=round(done-before,4),elapsed_s=round(time.perf_counter()-start,4),
                worker_peak_mb=peak_mb())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reader',required=True,type=Path)
    parser.add_argument('--game',required=True,type=Path)
    parser.add_argument('--profile',required=True,type=Path)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--verify-captures',action='store_true')
    args = parser.parse_args()
    game = args.game.resolve()
    if OUT.resolve()!=OUT.absolute() or OUT.resolve().is_relative_to(game):
        raise ValueError('Output must be wrapper-local')
    start = time.perf_counter()
    entries,excluded = inventory(game)
    module = reader(args.reader)
    checks = verify(game,module) if args.verify_captures else {}
    if any(not all(row.values()) for row in checks.values()):
        raise ValueError(f'Captured geometry mismatch {checks}')
    profile = args.profile.read_bytes()
    art = manifest(game,OUT)
    report = dict(art_sha256={name:w.digest((game/'assets/textures'/name).read_bytes()) for name,_ in PAIRS},
                  roster_sha256={name:w.digest((game/'assets/specs'/name).read_bytes()) for name in ('shiplist.txt','ftrlist.txt')},
                  reader_sha256=READER_SHA,profile_sha256=w.digest(profile),
                  workers=args.workers,excluded=excluded,verification=checks,models={})
    os.environ['OPENBLAS_NUM_THREADS']='1'
    with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,
                             initargs=(args.reader,profile,art)) as pool:
        jobs = {pool.submit(scan,game,name):name for name in sorted(entries,key=lambda n:-(game/n).stat().st_size if (game/n).is_file() else 0)}
        for future in as_completed(jobs):
            name = jobs[future]
            try:
                row = future.result()
            except Exception as exc:
                row = dict(error=str(exc))
            row['roles'] = dict(Counter(entries[name]))
            report['models'][name] = row
            report['wall_s'] = round(time.perf_counter()-start,3)
            pending = OUT/'census.pending'
            pending.write_text(json.dumps(report,sort_keys=True,allow_nan=False),encoding='utf-8')
            pending.replace(OUT/'census.json')
            print(len(report['models']),name,row.get('error',row.get('elapsed_s')),flush=True)
    if any('error' in row for row in report['models'].values()):
        raise SystemExit('Review census failures')


if __name__=='__main__':
    main()
