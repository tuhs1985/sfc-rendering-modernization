"""Offline placement in physical metres. No dependency on stock marks or UVs."""
from collections import deque
import numpy as np
import damage_exterior as exterior


class Unsupported(ValueError):
    """Use the independently prepared original artwork for this hull."""


def unfold(skin,seed,center,radius):
    """Follow only verified exterior hinges, including split shell intersections."""
    p,q,r=skin.xyz[seed]
    u=q-p
    u=u/np.linalg.norm(u)
    v=r-p-u*((r-p)@u)
    v=v/np.linalg.norm(v)
    coords={seed:(skin.xyz[seed]-center)@np.stack((u,v),axis=1)}
    pending=deque([seed])
    while pending:
        i=pending.popleft()
        for j,a,b,_ in skin.graph.get(i,()):
            if j in coords:
                continue
            x,y=a@coords[i]
            edge=y-x
            length2=edge@edge
            if length2<1.e-14:
                continue
            closest=x-edge*min(1.,max(0.,x@edge/length2))
            if closest@closest>radius*radius:
                continue
            p,q=b@skin.xyz[j]
            along=(skin.xyz[j]-p)@(q-p)/length2
            dist=np.linalg.norm(skin.xyz[j]-p-np.outer(along,q-p),axis=1)
            side=np.array([-edge[1],edge[0]])/np.sqrt(length2)
            if (coords[i].mean(0)-x)@side>0:
                side=-side
            coords[j]=x+np.outer(along,edge)+np.outer(dist,side)
            pending.append(j)
    if len(coords)==1:
        return coords
    # Close loops on curved surfaces with the existing shared-vertex metric fit.
    initial={i:t/radius for i,t in coords.items()}
    fitted=exterior.fit(skin.tri,skin.xyz,initial,{seed:initial[seed]},radius,
                        iterations=6,bounded=True)
    before=np.array(list(initial.values()))
    after=np.array(list(fitted.values()))
    flipped=np.linalg.det(before[:,1:]-before[:,:1])*np.linalg.det(after[:,1:]-after[:,:1])<=0
    if flipped.any():
        raise Unsupported('Folded chart')
    # Keep the chosen impact point fixed after the relaxation.
    offset=np.linalg.lstsq(np.column_stack([skin.xyz[seed],np.ones(3)]).T,
                           np.r_[center,1.],rcond=None)[0]@fitted[seed]
    return {i:(t-offset)*radius for i,t in fitted.items()}


def boundary(skin,chart):
    """Sample open edges, including cut edges near split components."""
    segments=[]
    for i,xy in chart.items():
        inside={int(a.sum(0).argmin()) for j,a,_,_ in skin.graph.get(i,()) if j in chart}
        for opposite in set(range(3))-inside:
            segments.append(xy[[(opposite+1)%3,(opposite+2)%3]])
    if not segments:
        return np.empty((0,2)),np.empty(0)
    lines=np.array(segments)
    t=(np.arange(12)+.5)/12
    samples=np.stack((1-t,t),1)@lines
    return samples.reshape(-1,2),np.linalg.norm(lines[:,1]-lines[:,0],axis=1).repeat(12)/12


def footprint(stamp,scale,age=0):
    dims=np.array([stamp.width_m,stamp.height_m])*scale
    alpha=np.stack([t[...,3] for t in stamp.tiers])
    # Late hits never display all three stages. Only reserve the footprint
    # that can actually become visible, without changing physical scale.
    peak=alpha[:3-age].max(0)
    if not peak.any():
        raise Unsupported('Empty visible card footprint')
    y,x=np.nonzero(peak>0)
    points=((np.stack([x,y],1)+.5)/peak.shape[::-1]-.5)*dims
    center=np.average(points,axis=0,weights=peak[y,x])
    radius=np.linalg.norm(points-center,axis=1).max()+np.linalg.norm(dims/peak.shape[::-1])
    return dims,center,radius,alpha.mean((1,2))*dims.prod()


def targets(density,progressive):
    return np.array([.008,.033,.09] if progressive else [.022,.075,.16])*density/2


