"""Offline FCA review of staged scars. Read the existing selection without publishing changes."""
import json
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw, ImageFont


import damage_selection as selection
import library_atlas
from view_damage_thresholds import unit, view

prep = selection.prep
OUT = prep.ROOT/'artifacts/ue-foundation/progressive-review'


def load():
    folder = prep.BASE/'v2-library'
    doc = selection.selected(folder)
    profile = json.loads((prep.ROOT/'artifacts/ue-foundation/appearance/profiles'/doc['profile']).read_bytes())
    base = prep.ROOT/'artifacts/ue-foundation/source-reader/fca-input'
    scene = json.loads((base/'scene.json').read_bytes())
    name = 'assets/models/fca/fca.mod'
    raw = prep.source(selection.GAME,name)
    g = prep.mod.read(raw)[0]
    assert np.array_equal(g.points,scene['positions'])
    assert np.array_equal([x[0] for x in g.corners],[x[0] for x in scene['corners']])
    asset = SimpleNamespace(model=name,positions=g.points,corners=g.corners,polygons=g.polygons)
    binding = selection.resolve(folder,asset,lod=0,family=0,variant=0,source=prep.lib.digest(raw),
                                images=prep.artwork(selection.GAME),metres=prep.METRES_PER_UNIT,profile=profile)
    assert binding['art']=='custom' and doc['name']=='Progressive-01'
    xyz = np.array(g.points)[[x[0] for x in g.corners]].reshape(-1,3,3)*prep.METRES_PER_UNIT
    return base,scene,xyz,binding


def lookup(data,faces,w):
    uv,idx = library_atlas.sample(data['atlas'],data['corners'],faces,w,by_chart=True)
    samples = np.zeros((len(idx),3,7),np.float32)
    for i,key in enumerate(data['ids']):
        stamp = data['stamps'][key]
        mask = idx==i
        local = (uv[mask]-.5)*[stamp.width_m,stamp.height_m]
        for tier in range(3):
            samples[mask,tier] = stamp.sample(local,tier)[:,:7]
    return idx,samples


def plan(xyz,data):
    # Use the actual selected age schedule for directly placed cards.
    if data.get('metrics') and 'first' in data['metrics']:
        stages=np.arange(3)[None,:]-np.array(data['metrics']['first'])[:,None]
        return np.maximum(stages,-1)
    # Sample physical area, independent of face density or the review camera.
    rng = np.random.default_rng(52)
    area = np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)
    faces = rng.choice(len(xyz),size=350000,p=area/area.sum())
    w = rng.dirichlet([1,1,1],size=len(faces))
    idx,samples = lookup(data,faces,w)
    pos = np.einsum('ij,ijk->ik',w,xyz[faces])
    n = len(data['ids'])
    weights = samples[:,:,3]
    centres = np.array([np.average(pos[idx==i],axis=0,weights=weights[idx==i].max(1)) for i in range(n)])
    ink = np.array([weights[idx==i].sum(0) for i in range(n)])*100/len(idx)
    # Prefer well represented locations, then spread priority across the hull.
    strength = np.sqrt(ink[:,0]/ink[:,0].max())
    distance = np.full(n,1.)
    order = []
    for _ in range(n):
        score = (.45+.55*strength)*distance
        score[order] = -1
        pick = int(score.argmax())
        order.append(pick)
        distance = np.minimum(distance,np.linalg.norm(centres-centres[pick],axis=1)/85)
    stages = np.full((n,3),-1,int)
    for rank,i in enumerate(order):
        f = (rank+.5)/n
        first_hit = 0 if f<=.25 else 1 if f<=.55 else 2
        stages[i,first_hit:] = np.arange(3-first_hit)
    assert np.all(np.diff(stages,axis=1)==(stages[:,1:]>=0))
    if n==36:
        assert [(stages==k).sum(0).tolist() for k in range(3)]==[[9,11,16],[0,9,11],[0,0,9]]
    print('counts',[(stages==k).sum(0).tolist() for k in range(3)])
    print('original',ink.sum(0),'trial',np.where(stages>=0,ink[np.arange(n)[:,None],stages],0).sum(0))
    return stages


