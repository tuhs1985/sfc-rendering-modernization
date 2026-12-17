"""Experimental offline size ceiling and local coverage repair for ship artwork."""
import numpy as np
import damage_benchmark as b
import damage_repack as pack
import damage_spacing as spacing
import damage_exterior as e

REFERENCE = np.array([3.92,7.80,16.45])


def ceiling(span):
    if not np.isfinite(span) or span<=0:
        raise ValueError('Invalid hull span')
    return min(1.,span/305.)


def classify(distances,threshold):
    d = np.asarray(distances)
    return np.where(~np.isfinite(d),2,(d>threshold).astype(int))


def balance(base,extras,labels,protected):
    """Swap dense placements for smaller ones. Measure marginal alpha on each trial."""
    n = len(labels)
    keep,add = list(range(len(base))),[]
    if not extras:
        return keep,add
    counts = np.bincount(labels,minlength=3)
    def measure(ix,alpha):
        rgb = alpha[:,:3]
        return np.array([rgb.sum(0,dtype=float)/n]+[
            rgb[labels[ix]==k].sum(0,dtype=float)/max(counts[k],1) for k in (0,1)])*100

    def cost(values):
        errors = ((values-REFERENCE)**2).sum(1)
        return 4*errors[0]+errors[1]+errors[2]

    # Compare progressively larger exchanges. Always retain the option to do nothing.
    def totals(ids):
        canvas = spacing.composite(base,ids,n)
        return canvas,measure(np.arange(n),canvas)
    original = keep.copy()
    canvas,start = totals(keep)
    best = cost(start)
    best_set = (original,[])
    donors = []
    for i,(ix,alpha) in enumerate(base):
        if i in protected:
            continue
        contribution = measure(ix,alpha)
        if contribution[2,2]>contribution[1,2]:
            donors.append((contribution[1,2]-contribution[2,2],i))
    for donor in [None]+[i for _,i in sorted(donors)[:12]]:
        if donor is not None:
            keep.remove(donor)
        canvas,values = totals(keep)
        add = []
        remaining = dict(enumerate(extras))
        while remaining:
            winner = None
            loss = cost(values)
            for j,layer in remaining.items():
                ix,alpha = layer
                if not len(ix) or pack.collision(canvas,layer)>.05:
                    continue
                delta = (1-canvas[ix])*alpha
                trial = values+measure(ix,delta)
                candidate = cost(trial)
                if candidate<loss-1e-8:
                    loss,winner = candidate,(j,trial,delta)
            if winner is None:
                break
            j,values,delta = winner
            ix,_ = remaining.pop(j)
            canvas[ix] += delta
            add.append(j)
            # Avoid trading a regional improvement for a whole-hull shortfall.
            if (loss < best-1e-8 and values[1,2]>start[1,2] and
                    np.all(abs(values[0]-REFERENCE)<=np.maximum(.75,abs(start[0]-REFERENCE)))):
                best,best_set = loss,(keep.copy(),add.copy())
    return best_set