class Regions:
    """Soft budgets in equal-area samples. No part names or triangle counts."""
    def __init__(self,points,labels,target):
        # Balance separate shells, and split large single shells spatially too.
        span=np.ptp(points,axis=0).max()
        cells=np.floor((points-points.mean(0))*3/max(span,1.e-9)+.5).astype(int)
        _,self.ids=np.unique(np.column_stack((labels,cells)),axis=0,return_inverse=True)
        self.ids=self.ids.ravel()
        _,self.shell=np.unique(labels,return_inverse=True)
        self.shell=self.shell.ravel()
        self.budget=np.bincount(self.shell)[:,None]*target
        self.spent=np.zeros_like(self.budget)
        self.area=np.bincount(self.ids)[:,None]
        self.remaining=self.area*target

    def mass(self,sample,ink):
        ids=self.ids[sample]
        return np.stack([np.bincount(ids,weights=layer,minlength=len(self.area))
                         for layer in ink.T],axis=1)

    def credit(self,sample,ink):
        mass=self.mass(sample,ink)
        return np.minimum(self.remaining,mass).sum()/max(mass.sum(),1.e-12)

    def add(self,sample,ink):
        self.remaining=np.maximum(0,self.remaining-self.mass(sample,ink))
        for i,layer in enumerate(ink.T):
            self.spent[:,i]+=np.bincount(self.shell[sample],weights=layer,minlength=len(self.spent))

    def deficit(self,sample,age):
        # Track the fraction filled on each shell. A large disconnected shell
        # cannot keep winning simply because it still has untouched cells.
        return np.maximum(0,1-self.spent[:,age:]/self.budget[:,age:]).mean(1)[self.shell[sample]]


