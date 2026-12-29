"""One worker's installed model list, visibility and artwork inputs."""
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
for name in ("src/assets","src/rendering/ue"):
    sys.path.insert(0,str(ROOT/name))

import numpy as np
from PIL import Image
import layout_topology as w
import layout_sampling as q
from layout_sampling import visible_samples
from damage_projection_alignment import Mesh
from damage_surface_preparation import SurfacePreparation
from damage_resources import PAIRS
from damage_footprint import alpha

STATIONS = {'BASE_STATION','BATTLE_STATION','STARBASE'}


def catalog(lines, fighters):
    rows = [line.split('\t') for line in lines if line.split('\t')[0].strip()]
    col = rows[0].index('Geometry')
    result = defaultdict(list)
    for row in rows[1:]:
        kind = 'fighter' if fighters else row[rows[0].index('Class Type')].strip().upper()
        if kind in {'SPECIAL','NONE','MONSTER','PLANET'}:
            continue
        name = row[col].strip().replace('\\','/').casefold()
        if (not name.startswith('assets/models/') or not name.endswith('.mod')
                or '..' in name.split('/') or ':' in name):
            raise ValueError(f'Invalid roster path {name!r}')
        result[name].append('fighter' if fighters else 'pf' if kind=='PF' else 'station' if kind in STATIONS else 'ship')
    return result


def inventory(game):
    entries = defaultdict(list)
    for file in ('shiplist','ftrlist'):
        rows = (game/'Assets/Specs'/f'{file}.txt').read_text(encoding='cp1252').splitlines()
        for name, kinds in catalog(rows,file=='ftrlist').items():
            entries[name].extend(kinds)
    fighters = {name for name,roles in entries.items() if set(roles)=={'fighter'}}
    entries = {name:[k for k in kinds if k!='fighter'] for name,kinds in entries.items() if name not in fighters}
    disk = {f.relative_to(game).as_posix().casefold():f for f in (game/'Assets/Models').rglob('*.mod')}
    excluded = {name:'break' if name.endswith('_brk.mod') else 'outside roster'
                for name in sorted(disk.keys()-entries.keys())}
    excluded.update({name:'fighter only' for name in sorted(fighters)})
    return entries,excluded


def directions(n):
    for i in range(n):
        t=i*np.pi*(3-np.sqrt(5))
        y=1-(2*i+1)/n
        yield np.array([np.cos(t)*np.sqrt(1-y*y),y,np.sin(t)*np.sqrt(1-y*y)])


def expose(xyz,points,ids,n):
    from damage_acceleration import visibility
    return visibility(xyz,points,ids,n,expose_cpu)


def _expand(count):
    ends=np.cumsum(count)
    rows=np.repeat(np.arange(len(count)),count)
    return rows,np.arange(ends[-1])-(ends-count)[rows]