def local(mesh,samples,base,report,tile,threshold,normal_distances,layout=0):
    skin = samples.skin
    ids = np.repeat(np.arange(len(samples.by_face)),list(map(len,samples.by_face)))
    bary = np.concatenate(samples.by_face)
    sel = np.random.default_rng(156).choice(len(ids),min(16384,len(ids)),replace=False)
    faces = ids[sel]
    points = np.einsum('ij,ijk->ik',bary[sel],skin.xyz[faces])
    labels = classify(normal_distances(skin.xyz,faces,points),threshold)
    def layers(marks):
        return list(spacing.layers_for_view(faces,bary[sel],marks))
    original = layers(base)
    canvas = spacing.composite(original,range(len(base)),len(sel))
    info = dict(added=0,removed=[],threshold=threshold)
    if min(np.bincount(labels,minlength=3)[:2])<len(sel)*.05:
        return base,info
    thin,thick = [float(canvas[labels==k,2].mean()*100) for k in (0,1)]
    info.update(thin=thin,thick=thick)
    if thin>=REFERENCE[2]-1 or thick-thin<2:
        return base,info

    # Use a smaller tile only on measured deficits and require actual visible paint.
    surface = b.Surface(mesh.positions,mesh.triangles,b.rc.w.METRES_PER_UNIT)
    extra = []
    small = tile*.60
    pool,_ = spacing.candidate_pool(mesh,b.xyz_m(mesh),surface,limit=192,tile=small,layout=layout)
    # On large layouts the first pool can be exhausted by occupied areas.
    # Preserve those candidates and extend the search for substantial deficits.
    if thin < .75*REFERENCE[2] and 4*len(base)>192:
        more,_ = spacing.candidate_pool(mesh,b.xyz_m(mesh),surface,
                                        limit=min(480,4*len(base)),tile=small,layout=layout)
        pool.extend(more)
    thin_parents = set(skin.parent[faces[labels==0]])
    for mark in pool:
        if mark['seed'] not in thin_parents:
            continue
        try:
            stats,uv = e.assess(skin,mark,small)
        except np.linalg.LinAlgError:
            continue
        except ValueError as exc:
            if str(exc) not in ('Offline dense fit limit','Collapsed contact'):
                raise
            continue
        if (not uv or stats['jump']>.08 or stats['open_ink'] or stats['folds'] or
                pack.retry.needs_retry(samples.measure(uv,mark['region'],small))):
            continue
        extra.append(dict(mark,uv=uv))
    candidate_layers = layers(extra)
    eligible = [j for j,(ix,alpha) in enumerate(candidate_layers)
                if (alpha[labels[ix]==0,2].sum()>=.65*alpha[:,2].sum()
                    and alpha[:,2].sum()>1)]
    protected = {r['i'] for r in report['changes'] if r['attempts'] or r.get('fallback')}
    protected.update(range(len(report['changes']),len(base)))
    eligible_marks = [extra[j] for j in eligible]
    keep,add,rejected = checked_balance(original,[candidate_layers[j] for j in eligible],
        labels,protected,pack.layers(samples,base+eligible_marks),samples.size)
    info.update(eligible=len(eligible),collision_retries=len(rejected),added=len(add),
                removed=sorted(set(range(len(base)))-set(keep)))
    if not add:
        return base,info
    return [base[i] for i in keep]+[eligible_marks[j] for j in add],info


def checked_balance(base,extras,labels,protected,full,count):
    """Remove candidates with hidden collisions and retry the whole exchange."""
    remaining = list(range(len(extras)))
    rejected = []
    for _ in range(5):
        keep,choice = balance(base,[extras[j] for j in remaining],labels,protected)
        add = [remaining[j] for j in choice]
        canvas = spacing.composite(full,keep,count)
        offenders = []
        for j in add:
            layer = full[len(base)+j]
            if pack.collision(canvas,layer)>.05:
                offenders.append(j)
                continue
            ix,alpha = layer
            canvas[ix] += (1-canvas[ix])*alpha
        if not offenders:
            if add:
                add.extend(top_up(canvas,full[len(base):],[i for i in remaining if i not in add]))
            return keep,add,rejected
        rejected.extend(offenders)
        remaining = [j for j in remaining if j not in offenders]
    return list(range(len(base))),[],rejected


def top_up(canvas,layers,available):
    """Recover any remaining heavy shortfall on the complete training views."""
    total = canvas[:,:3].mean(0,dtype=float)*100
    selected = []
    while total[2]<REFERENCE[2]-.65:
        best = np.linalg.norm(total-REFERENCE)
        winner = None
        for j in available:
            ix,alpha = layers[j]
            if j in selected or pack.collision(canvas,layers[j])>.05:
                continue
            delta = (1-canvas[ix])*alpha
            next_total = total+delta[:,:3].sum(0,dtype=float)*100/len(canvas)
            loss = np.linalg.norm(next_total-REFERENCE)
            if loss<best-1e-8 and next_total[2]>total[2]:
                best,winner = loss,(j,ix,delta,next_total)
        if winner is None:
            break
        j,ix,delta,total = winner
        canvas[ix] += delta
        selected.append(j)
    return selected