def solve(skin,stamps,scale,density,variant,progressive,check):
    """Try positions and independent rolls, counting only uncovered pigment."""
    rng=np.random.default_rng(5200+variant)
    xyz=skin.xyz
    area=exterior.b.areas(xyz)
    if not len(area) or not np.isfinite(area.sum()) or area.sum()<=0:
        raise Unsupported('No exposed exterior')
    names=sorted(stamps)
    shapes={k:footprint(stamps[k],scale) for k in names}
    late_shapes={}
    # Approximate the measured exposed coverage at density 2. Unlike the stock
    # generator, these are simultaneous stage targets, not three full sheets.
    target=targets(density,progressive)
    mean=np.mean([shape[3] for shape in shapes.values()],axis=0)
    expected=mean@np.array([.45,.30,.25]) if progressive else mean[2]
    count=max(1,round(target[2]*area.sum()/max(expected,1.e-12)))
    count=min(192,count)
    order=[]
    while len(order)<count*3:
        order.extend(rng.permutation(names).tolist())
    # Stratify by surface area. Triangle count and UV splits do not affect weight.
    n=100000
    face=np.searchsorted(np.cumsum(area),(np.arange(n)+rng.random(n))*area.sum()/n)
    starts=np.searchsorted(face,np.arange(len(area)+1))
    bary=rng.dirichlet([1,1,1],n)
    points=np.einsum('ij,ijk->ik',bary,xyz[face])
    inverse=np.linalg.pinv(xyz[:,1:]-xyz[:,:1])
    regions=Regions(points,skin.labels[face],target) if hasattr(skin,"labels") else None
    occupied=np.zeros((n,3))
    charts=[]
    centers=[]
    total=np.zeros(3)
    for key in order[:count*3]:
        rank=len(charts)
        if rank>=min(192,2*count) or total[2]>=target[2]*.995:
            break
        check()
        card=stamps[key]
        dims,pivot,radius,mass=shapes[key]
        # Advance only when the current cohort would consume its budget.
        # Reserve room for new light hits when older hits advance.
        age=0
        if progressive and rank:
            if total[0]>=.95*target[0] or total[1]>=.70*target[1] or total[2]>=.58*target[2]:
                age=1
            if total[1]>=1.03*target[1] or total[2]>=.915*target[2]:
                age=2
        if age:
            if (key,age) not in late_shapes:
                try:
                    late_shapes[key,age]=footprint(card,scale,age)
                except Unsupported:
                    continue
            dims,pivot,radius,mass=late_shapes[key,age]
        ideal=np.r_[np.zeros(age),mass[:3-age]]/area.sum()
        best=None
        best_score=-np.inf
        # Prefer well-spaced sites, then evaluate actual masks on the unfolded surface.
        pool=rng.integers(n,size=96)
        if centers:
            dist=np.linalg.norm(points[pool,None]-np.asarray(centers),axis=2)
            priority=dist.min(1)
            if regions:
                deficit=regions.remaining[:,age]/(regions.area[:,0]*target[age])
                priority=np.minimum(priority,radius*2)+radius*(deficit[regions.ids[pool]]+8*regions.deficit(pool,age))
            far=np.argsort(-priority)
            pool=pool[np.r_[far[:3],rng.choice(far[3:24],9,replace=False),rng.choice(far[24:],2,replace=False)]]
        for index in pool[:14]:
            seed=face[index]
            try:
                chart=unfold(skin,seed,points[index],radius*1.08)
            except (ValueError,np.linalg.LinAlgError):
                continue
            faces=np.array(list(chart))
            local=np.array(list(chart.values()))
            gradients=inverse[faces]@(local[:,1:]-local[:,:1])
            if not np.isfinite(gradients).all():
                continue
            sv=np.linalg.svd(gradients,compute_uv=False)
            bad=(sv[:,0]>2)|(sv[:,1]<.5)
            runs=starts[faces+1]-starts[faces]
            which=np.repeat(np.arange(len(faces)),runs)
            sample=np.arange(len(which))+np.repeat(starts[faces]-np.cumsum(runs)+runs,runs)
            xy=np.einsum('ij,ijk->ik',bary[sample],local[which])
            edges,weights=boundary(skin,chart)
            for angle in rng.uniform(0,2*np.pi,6):
                c,s=np.cos(angle),np.sin(angle)
                rot=np.array([[c,-s],[s,c]])
                pos=(xy@rot+pivot)/scale
                alpha=card.alpha_at(pos)
                ink=alpha[:,:3-age].max(1)
                if ink.sum()<1 or ink[bad[which]].sum()>.05*ink.sum():
                    continue
                layer=np.zeros_like(alpha)
                layer[:,age:]=alpha[:,:3-age]
                overlap=np.minimum(layer.max(1),occupied[sample].max(1)).sum()
                if overlap>.025*layer.max(1).sum():
                    continue
                gain=np.maximum(layer-occupied[sample],0).sum(0)/n
                improvement=(np.abs(target-total)-np.abs(target-total-gain))/target
                if not np.any(layer) or (charts and improvement.sum()<=0):
                    continue
                edge_pos=(edges@rot+pivot)/scale
                loss=weights@card.alpha_at(edge_pos)[:,:3-age].max(1)
                score=improvement.sum()-.85*np.sum(np.abs(gain-ideal)/target)-overlap/n/target[2]
                if regions:
                    ink=np.maximum(layer-occupied[sample],0)
                    # Don't reward a sliver just because it landed on bare metal.
                    fit=min(1.,gain.sum()/ideal.sum())
                    score+=fit*(3*regions.credit(sample,ink)+
                            20*np.average(regions.deficit(sample,age),weights=ink.sum(1)))/count
                if loss>radius*.10:
                    continue
                score-=loss/radius*34/count
                if centers:
                    spacing=np.linalg.norm(np.asarray(centers)-points[index],axis=1).min()
                    score+=.5*min(spacing/radius,2.)/count
                if score>best_score and (improvement.sum()>0 or not charts):
                    best_score=score
                    best=(index,faces,(local@rot+pivot)/dims+.5,sample,layer,gain)
        if best is None:
            continue
        index,faces,uv,sample,layer,gain=best
        centers.append(points[index])
        if regions:
            regions.add(sample,np.maximum(layer-occupied[sample],0))
        occupied[sample]=np.maximum(occupied[sample],layer)
        total+=gain
        rows=[(int(skin.parent[f]),skin.bary[f],t) for f,t in zip(faces,uv)]
        charts.append(dict(key=key,age=age,region=0,rows=rows))
    if not charts:
        raise Unsupported('No usable card placements')
    return charts



