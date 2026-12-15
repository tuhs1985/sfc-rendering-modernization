"""Offline physical fit of one card stamp to a recovered hull chart."""
import numpy as np
from damage_local_repair import retention


def score_stamp(stamp, xyz, local, cuts, feather):
    """Report unique painted m², retention and duplicate paint per tier."""
    uv=local/[stamp.width_m,stamp.height_m]+.5
    area=stamp.width_m*stamp.height_m
    rows=[]
    for pixels in stamp.tiers:
        mask=pixels[:,:,3:4]
        ink=float(mask.mean(dtype=np.float64))*area
        if not ink:
            rows.append((0.,1.,0.))
            continue
        kept,duplicate=retention(xyz,uv,mask,cuts,feather,repeat=True)
        rows.append((ink,float(kept[0]),float(duplicate[0])))
    if not any(row[0] for row in rows):
        raise ValueError('Stamp has no painted support')
    return np.asarray(rows)


def fit(stamp,xyz,local,cuts,feather,accept=None,repeat_limit=.08):
    """Try the nominal physical size only. Preserve the chart when no fit passes."""
    best=None
    directions=((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1))
    for offset in [(0,0)]+[(u*d,v*d) for d in (.08,.16,.24) for u,v in directions]:
        for angle in range(0,360,45):
            t=np.deg2rad(angle)
            u,v=np.cos(t),np.sin(t)
            shifted=local@np.array([[u,-v],[v,u]])-np.array(offset)*[stamp.width_m,stamp.height_m]
            if accept is not None and not accept(shifted):
                continue
            stats=score_stamp(stamp,xyz,shifted,cuts,feather)
            kept=stats[:,1].min()
            repeat=stats[:,2].max()
            if kept<.90 or repeat>repeat_limit:
                continue
            quality=kept-repeat-(1 if repeat>.08 else 0)
            if best is None or quality>best[0]+1e-6:
                best=(quality,shifted,dict(angle=angle,offset=offset,tiers=stats.tolist()))
            if quality>=.99999:
                return best[1:]
    return None if best is None else best[1:]
