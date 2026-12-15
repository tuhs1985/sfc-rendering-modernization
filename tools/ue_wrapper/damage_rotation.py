"""Offline orientation pass for fitted exterior charts, in physical hull space."""
import numpy as np
import damage_repack as pack
from damage_retry import b, pose


def turns(layout,index):
    # Independent streams prevent one failed chart changing every later draw.
    rng = np.random.default_rng([0x534643,layout,index])
    return (rng.uniform(0,360)+np.arange(12)*137.50776405)%360


def penalty(region,point,axis,others,radius):
    # Reversed elongated marks still read as parallel.
    return sum(max(0.,1-np.linalg.norm(point-p)/radius)*abs(axis@d)**6
               for r,p,d in others if r==region)


def direction(skin,uv,center):
    # Use the facet nearest the artwork pivot, even on split contact faces.
    f = min(uv,key=lambda i:np.linalg.norm(uv[i].mean(0)-center))
    t = uv[f]
    xyz = skin.xyz[f]
    u = np.linalg.pinv(t[1:]-t[0])@(xyz[1:]-xyz[0])
    return u[0]/max(1e-12,np.linalg.norm(u[0]))


def pivot(mark):
    return (np.array(b.rc.q.SCARS[mark['region']][:2])+.5)/256


def signatures(skin,marks):
    return [(m['region'],m['point'],direction(skin,m['uv'],pivot(m))) for m in marks]


def edge_ink(skin,uv,region):
    edges = [a@uv[f] for f in uv for j,a,_,_ in skin.graph[f] if j not in uv]
    if not edges:
        return 0.
    lines = np.stack(edges)
    xy = np.linspace(lines[:,0],lines[:,1],33).reshape(-1,2)
    return float(b.rc.q.sample(b.rc.masks,xy,region).max())


def extend(skin,uv,region,tile):
    """Continue only through connected faces. Reject incompatible closing edges."""
    import damage_exterior as exterior
    for _ in range(8):
        n = len(uv)
        exterior.propagate(skin,uv,region,tile)
        if len(uv)==n:
            return True
    return False


def physical_tile(skin,uv):
    faces = list(uv)
    xyz = skin.xyz[faces]
    t = np.array(list(uv.values()))
    gradients = np.linalg.pinv(xyz[:,1:]-xyz[:,:1])@(t[:,1:]-t[:,:1])
    return np.sqrt(2)/np.median(np.linalg.norm(gradients,axis=(1,2)))


def diversify(samples,marks,tile,layout=0):
    """Keep anchors, fitted triangles and physical sizes. Reject lost pigment."""
    skin = samples.skin
    axes = signatures(skin,marks)
    layers = pack.layers(samples,marks)
    target = pack.coverage(layers,samples.size)
    offsets = np.cumsum([0]+list(map(len,samples.by_face)))
    out = list(marks)
    for i,m in enumerate(marks):
        ids,alpha = layers[i]
        if not len(ids):
            continue
        region,point,original = axes[i]
        others = axes[:i]+axes[i+1:]
        radius = tile*1.5
        center = pivot(m)
        # Reserve all neighbours, including those still to be processed.
        canvas = pack.spacing.composite(layers,[k for k in range(len(out)) if k!=i],samples.size)
        rest = canvas.sum(0,dtype=float)*100/samples.size
        mass = alpha.sum(0,dtype=float)
        limit = max(.05,pack.collision(canvas,layers[i]))
        boundary = max(.05,edge_ink(skin,m['uv'],region))
        best = penalty(region,point,original,others,radius)+.30
        size = physical_tile(skin,m['uv'])
        for angle in turns(layout,i):
            if min(angle,360-angle)<12:
                continue
            uv = pose(m['uv'],center,angle,0)
            axis = direction(skin,uv,center)
            prior = penalty(region,point,axis,others,radius)
            if prior>=best:
                continue
            if edge_ink(skin,uv,region)>boundary:
                if not extend(skin,uv,region,size):
                    continue
            all_ids = np.concatenate([np.arange(offsets[f],offsets[f+1]) for f in uv])
            rotated = np.concatenate([samples.by_face[f]@t for f,t in uv.items()])
            paint = b.rc.q.sample(b.rc.masks,rotated,region).astype(np.float32)
            keep = paint.max(1)>0
            ix,a = all_ids[keep],paint[keep]
            if not len(ix) or pack.collision(canvas,(ix,a))>limit:
                continue
            delta = abs(a.sum(0,dtype=float)-mass)/np.maximum(mass,10)
            if delta[2]>.16:
                continue
            total = rest+((1-canvas[ix])*a).sum(0,dtype=float)*100/samples.size
            error = abs(total-target)
            if error.max()>.35:
                continue
            cost = prior+error.mean()+.25*delta.mean()
            if cost>=best:
                continue
            from check_damage_exterior import seams
            if seams(skin,uv,region,b.rc.masks)>.08:
                continue
            best = cost
            axes[i] = region,point,axis
            layers[i] = ix,a
            out[i] = dict(m,uv=uv,turn_deg=float(angle))
    return out

class LayoutPool:
    """Offline ownership simulation. One pool per verified hull revision."""
    def __init__(self,count):
        self.owners = {}
        self.usage = [0]*count

    def assign(self,session,epoch):
        if not self.usage:
            return None
        key = (session,epoch)
        if key not in self.owners:
            index = self.usage.index(min(self.usage))
            self.owners[key] = index
            self.usage[index] += 1
        return self.owners[key]

    def retire(self,session,epoch):
        index = self.owners.pop((session,epoch),None)
        if index is not None:
            self.usage[index] -= 1