def evaluate(skin,tex,corners,charts,stamps):
    """Read the winning tag once per sample, including at competing overlaps."""
    from library_atlas import sample
    def alpha(faces,bary):
        coords,tags=sample(tex,corners,skin.parent[faces],
                           np.einsum('ij,ijk->ik',bary,skin.bary[faces]),by_chart=True)
        result=np.zeros((len(tags),3))
        for tag in np.unique(tags):
            if tag<0:
                continue
            chart=charts[tag]
            card=stamps[chart['key']]
            mask=tags==tag
            pos=(coords[mask]-.5)*[card.width_m,card.height_m]
            for tier in range(chart['age'],3):
                result[mask,tier]=card.sample(pos,tier-chart['age'])[:,3]
        return result

    rng=np.random.default_rng(1001)
    area=exterior.b.areas(skin.xyz)
    faces=rng.choice(len(area),100000,p=area/area.sum())
    coverage=alpha(faces,rng.dirichlet([1,1,1],len(faces))).mean(0)
    # Compare both sides of actual exposed hinges only, including intersections.
    edges=[(i,j,a,b) for i,links in skin.graph.items() for j,a,b,_ in links
           if i<j and (corners[skin.parent[i],0,0]>=0 or corners[skin.parent[j],0,0]>=0)]
    cuts=0.
    t=(np.arange(24)+.5)/24
    w=np.stack((t,1-t),1)
    for start in range(0,len(edges),1024):
        i,j,a,b=map(np.array,zip(*edges[start:start+1024]))
        lengths=np.linalg.norm((a[:,0:1]@skin.xyz[i]-a[:,1:2]@skin.xyz[i])[:,0],axis=1)
        x=alpha(i.repeat(len(t)),(w@a).reshape(-1,3))
        y=alpha(j.repeat(len(t)),(w@b).reshape(-1,3))
        broken=((np.maximum(x,y)>.5)&(np.minimum(x,y)<.05)).any(1)
        cuts+=broken.reshape(-1,len(t)).mean(1)@lengths
    return coverage,float(cuts)


def prepare(skin,xyz,normals,pack,profile,row,scale,check,*,winning=None):
    """Retry poor fits with a different deterministic set of candidate rolls and sites."""
    import library_cards
    density=profile['values'].get('damage_surface_density',1)
    target=targets(density,bool(pack.relief))
    span=np.ptp(xyz,axis=(0,1)).max()
    # A fit can move pigment onto a neighbouring panel beyond its seed radius.
    # The guard may only enter whole faces connected by a verified exterior edge.
    whole={i for i,b in enumerate(skin.bary) if np.array_equal(b,np.eye(3))}
    allowed={(skin.parent[i],skin.parent[j]) for i in whole
             for j,_,_,_ in skin.graph.get(i,()) if j in whole}
    best=None
    for attempt in range(3):
        check()
        try:
            charts=solve(skin,pack.stamps,scale,density,row['variant']+attempt*10007,
                         bool(pack.relief),check)
            layout=dict(faces=len(xyz),charts=charts,allowed=allowed)
            tex,corners,ids=library_cards.rasterize(layout,xyz,pack,row['family'],normals)
        except Unsupported:
            continue
        except ValueError as exc:
            if str(exc) not in ('Atlas overflow','Oversized atlas face','Empty atlas','Degenerate stamp frame'):
                raise
            continue
        coverage,cuts=evaluate(skin,tex,corners,charts,pack.stamps)
        if not np.all(coverage>0):
            continue
        error=np.abs(coverage/target-1)
        cost=error.mean()+error[2]+cuts/span
        if best is None or cost<best[0]:
            if winning is not None:
                winning[:]=charts
            best=cost,tex,corners,ids,dict(exposed=coverage.tolist(),cuts_m=cuts,
                                           first=[c['age'] for c in charts])
        if cuts<.1*span and error.max()<.2:
            break
    if best is None:
        raise Unsupported('No valid custom stamp layout')
    return best[1:]
