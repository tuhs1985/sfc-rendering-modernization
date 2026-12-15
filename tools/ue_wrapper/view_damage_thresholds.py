"""CPU close-ups of the selected FCA chart or the ordinary fallback."""
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from damage_thresholds import OUT, fits, b, ce


def unit(v):
    return v/np.maximum(1e-12,np.linalg.norm(v,axis=-1,keepdims=True))


def view(xyz,center,direction,span,size):
    z=unit(np.array(direction,dtype=float))
    x=unit(np.array([1.,0.,0.])-z*z[0])
    y=np.cross(x,z)
    screen=(xyz-center)@np.stack([x,y],axis=1)*size/span+size/2
    depth=(xyz-center)@z
    ids=np.full((size,size),-1)
    buf=np.full((size,size),-np.inf)
    weights=np.zeros((size,size,3))
    lo=np.maximum(0,np.floor(screen.min(1)).astype(int))
    hi=np.minimum(size,np.ceil(screen.max(1)).astype(int))
    for i in np.flatnonzero((hi>lo).all(1)):
        a,d=lo[i]
        c,e=hi[i]
        mat=screen[i,1:]-screen[i,0]
        if abs(np.linalg.det(mat))<1e-9:
            continue
        yy,xx=np.mgrid[d:e,a:c]
        uv=(np.stack([xx,yy],axis=-1)+.5-screen[i,0])@np.linalg.inv(mat)
        w=np.dstack([1-uv.sum(-1),uv])
        t=w@depth[i]
        take=(w.min(-1)>=-1e-9)&(t>buf[d:e,a:c])
        buf[d:e,a:c][take]=t[take]
        ids[d:e,a:c][take]=i
        weights[d:e,a:c][take]=w[take]
    return ids,weights,z


def render(data,atlas,row,camera):
    ids,w,z=camera
    xyz=data['xyz']
    uv=np.copy(data['uv'])
    reg=np.copy(data['regions'])
    if row:
        uv[row['ids']]=row['coords']
        reg[row['ids']]=row['region']
    image=np.full((*ids.shape,3),[10.,17.,28.])
    ok=ids>=0
    faces=ids[ok]
    normals=unit(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]))
    n=normals[faces]
    n*=np.where(n@z<0,-1.,1.)[:,None]
    shade=0.28+.45*np.maximum(0,n@unit(z+[.5,.65,.5]))+.27*(n@z)
    base=shade[:,None]*[174,189,200]
    q=np.einsum('ij,ijk->ik',w[ok],uv[faces])
    ink=b.rc.q.sample(atlas,q,reg[faces])
    alpha=ink[:,:1]
    paint=ink[:,1:4]*255*shade[:,None]+ink[:,4:]*180
    image[ok]=base*(1-alpha)+paint*alpha
    return Image.fromarray(np.clip(image,0,255).astype(np.uint8))

def montage(game,profile,cases,steps,name,width=380):
    rows=json.loads((OUT/'fits.json').read_text())
    data=dict(np.load(OUT/'geometry.npz'))
    b.rc.initialize_art(profile.read_bytes(),OUT/'damage-source.json')
    atlas=ce.artwork(game)[:,:,[2,21,22,23,24,25,26]]
    canvas=Image.new('RGB',((width+6)*len(steps)+12,(width+51)*len(cases)+80),'#111c2a')
    draw=ImageDraw.Draw(canvas)
    def title(x,y,msg,pt=21,color='#e4edf8'):
        draw.text((x,y),msg,font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',pt),fill=color)
    title(11,5,'FCA   /   Heavy damage    •    Edge tolerance    /    Seam limit fixed at 0.08',24)
    for col,(label,a,s) in enumerate(steps):
        title(11+col*(width+6),41,label,20,'#91cbf7')
    for idx,(pair,trial,direction,span) in enumerate(cases):
        options=[m for m in rows if m['pair']==pair]
        anchor=next(m for m in options if m['trial']==trial)
        camera=view(data['xyz'],np.mean(anchor['line'],0),direction,span,width*2)
        for col,(_,a,s) in enumerate(steps):
            x,y=9+col*(width+6),83+idx*(width+51)
            mark=next((m for m in options if fits(m,a,s)),None)
            picture=render(data,atlas,mark,camera)
            canvas.paste(picture.resize((width,width),Image.Resampling.LANCZOS),(x,y))
            label='Curved' if mark else 'Ordinary'
            title(x+4,y+width+4,pair+'    /    '+label,18,'#73e2c0' if mark else '#b9c7d6')
    canvas.save(OUT/(name+'.png'))


def compare(game,profile):
    steps=[('Current    0.05',.05,.08),('Moderate    0.30',.30,.08),
           ('Loose    0.70',.70,.08),('No edge limit    1.00',1.,.08)]
    cases=[('22-24',0,[1,-.28,-.85],46),('21-27',1,[.3,.95,1],48),('18-26',1,[-.2,-.6,1],46),('0-11',2,[.15,1,-1],56),('27-28',0,[-.3,-1,-1],44),('1-21',0,[-.35,-.42,1],44)]
    for name,indices in [('hull',[0,3]),('nacelles',[1,2]),('tips',[4,5])]:
        montage(game,profile,[cases[i] for i in indices],steps,name,370)


if __name__=='__main__':
    import argparse
    from pathlib import Path
    parser=argparse.ArgumentParser()
    parser.add_argument('--game',type=Path,required=True)
    parser.add_argument('--profile',type=Path,required=True)
    args=parser.parse_args()
    compare(args.game,args.profile)
