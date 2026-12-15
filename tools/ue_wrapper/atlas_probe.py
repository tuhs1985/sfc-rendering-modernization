"""Isolated UE canvas probe. No runtime publication or edits to profiles."""
import argparse
from pathlib import Path
import csv
import json
import struct
import numpy as np
import check_local_repair as c

b = c.b
ROOT = b.OUT.parent/'atlas-proof/isolated/Saved/Atlas'
SIZE = 512
DENSITY = 256/b.TILE
PAD = 2


def grid(w, h, x=0, y=0):
    return np.stack(np.meshgrid(np.arange(x,x+w)+.5,np.arange(y,y+h)+.5),-1)


def encode(samples):
    # Diagnostic layers for light, medium, heavy in RGB.
    rgb = np.rint(np.clip(samples,0,1)*255).astype('u1')
    return np.dstack([rgb[...,::-1],np.full(rgb.shape[:2],255,'u1')])


def plane(points, art):
    # One shared chart independent of triangulation. Crop the large XSS face.
    n = round(320*DENSITY)
    tex = np.zeros((n+2*PAD,n+2*PAD,3),'f')
    for y in range(0,n,64):
        p = grid(n,min(64,n-y),0,y)*320/n
        uv = (np.array(b.rc.q.SCARS[2][:2])+.5)/256 + (p%(320/6)-320/12)/b.TILE
        tex[PAD+y:PAD+y+len(uv),PAD:-PAD] = b.rc.q.sample(art,uv,2)
    return tex,np.concatenate([points*SIZE/320,(points*n/320+PAD)/len(tex)],-1)


def flatten(t):
    u,v = t[1:]-t[0]
    x = u/np.linalg.norm(u)
    y = v-v.dot(x)*x
    return (t-t[0])@np.stack([x,y/np.linalg.norm(y)],1)


def charts(xyz, uv, region, cuts, tile, art, lookup=False, density=DENSITY):
    # Measure in metres. Extend each chart analytically through its guard.
    rects=[]
    for i,t in enumerate(xyz):
        xy = flatten(t)*density
        xy -= xy.min(0)
        w,h = np.ceil(xy.max(0)).astype(int)+2*PAD
        rects.append((i,xy+PAD,w,h))
    width = 1024
    corners = np.zeros((len(xyz),3,2))
    x=y=row=0
    for i,xy,w,h in sorted(rects,key=lambda r:-r[3]):
        if x+w>width:
            x=0
            y+=row
            row=0
        if w>width or y+h>4096:
            raise ValueError("Atlas overflow")
        corners[i]=xy+[x,y]
        x+=w
        row=max(row,h)
    tex=np.zeros((y+row,width,4 if lookup else 3),'f')
    for i,xy,w,h in rects:
        x,y=np.rint(corners[i,0]-xy[0]).astype(int)
        inv=np.linalg.inv(np.column_stack([xy,np.ones(3)]))
        bary=np.dstack([grid(w,h),np.ones((h,w))])@inv
        pos=(bary@xyz[i]).reshape(-1,3)
        fade=c.fade(pos,cuts,tile*c.WIDTH).reshape(h,w,1)
        if lookup:
            tex[y:y+h,x:x+w]=np.dstack([bary@uv[i],fade,np.full((h,w),1+region+3*i)])
        else:
            tex[y:y+h,x:x+w]=b.rc.q.sample(art,bary@uv[i],region)*fade
    return tex,corners/[width,len(tex)]


def cases(game,art):
    for n in (1,4,32):
        points=b.xyz_m(b.panel(n))[:,:,[0,2]]
        yield 'panel'+str(n),plane(points,art)
    def model(name):
        path=game/'Assets/Models'/name/(name+'.mod')
        b.check(name,b.rc.w.digest(path.read_bytes()))
        return c.model(path)
    station=b.xyz_m(model('xss'))
    face=flatten(station[np.argmax(b.areas(station))])
    yield 'xss',plane((face-face.mean(0)+160)[None],art)
    skin=c.ce.e.skin(model('fca'),96)
    np.testing.assert_array_equal(skin.xyz,np.load(c.OUT/'geometry.npz')['xyz'])
    receipt=json.loads((c.OUT/'continuity/repair-review/fca.json').read_bytes())
    ranks=list(csv.DictReader((c.OUT/'ranking.csv').open()))
    fits=json.loads((c.OUT/'fits.json').read_bytes())
    for row in receipt['rows']:
        if row['label'] not in (52,152):
            continue
        assert row['chosen']=='remap'
        rank=ranks[row['label']-1]
        m=fits[int(rank['index'])]
        tile=receipt['tile']
        patch=c.recover(skin,c.original(m).uv,tile,pigment=lambda line:
            c.ce.e.c.paint(line,m['region'])[:,:3].max(),expand=row['expand'],entry=row['entry'])
        z=np.array(json.loads(rank['direction']))
        z/=np.linalg.norm(z)
        x=np.array([1.,0,0])-z*z[0]
        x/=np.linalg.norm(x)
        ids=sorted(patch.uv,key=lambda i:skin.xyz[i].mean(0)@z)
        xyz=skin.xyz[ids]
        uv=np.array([patch.uv[i] for i in ids])
        screen=(xyz-np.mean(m['line'],axis=0))@np.stack([x,np.cross(x,z)],1)*SIZE/(tile*.67)+SIZE/2
        tex,atlas=charts(xyz,uv,m['region'],patch.cuts,tile,art)
        name='fca'+str(row['label'])
        np.savez(ROOT/(name+'.npz'),ids=ids,xyz=xyz,uv=uv,cuts=patch.cuts,
                 region=m['region'],tile=tile,screen=screen,atlas=atlas)
        yield name,(tex,np.concatenate([screen,atlas],-1))


def paired(game,art):
    from atlas_conforming import conforming
    for name,data in cases(game,art):
        yield name,data
        yield name+'-direct',conforming(name,art)


def prepare(game,profile):
    ROOT.mkdir(parents=True,exist_ok=True)
    b.check('profile',b.rc.w.digest(profile.read_bytes()))
    hashes={n:b.rc.w.digest((game/'Assets/Textures'/n).read_bytes()) for pair in b.rc.PAIRS for n in pair}
    b.check('art',b.rc.w.digest(json.dumps(hashes,sort_keys=True).encode()))
    b.rc.initialize_art(profile.read_bytes(),c.OUT/'damage-source.json')
    np.save(ROOT/'masks.npy',b.rc.masks[:,:,:3])
    jobs={}
    with (ROOT/'input.bin').open('wb') as f:
        f.write(struct.pack('<II',0x32434653,0))
        for name,(tex,tris) in paired(game,b.rc.masks[:,:,:3]):
            if name=='xss':
                np.save(ROOT/'xss.npy',tris[:,:,:2].astype('<f4'))
            h,w=tex.shape[:2]
            f.write(struct.pack('<iii',w,h,len(tris)))
            f.write(encode(tex).tobytes())
            if tris.shape[2]==4:
                tris=np.concatenate([tris,np.ones((*tris.shape[:2],1))],-1)
            f.write(tris.astype('<f4').tobytes())
            jobs[name]=dict(bytes=w*h*4,faces=len(tris))
        f.seek(4)
        f.write(struct.pack('<I',len(jobs)))
    print(jobs)
    (ROOT/'jobs.json').write_text(json.dumps(jobs))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--game',type=Path,required=True)
    cli.add_argument('--profile',type=Path,required=True)
    args=cli.parse_args()
    prepare(args.game,args.profile)
