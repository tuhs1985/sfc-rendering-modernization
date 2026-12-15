"""Offline chart surgery. Original mapping is immutable. No UE publication."""
from collections import deque
from dataclasses import dataclass
import numpy as np
from damage_contacts import transfer


def reuse_ok(action, joint, repeated, kept, preserved):
    """Prefer continuous, detailed remaps after the low-reuse search is exhausted."""
    excess = max(repeated)
    return excess <= .08 or (action == "remap" and joint and excess <= .45
                             and min(kept) >= .90 and preserved >= .90)


@dataclass
class Repair:
    uv: dict
    remapped: set
    unsafe: set
    cuts: np.ndarray


def fade(points,lines,width):
    if width<=0:
        raise ValueError('Invalid feather width')
    distance=np.full(len(points),width**2)
    for p,q in lines:
        line=q-p
        t=np.clip((points-p)@line/max(line@line,1e-18),0,1)
        delta=points-p-t[:,None]*line
        distance=np.minimum(distance,(delta*delta).sum(1))
    x=np.sqrt(distance)/width
    return x*x*(3-2*x)


def risk(shape,uv,tile):
    e=shape[:,1:]-shape[:,:1]
    s=np.linalg.svd(np.linalg.pinv(e)@(uv[:,1:]-uv[:,:1])*tile,compute_uv=False)
    return np.maximum.reduce([s[:,0],1/np.maximum(s[:,1],1e-12),
                              s[:,0]/np.maximum(s[:,1],1e-12)])


def side(line,triangle):
    delta=line[1]-line[0]
    return (triangle.mean(0)-line[0])@[-delta[1],delta[0]]


def compatible(u,v,a,d):
    line=a@u
    return np.max(abs(line-d@v))<1e-7 and side(line,u)*side(line,v)<0


def compromised(labels,distortion,painted):
    bad=set()
    for label in np.unique(labels):
        region=labels==label
        if painted[region & (distortion>2)].sum()>.5*painted[region].sum():
            bad.add(int(label))
    if not np.any((~np.isin(labels,list(bad)))&(painted>0)):
        return set()
    return bad


def recover(skin,source,tile,remap=True,pigment=None,expand=(),entry=0):
    ids=list(source)
    cost=dict(zip(ids,risk(skin.xyz[ids],np.array(list(source.values())),tile)))
    unsafe={i for i in ids if not cost[i]<=2}
    for i in ids:
        for j,a,d,_ in skin.graph[i]:
            if i<j and j in source and not compatible(source[i],source[j],a,d):
                unsafe.add(max((i,j),key=lambda f:(cost[f],f)))
    if expand:
        unsafe.update(i for i in ids if skin.labels[i] in expand)
    uv={i:source[i] for i in ids if i not in unsafe}
    changed=set()
    # A single painted entry per connected unsafe patch prevents disconnected
    # projections arriving from competing sides of the same thin shell.
    pending=set(unsafe) if remap else set()
    todo=deque()
    entries=set()
    while pending:
        queue=[min(pending)]
        pending.remove(queue[0])
        options=[]
        for j in queue:
            for i,d,a,_ in skin.graph[j]:
                if i in pending:
                    pending.remove(i)
                    queue.append(i)
                if i not in uv:
                    continue
                line=a@uv[i]
                strength=pigment(line) if pigment else 1.
                if strength<=.005:
                    continue
                rank=(strength*np.linalg.norm(line[1]-line[0]),-cost[i],i,j)
                options.append(rank)
        if options:
            best=sorted(options,reverse=True)[entry%len(options)]
            entries.add(best[2:])
            todo.append(best[2])
    while todo:
        i=todo.popleft()
        for j,a,d,_ in skin.graph[i]:
            if j not in unsafe or j in uv:
                continue
            if i not in changed and (i,j) not in entries:
                continue
            line=a@uv[i]
            if pigment and pigment(line)<=.005:
                continue
            candidate=transfer(skin.xyz[j],d,line,tile)
            if side(line,candidate)*side(line,uv[i])>0:
                axis=line[1]-line[0]
                normal=np.array([-axis[1],axis[0]])/np.linalg.norm(axis)
                candidate-=2*np.outer((candidate-line[0])@normal,normal)
            if risk(skin.xyz[[j]],candidate[None],tile)[0]>2:
                continue
            uv[j]=candidate
            changed.add(j)
            todo.append(j)
    cuts=[]
    for i in uv:
        for j,a,d,_ in skin.graph[i]:
            if j in uv:
                if j<i or compatible(uv[i],uv[j],a,d):
                    continue
            elif j not in unsafe and i not in changed:
                continue
            cuts.append(a@skin.xyz[i])
    return Repair(uv,changed,unsafe,np.asarray(cuts).reshape(-1,2,3))


