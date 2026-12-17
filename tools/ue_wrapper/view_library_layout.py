"""Read-only comparison of the enabled v1 FCA and a staged v2 layout."""
import argparse
import json
from pathlib import Path
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import prepare_damage_library as prep
from damage_projection_alignment import Mesh
import curved_layout
from view_damage_thresholds import unit,view,b,ce


def paint(xyz,chart,art,camera,tier,individual=False,mask_only=False):
    ids,w,z=camera
    valid=ids>=0
    f=ids[valid]
    normals=unit(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]))[f]
    normals*=np.where(normals@z<0,-1.,1.)[:,None]
    light=unit(z+[.5,.65,.5])
    shade=(.28+.45*np.maximum(0,normals@light)+.27*(normals@z))[:,None]
    base=shade*[174,189,200]
    pixels=np.full((*ids.shape,3),[10.,17.,28.])
    sample=art[:,:,[tier,*range(9+tier*6,15+tier*6)]]
    if isinstance(chart,tuple):
        from library_atlas import sample as lookup
        coords,regions=lookup(*chart,f,w[valid])
        ink=b.rc.q.sample(sample,coords,regions)
    elif isinstance(chart,dict):
        weights=w[valid]
        order=np.argsort(f)
        offsets=np.searchsorted(f[order],np.arange(len(xyz)+1))
        ink=np.zeros((len(f),7))
        layers=[]
        for scar in chart['charts']:
            if individual:
                ink.fill(0)
            for face,triangle,uv in scar['rows']:
                idx=order[offsets[face]:offsets[face+1]]
                if not len(idx):
                    continue
                tri=np.asarray(triangle)
                if abs(np.linalg.det(tri))<1e-12:
                    continue
                bary=weights[idx]@np.linalg.inv(tri)
                inside=bary.min(1)>=-1e-7
                target=idx[inside]
                src=b.rc.q.sample(sample,bary[inside]@uv,scar['region'])
                use=src[:,0]>ink[target,0]
                ink[target[use]]=src[use]
            if individual:
                layers.append(ink[:,0].copy())
        if individual:
            return np.array(layers)
    else:
        coords=np.asarray(chart.uv).reshape(-1,3,2)
        regions=np.asarray(chart.regions).reshape(-1,3)[:,0]
        ink=b.rc.q.sample(sample,np.einsum('ij,ijk->ik',w[valid],coords[f]),regions[f])
    if mask_only:
        return ink[:,0]
    alpha=ink[:,:1]
    pixels[valid]=base*(1-alpha)+(ink[:,1:4]*255*shade+ink[:,4:]*180)*alpha
    return Image.fromarray(np.clip(pixels,0,255).astype('u1')),float(alpha.mean()*100)


def trim(xyz,chart,art,center,density):
    """Review-only control. Remove whole marks without moving or resizing others."""
    layers=[]
    for i in range(12):
        y=1-(i+.5)/6
        r=np.sqrt(1-y*y)
        angle=i*2.39996323
        camera=view(xyz,center,[r*np.cos(angle),y,r*np.sin(angle)],334,220)
        layers.append(np.stack([paint(xyz,chart,art,camera,t,True) for t in range(3)],axis=-1))
    layers=np.concatenate(layers,axis=1)
    target=np.array([3.92,7.80,16.45])*density/2
    selected=list(range(len(layers)))
    while len(selected)>1:
        active=layers[selected]
        winners=active.argmax(0)
        top=active.max(0)
        second=np.partition(active,-2,axis=0)[-2]
        current=100*top.mean(0)
        score=np.linalg.norm(current-target)
        losses=np.stack([np.bincount(winners[:,t],weights=(top-second)[:,t],
                          minlength=len(active)) for t in range(3)],axis=1)*100/len(top)
        costs=np.linalg.norm(current-losses-target,axis=1)
        if costs.min()>=score:
            break
        selected.pop(int(costs.argmin()))
    print('review only',len(selected),current)
    return dict(chart,charts=[chart['charts'][i] for i in selected])


def compare(game,profile,label):
    if not label.isalnum():
        raise ValueError('Invalid review label')
    directory=prep.lib.safe(prep.BASE/('v2-'+label))
    marker=json.loads((directory/'candidate.json').read_bytes())
    name='assets/models/fca/fca.mod'
    raw=prep.source(game,name)
    g=prep.mod.read(raw)[0]
    cfg=json.loads(profile.read_bytes())
    key=prep.lib.layout_key(g,0,prep.METRES_PER_UNIT,0,prep.artwork(game),0,cfg)
    sha=prep.lib.lookup(directory,marker,name,0,0,0,prep.lib.digest(raw),key)
    new=prep.lib.read_layout(directory,key,sha,len(g.polygons))
    mesh=Mesh(list(g.points),[[g.corners[i+j][0] for j in range(3)] for _,i in g.polygons])
    with tempfile.TemporaryDirectory(dir=directory) as folder:
        b.rc.initialize_art(profile.read_bytes(),b.rc.manifest(game,folder))
        art=ce.artwork(game)
    oldkey=curved_layout.identity(mesh,b.rc.options,b.rc.footprint)
    old=curved_layout.read_entry(prep.BASE,oldkey,curved_layout.selection(prep.BASE)[oldkey],mesh)
    xyz=b.xyz_m(mesh)
    trimmed=trim(xyz,new,art,(xyz.max((0,1))+xyz.min((0,1)))/2,cfg['values'].get('damage_surface_density',1))
    size=880
    sheet=Image.new('RGB',(size*3+32,3*496+68),'#0a111c')
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('segoeuib.ttf',25)
    for col,title in enumerate(['A    Current FCA layout','B    Automatic from the model file','C    Automatic with coverage correction']):
        draw.text((20+col*(size+8),10),title,font=font,fill='#b7e3ff')
    for i,(direction,tier) in enumerate([([.16,1,.32],0),([.16,1,.32],2),([-.27,-1,.33],2)]):
        camera=view(xyz,(xyz.max((0,1))+xyz.min((0,1)))/2,direction,334,size)
        for col,chart in enumerate((old,new,trimmed)):
            image,coverage=paint(xyz,chart,art,camera,tier)
            x,y=8+col*(size+8),48+i*496
            sheet.paste(image.crop((0,212,size,668)),(x,y+34))
            text=('Light' if not tier else 'Heavy')+f'    {coverage:.2f}% projected coverage'
            draw.text((x+10,y),text,font=font,fill='#ffffff')
            print(i,col,text)
    sheet.save(directory/'fca-review.png')
    sheet.resize((1650,962),Image.Resampling.LANCZOS).save(directory/'fca-compact.png')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--game',type=Path,required=True)
    parser.add_argument('--profile',type=Path,required=True)
    parser.add_argument('--label',default='pilot')
    args=parser.parse_args()
    compare(args.game,args.profile,args.label)
