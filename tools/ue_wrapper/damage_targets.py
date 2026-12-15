"""Offline family targets, measured from ordinary camera samples."""
import numpy as np


def targets(baseline,density):
    if not np.isfinite(density) or density<=0:
        raise ValueError('Invalid density')
    return np.asarray(baseline,float)*density


def tile(nominal,scale):
    # Standard medium/heavy footprint tier from damage_surface.
    return nominal*.625*scale


def accept(target,observed):
    return bool(np.all((target<=100)&(target>0)&(observed>0)&(abs(target-observed)<=1)))


def sequence(masks):
    tiers=np.asarray(masks).reshape(-1,3,3)
    light,medium,heavy=tiers.transpose(2,0,1)
    forward=[np.zeros_like(light),light,(light+medium)/2,medium,(medium+heavy)/2,heavy]
    repair=[(heavy+medium)/2,medium,(medium+light)/2,light,np.zeros_like(heavy)]
    return np.stack(forward+repair,axis=1)



def choose(layers,count,target):
    """Re-evaluate remaining gain after each placement, including overlap."""
    import damage_repack as pack
    result = pack.fill([],layers,count,target)
    return result['added'],np.asarray(result['achieved'])


def reference(mesh,options):
    import damage_benchmark as b
    layout = b.rc.build(mesh,**dict(options,density=1,scar_scale=1),footprint=b.rc.footprint)
    uv = np.asarray(layout.uv).reshape(-1,3,2)
    regions = np.asarray(layout.regions)[::3]
    masses = np.zeros(9)
    count = 0
    for ids,bary in b.samples(b.xyz_m(mesh),(24,420,71)):
        count += len(ids)
        valid = regions[ids]>=0
        xy = np.einsum('ij,ijk->ik',bary[valid],uv[ids[valid]])
        masses += b.rc.q.sample(b.rc.masks,xy,regions[ids[valid]]).sum(0)
    return 100*masses/count


def pilot(masks,density):
    # Comparison calibration at density two, never a profile override.
    from damage_adaptive import REFERENCE
    area = masks.sum((0,1),dtype=float)
    if area[2]<=0:
        raise ValueError('Empty reference mask')
    target = area*REFERENCE[2]/area[2]
    target[:3] = REFERENCE
    return targets(target,density/2)


def pack_fixed(mesh,skin,samples,atlas,options,index,calibrated=False):
    """No resizing. Only validated fits enter the trial pool."""
    from collections import Counter
    import damage_benchmark as b
    import damage_spacing as spacing
    import damage_repack as pack
    import damage_rotation as dr
    import check_damage_exterior as ce
    width = tile(options['tile'],options['scar_scale'])
    baseline = reference(mesh,options)
    goal = (pilot(b.rc.masks,options['density']) if calibrated else targets(baseline,options['density']))
    surface = b.Surface(mesh.positions,mesh.triangles,b.rc.w.METRES_PER_UNIT)
    xyz = b.xyz_m(mesh)
    candidates,reasons = spacing.candidate_pool(mesh,xyz,surface,192,width,index)
    rejected = Counter(reasons)
    pool = []
    visible = set(skin.parent)
    for mark in candidates:
        if not visible.intersection(mark['uv']):
            rejected['hidden'] += 1
            continue
        try:
            stats,uv = ce.e.assess(skin,mark,width)
        except (np.linalg.LinAlgError,ValueError) as exc:
            if not isinstance(exc,np.linalg.LinAlgError) and str(exc) not in ('Offline dense fit limit','Collapsed contact'):
                raise
            rejected['fit'] += 1
            continue
        if (not uv or stats['folds'] or stats['open_ink'] or stats['frontier']>.05 or
                pack.retry.needs_retry(samples.measure(uv,mark['region'],width)) or
                ce.seams(skin,uv,mark['region'],atlas)>.08):
            rejected['unsafe'] += 1
            continue
        pool.append(dict(mark,uv=uv))
    layers = pack.layers(samples,pool)
    chosen,train = choose(layers,samples.size,goal)
    old = [pool[j] for j in chosen]
    new = dr.diversify(samples,old,width,index)
    # A rotation may expose a disconnected boundary or newly distorted pigment.
    for i,m in enumerate(new):
        if m is old[i]:
            continue
        uv,r = m['uv'],m['region']
        if (pack.retry.needs_retry(samples.measure(uv,r,width)) or
                ce.seams(skin,uv,r,atlas)>.08):
            new[i] = old[i]
    return old,new,dict(target=goal,ordinary=baseline,tile=width,train=train,
                        eligible=len(pool),rejected=rejected,budget=192)

def extend(canvas,layers,goal):
    """Sparse incremental fill. Never count covered pixels twice."""
    import damage_repack as pack
    total = canvas.mean(0,dtype=float)*100
    chosen = []
    remaining = set(range(len(layers)))
    def loss(values):
        error = abs(values-goal)
        return np.linalg.norm(error)+error.max()
    # Bulk fill while far away. Use best marginal fit for the last batch.
    capacity = sum((a.sum(axis=0,dtype=float) for _,a in layers),np.zeros(9))*100/len(canvas)
    bulk = np.all(total+capacity<goal)
    while remaining:
        best = loss(total)
        pick = None
        for k in sorted(remaining):
            ids,alpha = layers[k]
            if not len(ids) or pack.collision(canvas,(ids,alpha))>.05:
                remaining.discard(k)
                continue
            delta=(1-canvas[ids])*alpha
            trial=total+delta.sum(0,dtype=float)*100/len(canvas)
            cost=loss(trial)
            if cost<best-1e-9:
                pick,best = (k,ids,delta,trial),cost
                if bulk:
                    break
        if pick is None:
            break
        k,ids,delta,total = pick
        remaining.remove(k)
        canvas[ids]+=delta
        chosen.append(k)
    return chosen,total


