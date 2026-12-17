"""Offline, area-weighted retry experiment. No runtime layout writes."""
import numpy as np
import damage_benchmark as b


def score(stretch,mass):
    """Fraction of visible alpha with more than twofold scale distortion."""
    mass = np.asarray(mass)
    if mass.sum()<=0:
        return 1.
    return float(mass[np.asarray(stretch)>2].sum()/mass.sum())


def pose(uv,center,angle,shift):
    c,s = np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
    rotation = np.array([[c,-s],[s,c]])
    return {i:(t-center-shift)@rotation+center for i,t in uv.items()}


class Samples:
    def __init__(self,skin,view=(12,280,0),family=0):
        self.skin = skin
        self.atlas = b.rc.masks[...,3*family:3*family+3]
        ids,weights = zip(*b.samples(skin.xyz,view))
        ids = np.concatenate(ids)
        self.size = len(ids)
        order = np.argsort(ids)
        bounds = np.searchsorted(ids[order],np.arange(len(skin.xyz)+1))
        self.by_face = np.split(np.concatenate(weights)[order],bounds[1:-1])
        xyz = skin.xyz
        self.inverse = np.linalg.pinv(xyz[:,1:]-xyz[:,:1])

    def paint(self,uv,region):
        return {f:b.rc.q.sample(self.atlas,self.by_face[f]@t,region)[:,2]
                for f,t in uv.items() if len(self.by_face[f])}

    def measure(self,uv,region,tile):
        faces = list(uv)
        coords = np.array(list(uv.values()))
        matrix = self.inverse[faces]@(coords[:,1:]-coords[:,:1])*tile
        sv = np.linalg.svd(matrix,compute_uv=False)
        distortion = np.maximum(sv[:,0],1/np.maximum(sv[:,1],1e-12))
        n = np.array([len(self.by_face[f]) for f in faces])
        xy = np.concatenate([self.by_face[f]@uv[f] for f in faces])
        pigment = b.rc.q.sample(self.atlas,xy,region)
        mass = np.zeros((len(faces),3))
        np.add.at(mass,np.repeat(np.arange(len(faces)),n),pigment)
        return dict(bad=score(distortion,mass[:,2]),
                    severe=score(distortion/2,mass[:,2]),
                    coverage=(100*mass.sum(0)/self.size).tolist())


def needs_retry(result):
    return result['bad']>.05 or result['severe']>.02


def overlap(source,new):
    shared = sum(np.minimum(source[f],v).sum() for f,v in new.items() if f in source)
    return float(shared/max(sum(v.sum() for v in new.values()),1e-12))


def rank(before,trial,distance):
    original = {tuple(p) for p in before['pairs'] if p[0]!=p[1]}
    kept = original.intersection(map(tuple,trial['pairs']))
    target = before.get('target')
    if target is not None and not any(target in pair for pair in kept):
        return None
    ratio = trial['coverage'][2]/max(before['coverage'][2],1e-12)
    if (needs_retry(trial) or trial['jump']>.08 or trial['folds'] or
            trial['open_ink'] or not .5<=ratio<=1.35 or (original and not kept)):
        return None
    return (trial['bad']+trial['severe']+
            .06*abs(1-ratio)+.01*distance)



def worst_contact(samples,mark,original,tile,pairs):
    """Find the exposed part carrying the most visibly distorted ink."""
    s = samples.skin
    ink = {}
    for label in sorted({x for i,j in pairs if i!=j for x in (i,j)}):
        subset = {f:t for f,t in original.items() if s.labels[f]==label}
        r = samples.measure(subset,mark['region'],tile)
        ink[label] = r['coverage'][2]*r['bad']
    if not ink or not max(ink.values()):
        return None
    return max(ink,key=ink.get)


def variants(s,mark,original,tile,target):
    region = mark['region']
    center = (np.array(b.rc.q.SCARS[region][:2])+.5)/256
    for angle in range(45,360,45):
        yield pose(mark['uv'],center,angle,[0,0]),angle,0.,'rotation'
    probes = []
    for i,j in s.joins:
        if s.labels[j]==target:
            i,j = j,i
        if i not in original or j not in original or s.labels[i]!=target or s.labels[j]==target:
            continue
        a = next(a for g,a,_,_ in s.graph[i] if g==j)
        line = a@s.xyz[i]
        length = np.linalg.norm(line[1]-line[0])
        if length>1e-8:
            probes.append((np.linalg.norm(line.mean(0)-mark['point'])-.3*length,i,j,line))
    # Rebuild from the affected side of an actual intersection, never bridge a gap.
    for _,i,j,line in sorted(probes,key=lambda p:p[:3])[:2]:
        parent = s.parent[i]
        if np.linalg.cond(s.bary[i])>1e9:
            continue
        t = np.linalg.solve(s.bary[i],s.xyz[i])
        x = line[1]-line[0]
        x /= np.linalg.norm(x)
        normal = np.cross(t[1]-t[0],t[2]-t[0])
        normal /= np.linalg.norm(normal)
        y = np.cross(normal,x)
        for step in (0,.077):
            point = line.mean(0)+y*step*tile
            uv = (t-point)@np.stack([x,y],axis=1)/tile+center
            distance = float(np.linalg.norm(point-mark['point']))
            for angle in range(0,360,45):
                yield pose({parent:uv},center,angle,[0,0]),angle,distance,'contact'
    for bearing in range(0,360,45):
        rad = np.deg2rad(bearing)
        shift = .075*np.array([np.cos(rad),np.sin(rad)])
        yield pose(mark['uv'],center,0,shift),bearing,.075*tile,'offset'


def retry(samples,mark,tile,bounded=False,initial=None):
    import damage_exterior as e
    def evaluate(m,mode):
        stats,uv = e.assess(samples.skin,m,tile,bounded=mode)
        stats.update(samples.measure(uv,m['region'],tile),region=m['region'])
        return stats,uv

    if initial is None:
        before,original = evaluate(mark,bounded)
    else:
        stats,original = initial
        before = dict(stats,**samples.measure(original,mark['region'],tile))
    best,chosen = None,None
    attempts = 0
    if needs_retry(before):
        paint = samples.paint(original,mark["region"])
        target = worst_contact(samples,mark,original,tile,before['pairs'])
        before['target'] = target
        for uv,angle,distance,kind in variants(samples.skin,mark,original,tile,target):
            attempts += 1
            try:
                trial,charts = evaluate(dict(mark,uv=uv),False)
            except (np.linalg.LinAlgError,ValueError) as exc:
                if not isinstance(exc,np.linalg.LinAlgError) and str(exc) not in ('Offline dense fit limit','Collapsed contact'):
                    raise
                continue
            key = rank(before,trial,distance/tile)
            if key is None:
                continue
            retained = overlap(paint,samples.paint(charts,mark['region']))
            if retained<.15:
                continue
            key -= retained
            if best is None or key<best:
                best = key
                trial.update(overlap=retained,angle=angle,distance_m=distance,kind=kind)
                chosen = trial,charts
            if retained>=.75 and trial["bad"]<.01:
                break
    after,updated = chosen if chosen else (before,original)
    return dict(before=before,after=after,attempts=attempts,changed=bool(chosen)),original,updated
