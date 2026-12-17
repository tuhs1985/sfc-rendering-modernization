"""Conservative offline contact graph. Only exposed, transverse segment crossings."""
from collections import defaultdict
import numpy as np
import roster_census as rc


def slice_triangle(corners,signed,axis):
    cuts = [corners[i]+(corners[i-1]-corners[i])*signed[i]/(signed[i]-signed[i-1])
            for i in range(3) if (signed[i]>0)!=(signed[i-1]>0)]
    return sorted(cuts,key=lambda p:p@axis)


def segments(xyz,labels):
    lo,hi = xyz.min(1),xyz.max(1)
    normals = np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-24)
    order = lo[:,0].argsort(kind='stable')
    ends = np.searchsorted(lo[order,0],hi[:,0],side='right')
    for pos,i in enumerate(order):
        js = order[pos+1:ends[i]]
        js = js[(labels[js]!=labels[i]) & (hi[js]>=lo[i]).all(1) & (lo[js]<=hi[i]).all(1)]
        if not len(js):
            continue
        da = ((xyz[i]-xyz[js,:1])@normals[js,:,None])[:,:,0]
        db = (xyz[js]-xyz[i,0])@normals[i]
        eps = np.maximum(np.linalg.norm(hi[js]-lo[js],axis=1),np.linalg.norm(hi[i]-lo[i]))*1e-9
        valid = (da.min(1)<-eps)&(da.max(1)>eps)&(db.min(1)<-eps)&(db.max(1)>eps)
        for j,a,d,tol in zip(js[valid],da[valid],db[valid],eps[valid]):
            axis = np.cross(normals[i],normals[j])
            if np.linalg.norm(axis)<1e-7:
                continue
            axis /= np.linalg.norm(axis)
            p,q = slice_triangle(xyz[i],a,axis)
            r,s = slice_triangle(xyz[j],d,axis)
            start,end = max((p,r),key=lambda v:v@axis),min((q,s),key=lambda v:v@axis)
            if (end-start)@axis>tol:
                yield (i,j),(start,end)


def detect(mesh):
    points,faces,_ = rc.w.split_fans(mesh.positions,mesh.triangles)
    labels = np.asarray(rc.w.topology(points,faces)['component_ids'])
    tri = np.asarray(faces)
    xyz = np.asarray(points)[tri]*rc.w.METRES_PER_UNIT
    hits = list(segments(xyz,labels))
    if not hits:
        return tri,xyz,labels,np.empty((0,2),int),np.empty((0,2,2,3))
    ids,lines = map(np.asarray,zip(*hits))
    corners = xyz[ids]
    coords = (lines[:,None]-corners[:,:,:1])@np.linalg.pinv(corners[:,:,1:]-corners[:,:,:1])
    weights = np.concatenate((1-coords.sum(-1,keepdims=True),coords),axis=-1)
    good = ((weights.min((1,2,3))>=-1e-7)&
            (abs(weights@corners-lines[:,None]).max((1,2,3))<1e-6))
    # Sample just inside each side of each cut, never on a depth tie.
    # A thin exposed strip can still be missed. Reject uncertain joins.
    mid = weights.mean(2)
    probes = (.998*mid[:,:,None,:]+.002*np.eye(3))@corners
    exposed = rc.expose(xyz,probes.reshape(-1,3),np.repeat(ids.ravel(),3),24)
    good &= exposed.reshape(-1,2,3).any(2).all(1)
    return tri,xyz,labels,ids[good],weights[good]


def transfer(triangle,weights,desired,tile):
    """Match the contact line. Use original winding to orient the transverse axis."""
    p,q = weights@triangle
    axis = (q-p)/np.linalg.norm(q-p)
    normal = np.cross(triangle[1]-triangle[0],triangle[2]-triangle[0])
    side = np.cross(normal/np.linalg.norm(normal),axis)
    u = (desired[1]-desired[0])/np.linalg.norm(q-p)
    if np.linalg.norm(u)<1e-12:
        raise ValueError('Collapsed contact')
    v = np.array([-u[1],u[0]])/(np.linalg.norm(u)*tile)
    return desired[0]+(triangle-p)@np.stack((axis,side),axis=1)@np.stack((u,v))


def links(tri,ids,weights):
    graph = defaultdict(list)
    for (i,j),(a,d) in zip(ids,weights):
        graph[i].append((j,a,d,True))
        graph[j].append((i,d,a,True))
    for edge,uses in rc.w.edges(tri.tolist()).items():
        if len(uses)!=2:
            continue
        i,j = uses[0][0],uses[1][0]
        a,d = [(np.asarray(edge)[:,None]==tri[k]).astype(float) for k in (i,j)]
        graph[i].append((j,a,d,False))
        graph[j].append((i,d,a,False))
    return graph


def paint(line,region):
    uv = np.linspace(line[0],line[1],129)
    return rc.q.sample(rc.masks,uv,region)