def alternatives(skin,patch,center):
    """Try rigid turns around the nearest retained point. Protect new boundaries."""
    if not patch.uv:
        return
    candidates=[]
    cuts=list(patch.cuts)
    for i,uv in patch.uv.items():
        for v,p in zip(uv,skin.xyz[i]):
            candidates.append((np.linalg.norm(p-center),v))
        for j,a,_,_ in skin.graph[i]:
            if j not in patch.uv:
                cuts.append(a@skin.xyz[i])
    pivot=min(candidates,key=lambda item:item[0])[1]
    for degrees in (90,-90,180):
        rad=np.deg2rad(degrees)
        c,s=np.cos(rad),np.sin(rad)
        uv={f:(u-pivot)@np.array([[c,-s],[s,c]])+pivot for f,u in patch.uv.items()}
        yield degrees,Repair(uv,patch.remapped,patch.unsafe,np.asarray(cuts).reshape(-1,2,3))


def retention(xyz,uv,masks,cuts,width,repeat=False):
    """Union of source pigment reaching the mesh after feathering, once per texel."""
    height,size=masks.shape[:2]
    xy=uv*[size,height]-.5
    low=np.maximum(0,np.ceil(xy.min(1)).astype(int))
    high=np.minimum([size-1,height-1],np.floor(xy.max(1)).astype(int))
    out=np.zeros((height,size))
    locations=[]
    pixels=[]
    for i in np.flatnonzero((high>=low).all(1)):
        u,v=low[i]
        end,top=high[i]
        if not masks[v:top+1,u:end+1].any():
            continue
        y,x=np.mgrid[v:top+1,u:end+1]
        mat=xy[i,1:]-xy[i,0]
        if abs(np.linalg.det(mat))<1e-14:
            continue
        w=(np.stack([x,y],-1)-xy[i,0])@np.linalg.inv(mat)
        w=np.dstack([1-w.sum(-1),w])
        inside=w.min(-1)>=-1e-8
        locations.append(w[inside]@xyz[i])
        pixels.append(y[inside]*size+x[inside])
    total=np.zeros_like(out)
    if locations:
        coords=np.concatenate(locations)
        indices=np.concatenate(pixels)
        weights=fade(coords,cuts,width)
        np.maximum.at(out.ravel(),indices,weights)
        if repeat:
            # Adjacent faces may both contain a sample exactly on their common line.
            _,first=np.unique(np.column_stack((indices,coords.round(6))),axis=0,return_index=True)
            np.add.at(total.ravel(),indices[first],weights[first])
    def fraction(field):
        return (field[...,None]*masks).sum((0,1))/np.maximum(masks.sum((0,1)),1e-12)
    if repeat:
        return fraction(out),fraction(np.maximum(total-out,0))
    return fraction(out)


def crosses(skin,patch,faces,sample,width):
    i,j=faces
    if not {i,j}.issubset(patch.uv):
        return False
    for n,a,d,_ in skin.graph[i]:
        if n!=j:
            continue
        left,right=patch.uv[i],patch.uv[j]
        if not compatible(left,right,a,d):
            continue
        edge=np.linspace(a[0],a[1],129)
        keep=fade(edge@skin.xyz[i],patch.cuts,width)
        pigment=np.minimum(sample(edge@left),sample(np.linspace(d[0],d[1],129)@right))
        if np.all((pigment*keep[:,None]).max(0)>.05):
            return True
    return False


def slender(skin,tile):
    """Long shared edges relative to adjacent heights, at separated positions."""
    xyz=skin.xyz
    double=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)
    pool=[]
    for i,links in skin.graph.items():
        for j,a,d,cross in links:
            if j<=i or cross:
                continue
            p,q=a@xyz[i]
            length=np.linalg.norm(p-q)
            if length<tile*.03:
                continue
            score=length**2/max(double[i]+double[j],1e-10)
            pool.append((score,(p+q)/2,(length,i,j,a,d)))
    selected=[]
    for score,point,edge in sorted(pool,key=lambda e:-e[0]):
        if all(np.linalg.norm(point-p)>=tile*.3 for p,_ in selected):
            selected.append((point,edge))
        if len(selected)==3:
            break
    return [((n,),[edge]) for n,(_,edge) in enumerate(selected)]
