"""Exercise every exposed component pair without using saved chart positions."""
from collections import defaultdict,Counter
import numpy as np


def select(original,curved,reasons):
    return original if reasons or not curved else curved


def failures(stats,seam,levels):
    issues = []
    if stats['open_ink'] or not stats['frontier']<=.05:
        issues.append('edge')
    if stats['folds']:
        issues.append('fold')
    if not stats['stretch']<=2:
        issues.append('distortion')
    if not seam<=.08:
        issues.append('seam')
    if not np.all(levels>.05):
        issues.append('missing tier')
    return issues


def challenges(skin):
    groups = defaultdict(list)
    for i,links in skin.graph.items():
        for j,a,d,cross in links:
            if i>=j:
                continue
            kind = tuple(sorted((int(skin.labels[i]),int(skin.labels[j])))) if cross else ()
            edge = a@skin.xyz[i]
            groups[kind].append((np.linalg.norm(edge[1]-edge[0]),i,j,a,d))
    for pair,edges in sorted(groups.items()):
        yield pair,sorted(edges,key=lambda e:(-e[0],e[1],e[2]))


def anchor(masks,region):
    """Closest fully shared pigment within the selected source patch."""
    import damage_benchmark as b
    center = (np.asarray(b.rc.q.SCARS[region][:2])+.5)/256
    y,x = np.nonzero(masks.min(-1)>.05)
    if not len(x):
        return center
    xy = (np.stack([x,y],axis=1)+.5)/256
    valid = b.rc.q.sample(masks,xy,region).min(-1)>.05
    if not valid.any():
        return center
    points = xy[valid]
    return points[np.argmin(np.linalg.norm(points-center,axis=1))]


def challenge(mesh,skin,atlas,tile,local=False,observe=None,groups=None,limit=6):
    import check_damage_exterior as ce
    b = ce.b
    xyz = b.xyz_m(mesh)
    ordinary = b.rc.build(mesh,**b.rc.options,footprint=b.rc.footprint)
    original = np.asarray(ordinary.uv).reshape(-1,3,2)
    regions = np.asarray(ordinary.regions)[::3]
    centers = [anchor(b.rc.masks,r) for r in range(3)] if local else None
    rows = []
    for pair,edges in (challenges(skin) if groups is None else groups):
        rejected = Counter()
        attempts = []
        # Different edges first. Rotate around the edge midpoint on subsequent trials.
        for k in range(limit):
            length,i,j,a,d = edges[k%min(len(edges),3)]
            if local and k>=3:
                i,j,a,d = j,i,d,a
            line = a@skin.xyz[i]
            axis = (line[1]-line[0])/length
            parent = int(skin.parent[i])
            tri = xyz[parent]
            normal = np.cross(tri[1]-tri[0],tri[2]-tri[0])
            normal /= np.linalg.norm(normal)
            frame = np.stack((axis,np.cross(normal,axis)),axis=1)
            turn = k*2.399963229728653
            co,si = np.cos(turn),np.sin(turn)
            region = (k+k//3)%3
            center = (np.asarray(b.rc.q.SCARS[region][:2])+.5)/256
            if local:
                center = centers[region]
            coords = (tri-line.mean(0))@frame@np.array([[co,-si],[si,co]])/tile+center
            source = {f:(int(regions[f]),original[f]) for f in {parent,int(skin.parent[j])}}
            mark = dict(seed=parent,uv={parent:coords},region=region)
            try:
                if local:
                    mark['anchor'] = a.mean(0)@skin.bary[i]
                    stats,uv = ce.e.assess(skin,mark,tile,pin=True,initial_face=i)
                else:
                    stats,uv = ce.e.assess(skin,mark,tile)
                seam = ce.seams(skin,uv,region,atlas)
                levels = np.zeros(9)
                if i in uv and j in uv:
                    levels = np.minimum(ce.e.c.paint(a@uv[i],region),
                                        ce.e.c.paint(d@uv[j],region)).max(0)
                reasons = failures(stats,seam,levels)
                if observe is not None:
                    observe(pair,k,i,j,line,region,uv,stats,seam,levels)
                attempts.append(dict(edge=[i,j],stretch=stats['stretch'],seam=seam,
                                     levels=levels,reasons=reasons))
            except (np.linalg.LinAlgError,ValueError) as exc:
                if not isinstance(exc,np.linalg.LinAlgError) and str(exc) not in ('Offline dense fit limit','Collapsed contact'):
                    raise
                uv,reasons = {},['fit']
                attempts.append(dict(edge=[i,j],reasons=reasons))
            chosen = select(source,uv,reasons)
            if chosen is not source:
                break
            rejected.update(reasons)
        rows.append(dict(pair=pair,edges=len(edges),ordinary=chosen is source,
                         fallback_faces=list(source) if chosen is source else [],attempts=attempts,rejections=rejected))
    return rows
