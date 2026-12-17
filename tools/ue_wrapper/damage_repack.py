"""Offline fixed-scale packing on the exposed analysis surface."""
import numpy as np

import damage_spacing as spacing
import damage_retry as retry


def coverage(layers,count):
    canvas = spacing.composite(layers,range(len(layers)),count)
    return canvas.sum(0,dtype=float)*(100/count)


def collision(canvas,layer):
    ids,alpha = layer
    mass = alpha.sum(0,dtype=float)
    return float(np.max((alpha*canvas[ids]).sum(0,dtype=float)/np.maximum(mass,1e-12)))


def fill(base,candidates,count,target,tolerance=1.):
    """Reserve existing paint. Recompute marginal gain after every accepted scar."""
    canvas = spacing.composite(base,range(len(base)),count)
    total = canvas.sum(0,dtype=float)*(100/count)
    added = []
    remaining = dict(enumerate(candidates))
    while remaining:
        options = []
        loss = np.linalg.norm(target-total)
        for i,layer in remaining.items():
            ids,alpha = layer
            if not len(ids) or collision(canvas,layer)>.05:
                continue
            delta = (1-canvas[ids])*alpha
            value = total+delta.sum(0,dtype=float)*(100/count)
            cost = np.linalg.norm(target-value)
            if cost < loss-1e-8:
                options.append((cost,i,value))
        if not options:
            break
        # Bounded two-placement search. Recheck the second against the first.
        shortlist = sorted(options,key=lambda row:(row[0],row[1]))[:16]
        loss,first,_ = shortlist[0]
        winners = [first]
        for k,(_,i,value) in enumerate(shortlist):
            ids,alpha = remaining[i]
            saved = canvas[ids]
            canvas[ids] = saved+(1-saved)*alpha
            for _,j,_ in shortlist[k+1:]:
                ix,a = remaining[j]
                if collision(canvas,remaining[j])>.05:
                    continue
                pair = value+((1-canvas[ix])*a).sum(0,dtype=float)*(100/count)
                cost = np.linalg.norm(target-pair)
                if cost < loss-1e-8:
                    winners,loss = [i,j],cost
            canvas[ids] = saved
        for i in winners:
            ids,alpha = remaining.pop(i)
            delta = (1-canvas[ids])*alpha
            total += delta.sum(0,dtype=float)*(100/count)
            canvas[ids] += delta
            added.append(i)
    return dict(added=added,achieved=total.tolist(),shortfall=np.maximum(target-total,0).tolist(),
                within_tolerance=bool(np.max(abs(target-total))<=tolerance))


def layers(samples,marks):
    ids = np.repeat(np.arange(len(samples.by_face)),list(map(len,samples.by_face)))
    return list(spacing.layers_for_view(ids,np.concatenate(samples.by_face),marks))


def fit_or_original(samples,mark,tile,bounded):
    """A failed curved solve retains only that mark's source chart on exposed faces."""
    try:
        return retry.retry(samples,mark,tile,bounded=bounded)
    except (np.linalg.LinAlgError,ValueError) as exc:
        if not isinstance(exc,np.linalg.LinAlgError) and str(exc) not in ('Offline dense fit limit','Collapsed contact'):
            raise
        skin = samples.skin
        uv = {i:skin.bary[i]@mark['uv'][parent] for i,parent in enumerate(skin.parent)
              if parent in mark['uv']}
        return dict(changed=False,attempts=0,fallback=str(exc)),uv,uv


def repack(samples,marks,bounded,candidates,tile,*,reserve=None):
    """Fit first, retry severe distortion, then replace lost visible union area."""
    import damage_exterior as e
    old,updated,changes = [],[],[]
    for i,mark in enumerate(marks):
        row,u,v = fit_or_original(samples,mark,tile,bounded=i in bounded)
        old.append(dict(mark,uv=u))
        updated.append(dict(mark,uv=v))
        changes.append(dict(i=i,changed=row['changed'],attempts=row['attempts'],
                            fallback=row.get('fallback'),
                            residual=bool(row.get('fallback')) or retry.needs_retry(row['after'])))
    n = len(old)
    original = layers(samples,old+updated)
    target = coverage(original[:n],samples.size)
    base = original[n:]
    extras = []
    for i,mark in enumerate(candidates):
        try:
            stats,uv = e.assess(samples.skin,mark,tile)
        except (np.linalg.LinAlgError,ValueError) as exc:
            if not isinstance(exc,np.linalg.LinAlgError) and str(exc) not in ('Offline dense fit limit','Collapsed contact'):
                raise
            continue
        if (not uv or stats['jump']>.08 or stats['open_ink'] or stats['folds'] or
                retry.needs_retry(samples.measure(uv,mark['region'],tile))):
            continue
        extras.append(dict(mark,uv=uv,candidate=i))
    pool = layers(samples,extras)
    result = fill(base,pool,samples.size,target)
    added = [extras[i] for i in result['added']]
    if reserve is not None:
        used=set(result['added'])
        reserve.extend(m for i,m in enumerate(extras) if i not in used)
    result.update(target=target.tolist(),changes=changes,eligible=len(extras),
                  retried=coverage(base,samples.size).tolist(),
                  placements=[m['candidate'] for m in added])
    return result,old,updated,added
