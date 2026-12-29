"""Initial placement and post-fit checks shared with the benchmark commands."""
import numpy as np
import damage_policy as policy
import damage_repack as pack
import damage_spacing as spacing
import layout_metrics as b


def initial(mesh,factor,layout=0,*,tile=None,density=2.,project=b.samples):
    """Use the pilot pool and spacing sweep from damage_policy, before contact fitting."""
    tile = b.TILE*factor if tile is None else tile
    xyz = b.xyz_m(mesh)
    surface = b.Surface(mesh.positions,mesh.triangles,b.rc.w.METRES_PER_UNIT)
    targets = b.rc.masks.sum((0,1))*16.45/b.rc.masks[...,2].sum()
    targets[:3] = [3.92,7.8,16.45]
    targets *= density/2.
    def pool(n):
        return policy.s.candidate_pool(mesh,xyz,surface,n,tile,layout)[0]
    pilot = pool(128)
    if not pilot:
        return [],[]
    layers,lengths = policy.batch(xyz,b.VIEWS[0],pilot,project=project)
    gain = np.mean([a.sum(0,dtype=float) for _,a in layers],0)*100/sum(lengths)
    estimates = [policy.s.budget(targets[i:i+3],gain[i:i+3]) for i in range(0,9,3)]
    marks = pool(min(20000,max(192,3*max(x or 0 for x in estimates))))
    layers,lengths = policy.batch(xyz,b.VIEWS[0],marks,project=project)
    rows = []
    for nominal in (38,30,24,21,18,15):
        order = list(policy.dart_order(marks,nominal*factor))
        chosen,training = policy.choose(layers,order,sum(lengths),targets)
        rows.append((float(abs(training-targets).max()),chosen))
        if rows[-1][0]<=.75:
            break
    base = [marks[i] for i in min(rows,key=lambda x:x[0])[1]]
    rest = [m for m in marks if all(np.linalg.norm(m['point']-a['point'])>=15*factor for a in base)]
    return base,rest


def normal_distances(tri,faces,points):
    """Nearest nonzero intersection in either normal direction. Open rays stay infinite."""
    ab,ac = tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
    normals = np.cross(ab,ac)
    normals /= np.maximum(1e-12,np.linalg.norm(normals,axis=1,keepdims=True))
    dual = np.linalg.pinv(np.stack([ab,ac],axis=-1))
    result = np.full(len(points),np.inf)
    for start in range(0,len(points),128):
        sl = slice(start,start+128)
        directions = normals[faces[sl]]
        difference = points[sl,None,:]-tri[None,:,0]
        den = directions@normals.T
        distance = np.divide(-np.einsum('ijk,jk->ij',difference,normals),den,
                             where=abs(den)>1e-9,out=np.zeros_like(den))
        local = difference+directions[:,None]*distance[...,None]
        a,beta = np.einsum('ijk,jlk->lij',local,dual)
        hit = (a>=-1e-8)&(beta>=-1e-8)&(a+beta<=1+1e-8)&(abs(distance)>1e-5)
        result[sl] = np.where(hit,abs(distance),np.inf).min(1)
    return result


def validate(skin,old,updated,added,view,*,project=b.samples):
    n = len(old)
    totals = np.zeros((3,9))
    gross = np.zeros_like(totals)
    size = 0
    for ids,bary in project(skin.xyz,view):
        size += len(ids)
        layers = list(spacing.layers_for_view(ids,bary,old+updated+added))
        for i,group in enumerate([layers[:n],layers[n:2*n],layers[n:]]):
            totals[i] += pack.coverage(group,len(ids))*len(ids)
            for _,alpha in group:
                gross[i] += alpha.sum(0,dtype=float)*100
    delta = (totals[2]-totals[0])/size
    return dict(view=view,before=totals[0]/size,retry=totals[1]/size,final=totals[2]/size,
                delta=delta,overlap=(gross-totals)/size,within=bool(max(abs(delta))<=1.))


def contributions(samples):
    """72-channel replay includes unmasked roughness. Weight after filtering."""
    result = samples.copy()
    result[...,63:] *= result[...,:9]
    return result


def seams(s,uv,region,atlas,raw=None):
    peak = np.zeros(atlas.shape[2])
    lines = []
    for i in uv:
        for j,left,right,_ in s.graph[i]:
            if j>i and j in uv:
                lines.append([left@uv[i].astype(np.float32),right@uv[j].astype(np.float32)])
    for start in range(0,len(lines),32):
        batch = np.array(lines[start:start+32])
        coords = np.linspace(batch[:,:,0],batch[:,:,1],129,axis=2)
        ink = b.rc.q.sample(atlas,coords,region)
        if ink.shape[-1] == 72:
            if raw is not None:
                raw.append(float(abs(ink[:,0,:,63:]-ink[:,1,:,63:]).max()))
            ink = contributions(ink)
        peak = np.maximum(peak,abs(ink[:,0]-ink[:,1]).max((0,1)))
    return float(peak.max())