def hull(base,scene,f,w):
    uv = np.array([x[2] for x in scene['corners']]).reshape(-1,3,2)
    coords = np.einsum('ij,ijk->ik',w,uv[f])
    colors = np.zeros((len(f),3))
    material = np.full(len(uv),-1)
    for i,group in enumerate(scene['groups']):
        start = group['first_index']
        material[np.array(scene['indices'][start:start+group['index_count']:3])//3] = i
    assert material.min()>=0
    groups = material[f]
    for i in np.unique(groups):
        info = scene['images'][scene['groups'][i]['primary']['filename']]
        image = np.fromfile(base/info['file'],np.uint8).reshape(info['height'],info['width'],4)
        # Match ue_texture_origin.h for original SFC images only.
        image = image[::-1]
        mask = groups==i
        p = coords[mask]*[info['width'],info['height']]-.5
        corner = np.floor(p).astype(int)
        frac = p-corner
        result = np.zeros((len(p),3))
        for delta in ((0,0),(0,1),(1,0),(1,1)):
            x,y = ((corner+delta)%[info['width'],info['height']]).T
            result += image[y,x,2::-1]*np.where(delta,frac,1-frac).prod(1)[:,None]
        colors[mask] = result
    return colors


def render(base,scene,xyz,data,stages,direction,name,size=1450):
    name += '-age'
    # Roll the camera so the bow points up.
    geometry = xyz[:,:,[2,1,0]]*[1,1,-1]
    center = (geometry.max((0,1))+geometry.min((0,1)))/2
    ids,weights,z = view(geometry,center,direction,320,size)
    visible = ids>=0
    f,w = ids[visible],weights[visible]
    normals = np.array([x[1] for x in scene['corners']]).reshape(-1,3,3)
    normal = unit(np.einsum('ij,ijk->ik',w,normals[f]))[:,[2,1,0]]*[1,1,-1]
    normal *= np.where(normal@z<0,-1.,1.)[:,None]
    shade = (.54+.53*np.maximum(0,normal@unit(z+[-.55,.4,-.3])))[:,None]
    base_rgb = hull(base,scene,f,w)
    idx,samples = lookup(data,f,w)
    for trial in (True,):
        width = 780
        sheet = Image.new('RGB',(3*width,1020),'#091322')
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.truetype('segoeuib.ttf',35)
        small = ImageFont.truetype('segoeui.ttf',24)
        for tier,label in enumerate(('Light','Medium','Heavy')):
            levels = stages[idx,tier] if trial else np.full(len(idx),tier)
            ink = samples[np.arange(len(idx)),levels].copy()
            ink[(idx<0)|(levels<0)] = 0
            alpha = ink[:,3:4]
            rgb = (base_rgb*(1-alpha)+ink[:,:3]*255)*shade + ink[:,4:7]*240
            pixels = np.full((*ids.shape,3),[9,19,34],dtype=np.uint8)
            pixels[visible] = np.clip(rgb,0,255).astype('u1')
            image = Image.fromarray(pixels)
            x = tier*width
            sheet.paste(image.crop((size//8,0,size-size//8,size)).resize((690,920),Image.Resampling.LANCZOS),(x+45,90))
            draw.text((x+40,18),label,font=font,fill='#ebf6ff')
            count = int((stages[:,tier]>=0).sum()) if trial else len(stages)
            draw.text((x+40,63),f'{count} sites   /   {alpha.mean():.1%} of visible hull',font=small,fill='#89cce4')
            if tier:draw.line((x,25,x,992),fill='#29425c',width=2)
        sheet.save(OUT/(name+('-trial' if trial else '-current')+'.png'))
        sheet.resize((1053,459),Image.Resampling.LANCZOS).save(OUT/(name+('-trial' if trial else '-current')+'-small.png'))


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    base,scene,xyz,data = load()
    stages = plan(xyz,data)
    render(base,scene,xyz,data,stages,[.23,1,.36],'fca')
    render(base,scene,xyz,data,stages,[-.47,1,.87],'oblique')
    render(base,scene,xyz,data,stages,[-.23,-1,.36],'underside')