def trace(mark,graph,xyz,tile):
    """Diagnostic only. Test rigid continuation and flag inconsistent cycles."""
    from collections import deque
    uv = dict(mark['uv'])
    queue = deque(uv)
    depths = dict.fromkeys(uv,0)
    region = mark['region']
    checked = set()
    errors = []
    while queue:
        i = queue.popleft()
        for j,a,d,cross in graph[i]:
            if (j,i,cross) in checked:
                continue
            left = a@uv[i]
            if j not in uv:
                center = (np.array(rc.q.SCARS[region][:2])+.5)/256
                delta = left[1]-left[0]
                t = np.clip((center-left[0])@delta/max(delta@delta,1e-20),0,1)
                if np.linalg.norm(left[0]+t*delta-center)>.45:
                    continue
                if paint(left,region).max()<=.005:
                    continue
                uv[j] = transfer(xyz[j],d,left,tile)
                depths[j] = depths[i]+int(cross)
                queue.append(j)
            checked.add((i,j,cross))
            right = d@uv[j]
            if not cross and max(abs(left-right).ravel())<1e-9:
                continue
            ink = paint(left,region)
            other = paint(right,region)
            if max(ink.max(),other.max())>.05:
                errors.append((i,j,cross,float(abs(ink-other).max())))
    return uv,errors,max(depths.values())


def trial(mesh,marks,tile):
    tri,xyz,labels,ids,weights = detect(mesh)
    return evaluate(tri,xyz,labels,ids,weights,marks,tile)


def evaluate(tri,xyz,labels,ids,weights,marks,tile):
    graph = links(tri,ids,weights)
    results = []
    for mark in marks:
        uv,errors,depth = trace(mark,graph,xyz,tile)
        involved = sorted({tuple(sorted((int(labels[i]),int(labels[j]))))
                           for i,j,cross,_ in errors if cross})
        faces = list(uv)
        shape = xyz[faces]
        coords = np.array(list(uv.values()))
        matrix = np.linalg.pinv(shape[:,1:]-shape[:,:1])@(coords[:,1:]-coords[:,:1])*tile
        scales = np.linalg.svd(matrix,compute_uv=False)
        stretch = float(max(scales.max(),1/max(scales.min(),1e-12)))
        jump = max((e for *_,e in errors),default=0.)
        fit = solve(tri,xyz,uv,graph,tile) if involved else None
        solved = validate(fit,graph,mark['region'],xyz,tile) if fit else None
        variants = {}
        if fit:
            expanded = fit
            for _ in range(4):
                updated,_,_ = trace(dict(mark,uv=expanded),graph,xyz,tile)
                if len(updated)==len(expanded):
                    break
                attempt = solve(tri,xyz,updated,graph,tile)
                if not attempt:
                    break
                expanded = attempt
            for name,coords in [('expanded',expanded),('project',project(mark,xyz,uv,tile)),
                                ('relax',relax(tri,xyz,fit,graph,tile))]:
                variants[name] = validate(coords,graph,mark['region'],xyz,tile)
        results.append(dict(solved=solved,variants=variants,pairs=involved,depth=depth,added=len(uv)-len(mark['uv']),
                            jump=jump,stretch=stretch,accept=jump<=.08 and stretch<=2))
    return dict(segments=len(ids),pairs=len({tuple(sorted(pair)) for pair in labels[ids]}),
                marks=results)


def solve(tri,xyz,uv,graph,tile):
    """Least squares over shared corners with line constraints across cut faces."""
    faces = list(uv)
    vertices,cols = np.unique(tri[faces],return_inverse=True)
    cols = cols.reshape(-1,3)
    if len(vertices)>512:
        return None
    index = dict(zip(faces,cols))
    gradients = np.linalg.pinv(xyz[faces,1:]-xyz[faces,:1])
    gradients = np.concatenate((-gradients.sum(2,keepdims=True),gradients),axis=2)
    rows,rhs = [],[]
    for f,g in zip(faces,gradients):
        row = np.zeros((3,len(vertices)))
        row[:3,index[f]] = g
        rows.append(row)
        rhs.append(g@uv[f])
        for j,a,d,cross in graph[f]:
            if cross and f<j and j in index:
                constraint = np.zeros((2,len(vertices)))
                constraint[:,index[f]] += a*200
                constraint[:,index[j]] -= d*200
                rows.append(constraint)
                rhs.append(np.zeros((2,2)))
    rows.append(np.bincount(cols.ravel(),minlength=len(vertices))[None,:]/cols.size)
    rhs.append(np.array(list(uv.values())).mean((0,1))[None,:])
    fit = np.linalg.lstsq(np.vstack(rows),np.vstack(rhs),rcond=1e-10)[0]
    return dict(zip(faces,fit[cols]))


