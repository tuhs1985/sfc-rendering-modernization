"""Offline DirectX relief preparation. No runtime image conversion."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
import damage_library as lib

TIERS = ('light','medium','heavy')


def read(manifest):
    root = manifest.parent
    sidecar = lib.safe(root/'relief.json')
    if not sidecar.exists():
        return {}
    doc = json.loads(sidecar.read_bytes())
    if (doc.get('normal')!='DirectX tangent space' or
            doc.get('height')!='linear 16-bit, 32768 neutral' or doc.get('roughness')!='linear' or
            [r['tier'] for r in doc['levels']]!=list(TIERS)):
        raise ValueError('Expected three registered DirectX normal and unsigned height tiers')
    specs = json.loads(manifest.read_bytes())['stamps']
    maps = {s['id']:[] for s in specs}
    for level in doc['levels']:
        images = []
        for role in ('normal','height'):
            name = level[role]
            if Path(name).name!=name:
                raise ValueError('Relief files must be beside pack.json')
            with Image.open(lib.safe(root/name)) as im:
                if im.size!=(1024,1024) or im.mode!=('RGB' if role=='normal' else 'I;16'):
                    raise ValueError('Expected 1024-square RGB normals and 16-bit height')
                images.append(np.array(im))
        for spec in specs:
            x,y,w,h = spec['rect'] if 'rect' in spec else spec['rects'][level['tier']]
            if (w,h)!=(256,256) or not (0<=x<=768 and 0<=y<=768):
                raise ValueError('Relief requires registered 256-square cells')
            normal,height = (a[y:y+h,x:x+w].copy() for a in images)
            if normal[:,:,2].min()<127:
                raise ValueError('Normal must face out of the plate')
            maps[spec['id']].append((normal,height))
    return maps


def encode(cell,normal,height):
    # BGRA memory. Roughness stays in red. Neither alpha carries opacity.
    cell[2,:,:,1] = normal[:,:,0]
    cell[2,:,:,0] = normal[:,:,1]
    cell[2,:,:,3] = height>>8
    cell[1,:,:,3] = height&255


def orientations(xyz,normals):
    # Reproduce SFCSessionSubsystem's source -> UE conversion and tangent frame.
    def ue(a):
        return np.asarray(a)[...,[2,0,1]]*[-1,1,1]
    def unit(a):
        return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
    n = ue(normals)
    axis = np.where(abs(n[:,:,2:3])<.9,[0,0,1],[0,1,0])
    tangents = unit(np.cross(axis,n))
    geometry = ue(xyz)
    def frame(face,tri,uv,bary):
        # Derivatives in the unfolded stamp, independent of hull texture UVs.
        p = np.asarray(tri)@geometry[face]
        u = np.asarray(uv)
        edges = u[1:]-u[0]
        if abs(np.linalg.det(edges))<1e-15:
            raise ValueError('Degenerate stamp frame')
        du,dv = np.linalg.solve(edges,p[1:]-p[0])
        normal = unit(bary@n[face])
        # Inspector build_preview.TANGENTS projects U into the shading plane.
        # Express that direction in the retained hull basis instead of replacing it.
        t = bary@tangents[face]
        t = unit(t-normal*(normal*t).sum(1,keepdims=True))
        bitangent = np.cross(normal,t)
        angle = np.arctan2(bitangent@du,t@du)
        mirror = normal@np.cross(du,dv)<0
        return (np.rint(angle*(512/(2*np.pi))).astype(int)%512)+512*mirror
    return frame


def first_hits(xyz,tex,corners,ids,stamps):
    """Same physical area sample, priority and tie order as the FCA review."""
    from library_atlas import sample
    area = np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)
    rng = np.random.default_rng(52)
    faces = rng.choice(len(xyz),size=350000,p=area/area.sum())
    w = rng.dirichlet([1,1,1],size=len(faces))
    centers = np.zeros((len(ids),3))
    mass = np.zeros(len(ids))
    ink = np.zeros(len(ids))
    for start in range(0,len(faces),50000):
        s = slice(start,start+50000)
        uv,index = sample(tex,corners,faces[s],w[s],by_chart=True)
        pos = np.einsum('ij,ijk->ik',w[s],xyz[faces[s]])
        for i in np.unique(index):
            if i<0:continue
            stamp = stamps[ids[i]]
            hit = index==i
            local = (uv[hit]-.5)*[stamp.width_m,stamp.height_m]
            alpha = np.stack([stamp.sample(local,k)[:,3] for k in range(3)])
            weights = alpha.max(0)
            centers[i] += (pos[hit]*weights[:,None]).sum(0)
            mass[i] += weights.sum()
            ink[i] += alpha[0].sum()
    centers /= np.maximum(mass[:,None],1e-12)
    strength = np.sqrt(ink/max(ink.max(),1e-12))
    distance = np.ones(len(ids))
    first = np.full(len(ids),-1,int)
    for rank in range(len(ids)):
        score = (.45+.55*strength)*distance
        score[mass==0] = -0.5
        score[first>=0] = -1
        i = int(score.argmax())
        f = (rank+.5)/len(ids)
        first[i] = 0 if f<=.25 else 1 if f<=.55 else 2
        distance = np.minimum(distance,np.linalg.norm(centers-centers[i],axis=1)/85)
    return first
