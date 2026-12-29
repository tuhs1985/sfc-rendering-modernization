"""Offline exposed-subface experiment. Never exports enabled game data."""
from collections import defaultdict, deque
from dataclasses import dataclass
import sys
import numpy as np
import layout_metrics as b
import damage_contacts as c

if __file__.endswith('.py'):
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'artifacts/ue-foundation/damage-benchmark/geometry-lib'))
import shapely as sh


def split(t,lines):
    """Node every cut and boundary together, returning parent barycentric triples."""
    if not len(lines):
        return np.eye(3)[None]
    uv = (np.asarray(lines)-t[0])@np.linalg.pinv(t[1:]-t[0])
    weights = np.concatenate([1-uv.sum(2,keepdims=True),uv],axis=2)
    weights[abs(weights)<1e-10] = 0
    weights /= weights.sum(2,keepdims=True)
    weights = weights.round(10)
    uv = weights[:,:,1:]
    # Node the perimeter explicitly so rounding never leaves a dangling endpoint.
    corners = np.eye(3)
    edges = list(uv)
    # Open shell cuts can end inside the source triangle. Supply local
    # triangulation edges there, never a link to another surface.
    ends,counts = np.unique(weights.reshape(-1,3),axis=0,return_counts=True)
    for point in ends[(counts==1)&(ends.min(1)>1e-10)]:
        for corner in corners[point.argsort()[-2:]]:
            edges.append((point[1:],corner[1:]))
    for i in range(3):
        points = weights[weights[:,:,i]==0]
        points = np.vstack([points,corners[(i+1)%3],corners[(i+2)%3]])
        points = points[np.argsort(points[:,(i+2)%3]),1:]
        edges.extend(zip(points[:-1],points[1:]))
    cells = sh.get_parts(sh.polygonize(sh.get_parts(sh.node(sh.multilinestrings(np.array(edges))))))
    pieces = sh.get_parts(sh.constrained_delaunay_triangles(cells))
    coords = sh.get_coordinates(pieces).reshape(-1,4,2)[:,:3]
    result = np.concatenate([1-coords.sum(2,keepdims=True),coords],axis=2)
    det = np.linalg.det(result)
    result[det<0] = result[det<0,::-1]
    if abs(abs(det).sum()-1)>1e-7 or result.min()<-1e-7:
        raise ValueError('Partition escaped source face')
    return result[abs(det)>1e-13]


@dataclass
class Skin:
    xyz: np.ndarray
    tri: np.ndarray
    parent: np.ndarray
    bary: np.ndarray
    labels: np.ndarray
    graph: dict
    joins: list
    open_edges: int
    cuts: int


def skin(mesh,views=24):
    w = b.rc.w
    pts,faces,_ = w.split_fans(mesh.positions,mesh.triangles)
    labels = np.array(w.topology(pts,faces)['component_ids'])
    xyz = b.xyz_m(mesh)
    cuts = defaultdict(list)
    allowed = set()
    for (i,j),line in c.segments(xyz,np.arange(len(xyz))):
        cuts[i].append(line)
        cuts[j].append(line)
        allowed.add(tuple(sorted((i,j))))
    parts = [split(t,cuts[i]) for i,t in enumerate(xyz)]
    parent = np.repeat(np.arange(len(xyz)),list(map(len,parts)))
    bary = np.concatenate(parts)
    exposed = b.rc.expose(xyz,(bary@xyz[parent]).mean(1),parent,views)
    parent,bary = parent[exposed],bary[exposed]
    parent,bary = conform(xyz,parent,bary,allowed)
    coords = bary@xyz[parent]
    # Vertex coincidence only proposes links. Require a proven edge or crossing.
    _,idx = np.unique(coords.reshape(-1,3).round(6),axis=0,return_inverse=True)
    tri = idx.reshape(-1,3)
    ordinary = {tuple(sorted((uses[0][0],uses[1][0]))) for uses in w.edges(faces).values()
                if len(uses)==2}
    graph = defaultdict(list)
    joins = []
    links = []
    opened = 0
    for edge,uses in w.edges(tri.tolist()).items():
        if len(uses)!=2 or edge[0]==edge[1]:
            opened += len(uses)
            continue
        i,j = (u[0] for u in uses)
        pair = tuple(sorted((parent[i],parent[j])))
        cross = pair in allowed
        if pair[0]!=pair[1] and pair not in (allowed if cross else ordinary):
            opened += 2
            continue
        a,d = [(np.asarray(edge)[:,None]==tri[k]).astype(float) for k in (i,j)]
        if np.max(abs(a@coords[i]-d@coords[j]))>1e-7:
            opened += 2
            continue
        links.extend(zip(3*i+a.argmax(1),3*j+d.argmax(1)))
        graph[i].append((j,a,d,bool(cross)))
        graph[j].append((i,d,a,bool(cross)))
        if cross:
            joins.append((i,j))
    tri = np.asarray(w.components(3*len(coords),links)).reshape(-1,3)
    return Skin(coords,tri,parent,bary,labels[parent],graph,joins,opened,len(allowed))