def substitute(layers,count,target):
    def error(i):
        difference = abs(layers[i][1].sum(0,dtype=float)*100/count-target)
        return difference.max(),np.linalg.norm(difference)
    return min(range(len(layers)),key=error)


def recover(mesh,skin,samples,atlas,old,stats,index,seconds):
    """Add fixed-size batches only while measured coverage improves."""
    from time import perf_counter
    import damage_benchmark as b
    import damage_spacing as spacing
    import damage_repack as pack
    import check_damage_exterior as ce
    from damage_policy import sparse
    limit = perf_counter()+seconds
    tile = stats['tile']
    xyz = b.xyz_m(mesh)
    surface = b.Surface(mesh.positions,mesh.triangles,b.rc.w.METRES_PER_UNIT)
    labels = np.repeat(np.arange(len(samples.by_face)),list(map(len,samples.by_face)))
    weights = np.concatenate(samples.by_face)
    layers = sparse(labels,weights,old)
    canvas = spacing.composite(layers,range(len(layers)),samples.size)
    target = stats['target']
    total = canvas.mean(0,dtype=float)*100
    visible = set(skin.parent)
    marks = list(old)
    swaps = 0
    passes = 0
    miss = 0
    while not accept(target,total) and miss<2 and perf_counter()<limit:
        passes += 1
        seed = 1000003*passes+index
        candidates,_ = spacing.candidate_pool(mesh,xyz,surface,128,tile,seed,turns=True)
        pool = []
        for mark in candidates:
            if perf_counter()>=limit:
                break
            if not visible.intersection(mark['uv']):
                continue
            try:
                st,uv=ce.e.assess(skin,mark,tile)
            except (np.linalg.LinAlgError,ValueError) as exc:
                if not isinstance(exc,np.linalg.LinAlgError) and str(exc) not in ('Offline dense fit limit','Collapsed contact'):
                    raise
                continue
            if (not uv or st['folds'] or st['open_ink'] or st['frontier']>.05 or
                    st['stretch']>2 or ce.seams(skin,uv,mark['region'],atlas)>.08):
                continue
            pool.append(dict(mark,uv=uv))
        extra = sparse(labels,weights,pool)
        if len(marks)==1 and total[2]>target[2]:
            choice = substitute(layers+extra,samples.size,target)
            if choice:
                marks = [pool[choice-1]]
                layers = [extra[choice-1]]
                canvas = spacing.composite(layers,[0],samples.size)
                total = canvas.mean(0,dtype=float)*100
                swaps += 1
                miss = 0
                continue
        chosen,total=extend(canvas,extra,target)
        marks.extend(pool[k] for k in chosen)
        miss=0 if chosen else miss+1
    stats.update(swaps=swaps,extra_batches=passes,added=len(marks)-len(old),train_after=total,
                 recovery_stop='target' if accept(target,total) else 'stalled' if miss>=2 else 'time')
    return marks


def roughness(rgb,values):
    """CPU reference for src/rendering/ue/damage_roughness.h on encoded RGB."""
    dark,bright,*color = [values.get('damage_roughness_'+key,default) for key,default in
                         zip(('dark','bright','red','green','blue'),(.9,.35,.95,.85,.8))]
    hi,lo = rgb.max(-1),rgb.min(-1)
    gray = dark+(bright-dark)*hi
    weights = rgb-lo[...,None]
    norm = weights.sum(-1)
    tint = np.divide(weights@color,norm,out=gray.copy(),where=norm>0)
    sat = np.divide(hi-lo,hi,out=np.zeros_like(hi),where=hi>0)
    return np.floor(np.clip(gray+(tint-gray)*sat,0,1)*255+.5)/255


def material_replay(atlas,values,marks):
    """Round-trip one point per fitted face. All channels share the same UVs."""
    import damage_benchmark as b
    rough = [roughness(atlas[...,9+6*i:12+6*i],values) for i in range(9)]
    combined = np.dstack([atlas,*rough])
    count = 0
    for m in marks:
        xy = np.array(list(m['uv'].values()),dtype=np.float32).mean(1)
        samples = b.rc.q.sample(combined,xy,m['region'])
        alpha = samples[:,:9,None]
        channels = samples[:,9:63].reshape(len(xy),9,6)
        surface = np.concatenate([alpha,alpha*channels,alpha*samples[:,63:,None]],axis=-1)
        for k in range(surface.shape[-1]):
            history = sequence(surface[:,:,k])
            if not np.array_equal(history,history[:,::-1]):
                raise ValueError('Repair changed material')
        count += len(xy)
    return combined,count


def variant_errors(accepted,candidate):
    """Compare independent receipts after isolation. Never feed anchors into fitting."""
    first = accepted[0]
    base,current = first['stats'],candidate['stats']
    errors = []
    if (any(first[key]!=candidate[key] for key in ('source','profile','art')) or
            not np.array_equal(base['target'],current['target'])):
        errors.append('identity')
    if base['tile']!=current['tile']:
        errors.append('size')
    if not base['accepted'] or not current['accepted'] or not accept(
            np.asarray(base['coverage']),np.asarray(current['coverage'])):
        errors.append('coverage')
    def anchors(receipt):
        return {tuple(m['point']) for m in receipt['marks']}
    points = anchors(candidate)
    if any(other['layout']==candidate['layout'] or points==anchors(other) for other in accepted):
        errors.append('duplicate')
    return errors
