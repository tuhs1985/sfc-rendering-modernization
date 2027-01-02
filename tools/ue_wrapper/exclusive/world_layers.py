"""Reconstruct the known parts of the native commands on the independent UE result.

The grid is a colour candidate. Triangle shapes are a diagnostic only, since
projected colour and UVs do not settle texture generation or the blend state.
"""
from collections import Counter
import math
import numpy as np

from operation_trace import demand

WIDTH,HEIGHT=1920,1080


def packed(rgb,six):
    r,g,b=(channel.astype(np.uint16) for channel in rgb.transpose(2,0,1))
    return (r>>3)<<(11 if six else 10)|(g>>(2 if six else 3))<<5|(b>>3)


def decoded(words,six):
    out=[]
    for shift,mask in ((11 if six else 10,31),(5,63 if six else 31),(0,31)):
        v=(words>>shift)&mask
        out.append(((v*255+mask//2)//mask).astype(np.uint8))
    return np.stack(out,axis=-1)


def paint(words,six,pen,mask,coverage):
    """Match source_surface.h, including independent rounding of each term."""
    x,y,w,h,colour,clip=(pen[k] for k in ('x','y','w','h','colour','clip'))
    left,top,right,bottom=clip
    demand(len(mask)==w*h and 0<=left<=right<=words.shape[1] and
           0<=top<=bottom<=words.shape[0],'Bad pen extent')
    x0,x1=max(x,left),min(x+w,right)
    y0,y1=max(y,top),min(y+h,bottom)
    if x0>=x1 or y0>=y1:
        return 0
    a=np.frombuffer(mask,np.uint8).reshape(h,w)[y0-y:y1-y,x0-x:x1-x].astype(np.uint16)
    dst=words[y0:y1,x0:x1]
    result=np.zeros_like(dst)
    for shift,m in ((11 if six else 10,31),(5,63 if six else 31),(0,31)):
        src=(colour>>shift)&m
        base=(dst>>shift)&m
        result|=(((base*(255-a)+127)//255+(src*a+127)//255)<<shift)
    result[a==255]=colour
    result[a==0]=dst[a==0]
    dst[:]=result
    coverage[y0:y1,x0:x1]|=a!=0
    return int(np.count_nonzero(a))


def labels(rgb,commands,masks):
    # This is a preview of back-surface commands. Do not fold front writes,
    # format switches or unresolved clips into the same fictitious image.
    counts=Counter()
    all_pens=[op for op in commands if op['kind']=='letter']
    pens=[op for op in all_pens if op['role']==2]
    counts['front_omitted']=len(all_pens)-len(pens)
    modes={op['mode'] for op in pens}
    if len(modes)!=1:
        counts['format_omitted']=len(pens)
        return rgb,dict(counts)
    six=modes.pop()==28
    counts['format']=565 if six else 555
    counts['generations']=len({(op['image'],op['generation']) for op in pens})
    # A new lock increments generation even when it reacquires the same
    # backing. Distinct lock intervals on one image are a candidate only.
    generations=[p['generation'] for p in pens]
    if len({p['image'] for p in pens})!=1 or generations!=sorted(generations):
        counts['generation_omitted']=len(pens)
        return rgb,dict(counts)
    counts['relock_unverified']=counts['generations']>1
    words=packed(rgb,six)
    coverage=np.zeros(words.shape,bool)
    before=words.copy()
    for pen in pens:
        mask=masks.get((pen['w'],pen['h'],pen['key']))
        if mask is None:
            counts['missing_mask']+=1
        elif pen['clip'][2]>rgb.shape[1] or pen['clip'][3]>rgb.shape[0]:
            counts['wrong_target']+=1
        elif paint(words,six,pen,mask,coverage):
            counts['painted']+=1
        else:
            counts['clipped_or_blank']+=1
    result=rgb.copy()
    changed=words!=before
    demand(not np.any(changed&~coverage),'Unrelated pixels changed')
    result[changed]=decoded(words,six)[changed]
    counts['covered_pixels']=int(coverage.sum())
    counts['modified_pixels']=int(np.any(result!=rgb,axis=2).sum())
    return result,dict(counts)


def grid(layer,viewport,commands):
    """One-pixel direct segments in display coordinates on the 2x backdrop.

    Keep the grid below all ship samples. Input is entirely UE colour.
    Measure the candidate against a separate unmodified resolve.
    """
    x,y,w,h=viewport
    data=np.frombuffer(layer,np.uint8).reshape(HEIGHT*2,WIDTH*2,4).copy()
    count=Counter()
    for op in commands:
        if op['kind']!='grid':
            continue
        a,b=op['points']
        x0,y0,x1,y1=a[1]-x,a[2]-y,b[1]-x,b[2]-y
        dx,dy=x1-x0,y1-y0
        length=math.hypot(dx,dy)
        if length<1e-5 or length>32768 or max(map(abs,(x0,y0,x1,y1)))>32768:
            count['invalid_line']+=1
            continue
        # Sample the two closest 2x pixels on the short axis of each step.
        vertical=abs(dy)>abs(dx)
        u,v,du,dv=(y0,x0,dy,dx) if vertical else (x0,y0,dx,dy)
        start=max(0,math.floor(2*min(u,u+du)))
        stop=min(2*(h if vertical else w),math.ceil(2*max(u,u+du)))
        uu=np.arange(start,stop)
        depth=((uu+.5)/2-u)/du
        mid=np.floor((v+depth*dv)*2).astype(np.int32)
        uu=np.repeat(uu,4)
        vv=(mid[:,None]+np.arange(-2,2)).ravel()
        qx,qy=(vv,uu) if vertical else (uu,vv)
        px,py=(qx+.5)/2-x0,(qy+.5)/2-y0
        t=(dx*px+dy*py)/(length*length)
        keep=(qx>=0)&(qx<2*w)&(qy>=0)&(qy<2*h)&(t>=0)&(t<1)&(abs(dy*px-dx*py)<=.5*length)
        if not keep.any():
            count['outside']+=1
            continue
        for i in range(3):
            lo,hi=(p[4]>>(8*i)&255 for p in (a,b))
            data[qy[keep],qx[keep],i]=np.rint(lo+(hi-lo)*t[keep]).astype(np.uint8)
        count['lines']+=1
        count['samples']+=int(keep.sum())
    return data.tobytes(),dict(count)


def effect_coverage(view,depth,commands):
    """Locate projected triangles above or behind UE geometry. No invented art."""
    x,y,w,h=view['viewport']
    d=np.frombuffer(depth,'<f4').reshape(2*HEIGHT,2*WIDTH)[:2*h,:2*w]
    p=view['projection'][2]
    with np.errstate(invalid='ignore',divide='ignore'):
        z=-p[2]+np.float32(p[3]*30500./15.897722721099854)/d
    valid=np.isfinite(d)&(d>0)&(z>=0)&(z<1)
    groups={}
    budget=64*1024*1024
    for op in commands:
        if op['kind'] not in ('shield','pause','drone'):
            continue
        row=groups.setdefault(op['kind'],Counter())
        row['batches']+=1
        points=op['points']
        for start in range(0,len(points),3):
            a,b,c=[(2*(p[1]-x),2*(p[2]-y),p[3]) for p in points[start:start+3]]
            row['triangles']+=1
            if any(abs(r[0])>65536 or abs(r[1])>65536 or not 0<=r[2]<=1 for r in (a,b,c)):
                row['out_of_range']+=1
                continue
            x0=max(0,math.floor(min(a[0],b[0],c[0])))
            y0=max(0,math.floor(min(a[1],b[1],c[1])))
            x1=min(2*w,math.ceil(max(a[0],b[0],c[0])))
            y1=min(2*h,math.ceil(max(a[1],b[1],c[1])))
            vx,vy=b[0]-a[0],b[1]-a[1]
            wx,wy=c[0]-a[0],c[1]-a[1]
            den=vx*wy-vy*wx
            if abs(den)<1e-6 or x0>=x1 or y0>=y1:
                row['degenerate_or_outside']+=1
                continue
            cost=(x1-x0)*(y1-y0)
            if cost>budget:
                row['budget_omitted']+=1
                continue
            budget-=cost
            for top in range(y0,y1,96):
                bottom=min(top+96,y1)
                X=np.arange(x0,x1)[None,:]+.5-a[0]
                Y=np.arange(top,bottom)[:,None]+.5-a[1]
                u=(X*wy-Y*wx)/den
                v=(Y*vx-X*vy)/den
                hit=(u>=0)&(v>=0)&(u+v<=1)
                screen=np.s_[top:bottom,x0:x1]
                compare=hit&valid[screen]
                behind=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])>z[screen]
                row['behind']+=int((compare&behind).sum())
                row['nearer_or_equal']+=int((compare&~behind).sum())
                row['no_hull']+=int((hit&~valid[screen]).sum())
    return {k:dict(row) for k,row in groups.items()}