def fit(tri,xyz,uv,original,tile=1.,iterations=10,signs=None,bounded=False):
    """Alternate area-weighted rigid face fits with shared corner coordinates."""
    faces = list(uv)
    shape = xyz[faces]
    area = np.sqrt(b.areas(shape))
    edges = shape[:,1:]-shape[:,:1]
    u = edges[:,0]/np.linalg.norm(edges[:,0],axis=1)[:,None]
    normal = np.cross(u,edges[:,1])
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    local = edges@np.stack((u,np.cross(normal,u)),axis=2)
    inverse = np.linalg.inv(local)
    gradients = np.concatenate([-inverse.sum(2,keepdims=True),inverse],axis=2)
    vertices,index = np.unique(tri[faces],return_inverse=True)
    index = index.reshape(-1,3)
    if len(vertices)>900:
        raise ValueError('Offline dense fit limit')
    g = gradients*np.sqrt(area)[:,None,None]
    matrix = np.zeros((len(vertices),len(vertices)))
    np.add.at(matrix,(index[:,:,None],index[:,None,:]),g.swapaxes(1,2)@g)
    rhs = np.zeros((len(vertices),2))
    for f,cols,weight in zip(faces,index,area):
        if f in original:
            strength = weight/(.24*tile)**2/3
            matrix[cols,cols] += strength
            rhs[cols] += original[f]*strength
    current = np.array(list(uv.values()))
    orientation = np.sign(np.linalg.det(current[:,1:]-current[:,:1]))
    if signs is not None:
        orientation = np.array([signs[f] for f in faces])
    for _ in range(iterations):
        a,sv,v = np.linalg.svd(gradients@current)
        flipped = np.linalg.det(a@v)*orientation<0
        a[flipped,:,-1] *= -1
        if bounded:
            sv[flipped,1] *= -1
            a *= np.clip(sv[:,None,:]*tile,.65,1.55)
        target = rhs.copy()
        np.add.at(target,index,g.swapaxes(1,2)@(a@v)*np.sqrt(area)[:,None,None]/tile)
        current = np.linalg.solve(matrix,target)[index]
    return dict(zip(faces,current))


def propagate(s,uv,region,tile):
    pending = deque(uv)
    while pending:
        i = pending.popleft()
        for j,a,d,_ in s.graph[i]:
            if j in uv:
                continue
            line = a@uv[i]
            if c.paint(line,region).max()<=.005:
                continue
            chart = c.transfer(s.xyz[j],d,line,tile)
            # The two exposed sides must unfold on opposite sides of the line,
            # even for an inside-out source shell.
            direction = line[1]-line[0]
            side = np.array([-direction[1],direction[0]])/np.linalg.norm(direction)
            if ((chart.mean(0)-line[0])@side)*((uv[i].mean(0)-line[0])@side)>0:
                chart -= 2*np.outer((chart-line[0])@side,side)
            uv[j] = chart
            # Refit before growing another ring.