def validate(uv,graph,region,xyz,tile):
    jump = frontier = 0.
    for i,value in uv.items():
        for j,a,d,cross in graph[i]:
            if j in uv and (j<i or not cross):
                continue
            left = paint(a@value,region)
            right = paint(d@uv[j],region) if j in uv else 0
            jump = max(jump,float(abs(left-right).max()))
            if j not in uv:
                frontier = max(frontier,float(left.max()))
    shape = xyz[list(uv)]
    coords = np.array(list(uv.values()))
    diff = coords[:,1:]-coords[:,:1]
    matrix = np.linalg.pinv(shape[:,1:]-shape[:,:1])@diff*tile
    scales = np.linalg.svd(matrix,compute_uv=False)
    stretch = float(max(scales.max(),1/max(scales.min(),1e-12)))
    folds = int(sum(np.linalg.det(diff)<=0))
    return dict(frontier=frontier,jump=jump,stretch=stretch,folds=folds,accept=jump<=.08 and stretch<=2 and folds==0)


def project(mark,xyz,faces,tile):
    """Single tangent projection over the identical connected support."""
    f = mark['seed']
    origin = mark['anchor']@xyz[f]
    center = mark['anchor']@mark['uv'][f]
    grad = np.linalg.pinv(xyz[f,1:]-xyz[f,0])@(mark['uv'][f][1:]-mark['uv'][f][0])
    u,_,vh = np.linalg.svd(grad,full_matrices=False)
    frame = u@vh/tile
    return {i:center+(xyz[i]-origin)@frame for i in faces}


def relax(tri,xyz,uv,graph,tile):
    """Alternate closest oriented rigid gradients and shared-corner fitting."""
    faces = list(uv)
    shape = xyz[faces]
    edges = shape[:,1:]-shape[:,:1]
    axis = edges[:,0]/np.linalg.norm(edges[:,0],axis=1)[:,None]
    normal = np.cross(axis,edges[:,1])
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    local = edges@np.stack((axis,np.cross(normal,axis)),axis=2)
    current = uv
    for _ in range(8):
        coords = np.array(list(current.values()))
        gradient = np.linalg.solve(local,coords[:,1:]-coords[:,:1])
        u,_,v = np.linalg.svd(gradient)
        u[np.linalg.det(u@v)<0,:,-1] *= -1
        rigid = np.zeros_like(coords)
        rigid[:,1:] = local@u@v/tile
        rigid += (coords-rigid).mean(1,keepdims=True)
        current = solve(tri,xyz,dict(zip(faces,rigid)),graph,tile)
        if current is None:
            break
    return current


def subdivision_basis():
    a,c,d = np.eye(3)
    x,y,z = (a+c)/2,(c+d)/2,(d+a)/2
    return np.array([[a,x,z],[x,c,y],[z,y,d],[x,y,z]])


CHILD = subdivision_basis()
INVERSE = np.linalg.inv(CHILD)


def split_line(a,d):
    stops = {0.,1.}
    for weights in (a,d):
        for u,v in weights.T:
            if (u-.5)*(v-.5)<0:
                stops.add(float((.5-u)/(v-u)))
    stops = sorted(stops)
    for first,last in zip(stops,stops[1:]):
        if last-first<1e-9:
            continue
        def child(w):
            part = w[0]+np.array([[first],[last]])*(w[1]-w[0])
            mid = part.mean(0)
            index = int(mid.argmax()) if mid.max()>.5 else 3
            return index,part@INVERSE[index]
        i,left = child(a)
        j,right = child(d)
        yield i,j,left,right


def subdivide(tri,xyz,ids,weights):
    import damage_benchmark as b
    # Generate only shared midpoint indices. Preserve every detected cut,
    # including ones landing directly on subdivision boundaries.
    points = np.zeros((tri.max()+1,3))
    points[tri] = xyz
    refined = b.refine(rc.Mesh(points.tolist(),tri.tolist()))
    pairs,lines = [],[]
    for (i,j),(a,d) in zip(ids,weights):
        for u,v,left,right in split_line(a,d):
            pairs.append((4*i+u,4*j+v))
            lines.append((left,right))
    faces = np.array(refined.triangles)
    return faces,np.asarray(refined.positions)[faces],np.asarray(pairs),np.asarray(lines)


def split_trial(mesh,marks,tile):
    tri,xyz,labels,ids,weights = detect(mesh)
    faces,points,pairs,lines = subdivide(tri,xyz,ids,weights)
    shifted = []
    for mark in marks:
        charts = {4*f+index:child@coords for f,coords in mark['uv'].items()
                  for index,child in enumerate(CHILD)}
        anchor = mark['anchor']
        child = int(anchor.argmax()) if anchor.max()>.5 else 3
        shifted.append(dict(mark,seed=4*mark['seed']+child,anchor=anchor@INVERSE[child],uv=charts))
    return evaluate(faces,points,np.repeat(labels,4),pairs,lines,shifted,tile)