def expose_cpu(xyz,points,ids,n,r=256):
    """Keep the original 64-unit depth frame. Only XY bucket resolution changes."""
    unseen=np.ones(len(points),bool)
    for v in directions(n):
        idx=np.flatnonzero(unseen)
        if not len(idx):break
        right=np.cross(v,[0,1,0])
        right/=np.linalg.norm(right)
        frame=np.stack([right,np.cross(v,right),v],1)
        b=xyz@frame
        lo=b.min((0,1))
        span=np.ptp(b,axis=(0,1)).max()/64
        b=(b-lo)/span
        pt=(points[idx]@frame-lo)/span
        key=(pt[:,0]*(r/64)).astype(int)*(r+2)+(pt[:,1]*(r/64)).astype(int)
        order=np.argsort(key)
        buckets=np.r_[0,np.cumsum(np.bincount(key,minlength=(r+2)**2))]
        blocked=np.zeros(len(idx),bool)
        low=(b[:,:,:2]*(r/64)).min(1).astype(int)
        hi=(b[:,:,:2]*(r/64)).max(1).astype(int)
        widths=hi[:,0]-low[:,0]+1
        if widths.sum()>2**20:
            return expose_reference(xyz,points,ids,n)
        face,offset=_expand(widths)
        bins=(low[face,0]+offset)*(r+2)
        starts=buckets[bins+low[face,1]]
        count=buckets[bins+hi[face,1]+1]-starts
        if not count.any():continue
        keep=count>0
        count,face,starts=count[keep],face[keep],starts[keep]
        ends=np.cumsum(count)
        a=b[:,0]
        dx,dy,dz=(b[:,1]-a).T
        ex,ey,ez=(b[:,2]-a).T
        det=dx*ey-ex*dy
        # Expand only a bounded slice of projected triangle/sample pairs.
        for start in range(0,ends[-1],65536):
            q=np.arange(start,min(start+65536,ends[-1]))
            left=np.searchsorted(ends,start,side='right')
            right=np.searchsorted(ends,q[-1],side='right')+1
            sizes=count[left:right].copy()
            sizes[0]-=start-(ends[left]-count[left])
            sizes[-1]-=ends[right-1]-q[-1]-1
            col=np.repeat(np.arange(left,right),sizes)
            j=face[col]
            ii=order[starts[col]+q-ends[col]+count[col]]
            valid=(~blocked[ii])&(ids[idx[ii]]!=j)&(abs(det[j])>=1e-12)
            j,ii=j[valid],ii[valid]
            u,w,z=(pt[ii]-a[j]).T
            s=(u*ey[j]-w*ex[j])/det[j]
            t=(w*dx[j]-u*dy[j])/det[j]
            blocked[ii[(s>=0)&(t>=0)&(s+t<=1)&(dz[j]*s+ez[j]*t>z+1e-7)]]=True
        unseen[idx[~blocked]]=False
    return ~unseen


def expose_reference(xyz,points,ids,n):
    # Bin points by projection, then test exact barycentric depth on candidate triangles
    unseen=np.ones(len(points),bool)
    for v in directions(n):
        right=np.cross(v,[0,1,0])
        right/=np.linalg.norm(right)
        frame=np.stack([right,np.cross(v,right),v],1)
        b=xyz@frame
        lo=b.min((0,1))
        span=np.ptp(b,axis=(0,1)).max()/64
        b=(b-lo)/span
        idx=np.flatnonzero(unseen)
        if not len(idx):break
        pt=(points[idx]@frame-lo)/span
        key=pt[:,0].astype(int)*66+pt[:,1].astype(int)
        order=np.argsort(key)
        buckets=np.searchsorted(key[order],np.arange(66*66+1))
        blocked=np.zeros(len(idx),bool)
        low=b[:,:,:2].min(1).astype(int)
        hi=b[:,:,:2].max(1).astype(int)
        for j in range(len(b)):
            x,y=low[j]
            X,Y=hi[j]
            bins=np.arange(x,X+1)*66
            starts=buckets[bins+y]
            ends=buckets[bins+Y+1]
            which=ends>starts
            if not which.any():continue
            ii=order[np.concatenate([np.arange(k,end) for k,end in zip(starts[which],ends[which])])]
            ii=ii[(~blocked[ii])&(ids[idx[ii]]!=j)]
            if not len(ii):continue
            a,d,e=b[j]
            dx,dy,dz=d-a
            ex,ey,ez=e-a
            det=dx*ey-ex*dy
            if abs(det)<1e-12:continue
            u,w,z=(pt[ii]-a).T
            s=(u*ey-w*ex)/det
            t=(w*dx-u*dy)/det
            blocked[ii[(s>=0)&(t>=0)&(s+t<=1)&(dz*s+ez*t>z+1e-7)]]=True
        unseen[idx[~blocked]]=False
    return ~unseen


def initialize_art(profile,art):
    global options, footprint, masks
    config = json.loads(profile)
    options = SurfacePreparation(config).options
    cfg = config['values']
    feather = [cfg[key]/100 for key in ('damage_feather_start_percent','damage_feather_percent')]
    footprint = q.load(art,*feather)
    root = Path(json.loads(art.read_bytes())['root'])
    layers = []
    for name,_ in PAIRS:
        with Image.open(root/name) as image:
            layers.append(alpha(np.asarray(image.convert('RGB')),*feather)/255)
    masks = np.stack(layers,-1)