def assess(s,mark,tile,bounded=False,pin=False,initial_face=None):
    region = mark['region']
    original = {i:s.bary[i]@mark['uv'][f] for i,f in enumerate(s.parent) if f in mark['uv']}
    if initial_face is not None:
        original = {initial_face:original[initial_face]}
    uv = original.copy()
    signs = {}
    for _ in range(32):
        propagate(s,uv,region,tile)
        if len(uv)==len(signs):
            break
        for f,coords in uv.items():
            signs.setdefault(f,np.sign(np.linalg.det(coords[1:]-coords[0])))
        uv = fit(s.tri,s.xyz,uv,original,tile,signs=signs,
                 iterations=30 if bounded else 10,bounded=bounded)
        if pin:
            for f in ([initial_face] if initial_face is not None else np.flatnonzero(s.parent==mark['seed'])):
                anchor = np.linalg.solve(s.bary[f].T,mark['anchor'])
                if min(anchor)>=-1e-7:
                    start,end = anchor@uv[f],anchor@original[f]
                    u,_,v = np.linalg.svd((uv[f]-start).T@(original[f]-end))
                    if np.linalg.det(u@v)<0:
                        u[:,-1] *= -1
                    rotation = u@v
                    uv = {j:(x-start)@rotation+end for j,x in uv.items()}
                    break
    values = c.validate(uv,s.graph,region,s.xyz,tile)
    pairs = set()
    open_ink = 0
    open_peak = 0.
    flips = 0
    for i,coords in uv.items():
        flips += int(np.linalg.det(coords[1:]-coords[0])*signs[i]<=0)
        for j,a,d,cross in s.graph[i]:
            if cross and j in uv and c.paint(a@coords,region).max()>.05:
                pairs.add(tuple(sorted([int(s.labels[i]),int(s.labels[j])])))
        if len(s.graph[i])<3:
            covered = {int(a.sum(0).argmin()) for _,a,_,_ in s.graph[i]}
            for k in set(range(3))-covered:
                peak = float(c.paint(np.delete(coords,k,axis=0),region).max())
                open_peak = max(open_peak,peak)
                if peak>.05:
                    open_ink += 1
    values.update(folds=flips,pairs=sorted(pairs),open_ink=open_ink,open_peak=open_peak,faces=len(uv))
    values['accept'] = bool(pairs and not open_ink and flips==0 and values['stretch']<=2 and values['jump']<=.08)
    return values,uv


def conform(xyz,parent,bary,pairs):
    """Propagate cut endpoints only between faces with an established contact."""
    endpoints = defaultdict(list)
    for i,t in zip(parent,bary@xyz[parent]):
        endpoints[i].extend(t)
    neighbors = defaultdict(set)
    for i,j in pairs:
        neighbors[i].add(j)
        neighbors[j].add(i)
    pending = list(zip(parent,bary))
    result = []
    lookup = {}
    while pending:
        i,t = pending.pop()
        if i not in neighbors:
            result.append((i,t))
            continue
        if i not in lookup:
            lookup[i] = np.array([x for j in neighbors[i] for x in endpoints[j]]).reshape(-1,3)
        points = lookup[i]
        for k in range(3):
            a,d,z = np.roll(t,k,axis=0)
            x,y = np.array([a,d])@xyz[i]
            length = np.linalg.norm(y-x)
            if length<1e-7:
                continue
            along = (points-x)@(y-x)/length
            ok = (along>1e-7)&(along<length-1e-7)
            if not ok.any():
                continue
            fraction = along[ok,None]/length
            error = np.linalg.norm(points[ok]-x-fraction*(y-x),axis=1)
            if error.min()<1e-7:
                mid = a+fraction[error.argmin()]*(d-a)
                pending.extend([(i,np.array([a,mid,z])),(i,np.array([mid,d,z]))])
                break
        else:
            result.append((i,t))
    return tuple(map(np.asarray,zip(*reversed(result))))
