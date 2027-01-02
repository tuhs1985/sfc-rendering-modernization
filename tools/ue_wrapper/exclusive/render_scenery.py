"""Separate UE unlit background pass from observed alternate cameras.

The selection is from the recorded geometry fingerprint, not the mission name.
The images are local source candidates, not observed texture bindings.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parent))
from PIL import Image

import world_replay as world
import world_scenery as scenery
import render_world as render
from world_replay import require

FRAMES=(3,331,1400,1549,2239,2800,2940,3900,5500,6006,6199,6290)

def select(views,submissions,*,sample_frames=None):
    import world_ordnance
    frames=FRAMES if sample_frames is None else tuple(sample_frames)
    if sample_frames is None and any(d.get("role")=="missile" for v in views for d in v["draws"]):
        frames=tuple(sorted(set(FRAMES+world_ordnance.EXTRA)))
    tracks=defaultdict(list)
    for view in views:
        if view['frame'] not in frames:
            continue
        row=submissions[view['frame']]
        c=row['camera']
        require(row['scene']==view['scene'] and row['draw']==tuple(sum(view['view']+view['projection'],[]))+tuple(
            view['viewport']+[view['viewport'][2]/2,view['viewport'][3]/2]),'Mismatched ship and sky observations')
        # Local fixture IDs are separate from the primary ship namespace.
        local=1 if view['mission']==1 else 3
        draw=dict(owner=local,revision=local,ordinal=1,model=row['model'])
        tracks[(row['asset'],row['key'],local)].append(dict(frame=view['frame'],scene=row['scene'],
            view=world.matrix(c[:16]),projection=world.matrix(c[16:32]),viewport=view['viewport'],
            mission=view['mission'],draws=[draw]))
    require(tuple(v['frame'] for t in tracks.values() for v in t)==frames,'Incomplete sky timeline')
    return tracks

def texture(folder,ref):
    path=Path(ref['path'])
    require(ref['status']=='resolved' and path.parent==folder and path.resolve()==path and
            path.suffix.lower()=='.bmp','Nonlocal or unresolved scenery texture')
    original=world.sha(path)
    with Image.open(path) as decoded:
        require(decoded.format=='BMP' and max(decoded.size)<=4096,'Unexpected scenery bitmap')
        w,h=decoded.size
        pixels=decoded.convert('RGBA').tobytes('raw','BGRA')
    require(world.sha(path)==original,'Texture changed during replay')
    digest=hashlib.sha256(pixels).hexdigest()
    name='assets/models/'+path.relative_to(scenery.MODELS).as_posix().lower()
    return name,dict(width=w,height=h,file=digest+'.bgra',sha256=digest,original_sha256=original),pixels

def definition(tmp,track,views):
    (relative,lod),key,local=track
    path=scenery.MODELS/relative
    require(path.resolve()==path and path.is_file() and path.stat().st_size<=64*1024**2,'Invalid geometry file')
    raw=path.read_bytes()
    asset_sha=hashlib.sha256(raw).hexdigest()
    mesh,_=scenery.prepared_break.decode(raw,lod)
    points=b''.join(struct.pack('<3f',*p) for p in mesh.points)
    require(scenery.origins.geometry_key(points,len(mesh.polygons))==key,'Geometry changed')
    table=scenery.materials.describe(path,raw,mesh,lod,lod+1)['materials']
    images,groups,offsets,indices={},{},{},[]
    # Keep the packed texture file only for the lifetime of this host.
    pending=tmp/'world.tmp'
    with pending.open('xb') as pack:
        for i,material in enumerate(table):
            if not material['faces']:
                continue
            require(material['diffuse'] and not material['illumination'],'Unsupported backdrop material')
            name,image,pixels=texture(path.parent,material['diffuse'])
            images[name]=image
            if image['file'] not in offsets:
                offsets[image['file']]=pack.tell()
                pack.write(pixels)
            first=len(indices)
            for group,start in mesh.polygons:
                if group==i:
                    indices.extend(range(start,start+3))
            groups[i]=dict(group=i,flags=material['flags'],first_index=first,
                           index_count=len(indices)-first,primary=dict(filename=name))
        size=pack.tell()
    require(size<=320*1024**2 and len(indices)==len(mesh.corners),'Scenery pack outside proof bounds')
    digest=hashlib.sha256(bytes.fromhex(asset_sha)+bytes.fromhex(world.sha(pending))).hexdigest()
    pending.rename(tmp/(digest+'.sfcimg'))
    data=dict(proof_schema='sfc.ue5.offline-proof.v1',session='offline-world-'+digest[:32],
              source_scope='Alternate geometry match with local texture candidates',
              owner_epoch=local,source_packet_sha256=asset_sha,
              asset=dict(content=digest,revision=local,model=relative),
              source_binding=dict(pid=1,model=local,source=local),
              positions=mesh.points,corners=mesh.corners,groups=list(groups.values()),indices=indices,
              images=images,ue_image_pack=dict(version=1,bytes=size,offsets=offsets),
              frames=[world.frame_for(v,v['draws'][0]) for v in views])
    path=tmp/'background.json'
    path.write_text(json.dumps(data,separators=(',',':'),allow_nan=False),encoding='utf8')
    return data

def shoot(folder,track,views):
    world.preflight(575*1024**2)
    out=folder/f"sky-{views[0]['mission']}"
    out.mkdir()
    with TemporaryDirectory(prefix='sky-source-',dir=folder) as temp:
        defs=Path(temp)
        data=definition(defs,track,views)
        raw=render.inventory_files(defs)
        host=render.stage_world.verify()
        code=render.launch(defs,out,backdrop=True)
        require(code==0 and render.stage_world.verify()==host and render.inventory_files(defs)==raw,
                'Backdrop input or host changed')
        require({p.name for p in out.iterdir()}=={f"scene-{v['scene']}.{k}" for v in views for k in ('bgra.z','txt')},
                'Missing or extra sky image or receipt')
        for v in views:
            base=out/f"scene-{v['scene']}"
            render.receipt(v,base.with_suffix('.txt').read_text(encoding='utf8'),0)
    return dict(model=data['asset']['model'],sha=data['source_packet_sha256'],source=raw,images=data['images'],
                views=views,planes=render.inventory_files(out),host=host)

def black_regions(projected,coords,bitmap):
    """Conservatively check all texels in the visible triangle's UV bounds.

    Clip by the original homogeneous frustum, including the space behind
    the camera. A non-empty result proves only that this layer is black.
    """
    import numpy as np
    poly=np.column_stack((projected,coords))
    require(poly.shape==(3,5) and np.isfinite(poly).all(),'Invalid sky triangle')
    for n in ((1,0,1),(-1,0,1),(0,1,1),(0,-1,1)):
        dist=poly[:,:3]@n+1e-8
        if (dist<0).all():
            return 0
        if (dist>=0).all():
            continue
        out=[]
        for i,b in enumerate(poly):
            if (dist[i-1]<0)!=(dist[i]<0):
                a=poly[i-1]
                out.append(a+(b-a)*(dist[i-1]/(dist[i-1]-dist[i])))
            if dist[i]>=0:
                out.append(b)
        poly=np.array(out)
    h,w=bitmap.shape[:2]
    def span(t,size):
        begin=int(np.floor(t.min()*size))-1
        end=int(np.floor(t.max()*size))+2
        return np.arange(size) if end-begin>=size else np.arange(begin,end)%size
    col=span(poly[:,3],w)
    row=h-1-span(poly[:,4],h)
    for start in range(0,len(row),128):
        require(not bitmap[row[start:start+128,None],col].any(),'Visible sky UV bounds include colour')
    return 1

def validate_track(uvs):
    """A dark view may be expected. It cannot prove sky orientation."""
    require(any(u['coloured'] for u in uvs),'No coloured view on this sky track')
    for u in uvs:
        require(u['covered'] and not u['unexplained'] and
                (u['coloured'] or u.get('verified_black_triangles',0)),
                'Sky candidate colour mismatch')


def black_view(report,view,plane,mesh,table,positions):
    import numpy as np
    # Empty rays are not texture evidence. Check every active output pixel
    # and bound all texture reads, including triangles missed by the grid.
    _,_,w,h=view['viewport']
    actual=np.frombuffer(plane,np.uint8).reshape(render.HEIGHT*2,render.WIDTH*2,4)
    require(not actual[:2*h,:2*w,:3].any(),'Unexplained nonblack sky pixels')
    p=view['projection']
    points=positions*np.array([p[0][0],p[1][1],-1.])
    count=0
    for group,material in enumerate(table):
        pixels=None
        for g,at in mesh.polygons:
            if g!=group:
                continue
            tri=mesh.corners[at:at+3]
            projected=points[[c[0] for c in tri]]
            if any((projected[:,i]*sign+projected[:,2]<-1e-8).all()
                   for i in (0,1) for sign in (-1,1)):
                continue
            if pixels is None:
                path=Path(material['diffuse']['path'])
                name='assets/models/'+path.relative_to(scenery.MODELS).as_posix().lower()
                require(path.parent==(scenery.MODELS/report['model']).parent and
                        world.sha(path)==report['images'][name]['original_sha256'],'Changed backdrop')
                with Image.open(path) as image:
                    pixels=np.asarray(image.convert('RGB'))
            count+=black_regions(projected,[c[2] for c in tri],pixels)
    require(count,'No visible geometry for black sky')
    return count

def check_uv(report,view,plane):
    """Cast rays through actual pixel centres to the original MOD triangles.

    The unlit SourceColour path uses nearest, wrapping, single-level bitmaps.
    Compare colour-bearing samples separately so empty sky cannot win.
    """
    import numpy as np
    path=scenery.MODELS/report['model']
    require(world.sha(path)==report['sha'],'Backdrop model changed')
    raw=path.read_bytes()
    mesh,_=scenery.prepared_break.decode(raw,0)
    table=scenery.materials.describe(path,raw,mesh,0,1)['materials']
    _,_,w,h=view['viewport']
    sy,sx=np.mgrid[4:h*2:11,4:w*2:13]
    px,py=sx.ravel(),sy.ravel()
    p=np.array(view['projection'])
    mv=np.array(view['view'])@view['draws'][0]['model']
    require(not mv[:3,3].any() and p[0,2]==p[1,2]==0,'Unexpected dome projection')
    ray=np.c_[((px+.5)/w-1)/p[0,0],(1-(py+.5)/h)/p[1,1],-np.ones(len(px))]
    positions=np.array(mesh.points)@mv[:3,:3].T
    first=np.zeros(len(ray))
    mat=np.full(len(ray),-1)
    uv=np.zeros((len(ray),2))
    for group,at in mesh.polygons:
        triangle=mesh.corners[at:at+3]
        vertices=positions[[c[0] for c in triangle]]
        if abs(np.linalg.det(vertices))<1e-12:
            continue
        weights=ray@np.linalg.inv(vertices)
        depth_inverse=weights.sum(axis=1)
        chosen=(weights.min(axis=1)>=-1e-8)&(depth_inverse>first)
        if not chosen.any():
            continue
        mat[chosen]=group
        first[chosen]=depth_inverse[chosen]
        uv[chosen]=(weights[chosen]@np.array([c[2] for c in triangle]))/first[chosen,None]
    # The disk shape can include empty sky. Count all uncovered samples.
    valid=mat>=0
    actual=np.frombuffer(plane,np.uint8).reshape(render.HEIGHT*2,render.WIDTH*2,4)[py,px,2::-1]
    reference=np.zeros_like(actual)
    near=np.zeros(len(px),dtype=bool)
    for idx in np.unique(mat[valid]):
        texture_path=Path(table[int(idx)]['diffuse']['path'])
        name='assets/models/'+texture_path.relative_to(scenery.MODELS).as_posix().lower()
        require(texture_path.parent==path.parent and
                world.sha(texture_path)==report['images'][name]['original_sha256'],'Scenery image changed')
        with Image.open(texture_path) as bitmap:
            which=mat==idx
            tx,ty=np.floor((uv[which]%1)*bitmap.size).astype(int).T
            # SFC's V=0 addresses the bottom row. The independent reference
            # samples the original file, UE converts exactly once on upload.
            pixels=np.asarray(bitmap.convert('RGB'))
            ty=bitmap.height-1-ty
            reference[which]=pixels[ty,tx]
            measured=actual[which].astype(np.int16)
            support=np.zeros(len(tx),dtype=bool)
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    delta=pixels[(ty+dy)%bitmap.height,(tx+dx)%bitmap.width]-measured
                    support|=np.abs(delta).max(1)<=1
            near[which]=support
    error=np.abs(actual.astype(np.int16)-reference).max(1)
    coloured=(reference.max(1)>3)|(actual.max(1)>3)
    verified_black=0
    if not coloured.any() and valid.any() and not error.any():
        verified_black=black_view(report,view,plane,mesh,table,positions)
    return dict(rays=len(px),covered=int(valid.sum()),coloured=int(coloured.sum()),
                verified_black_triangles=verified_black,
                differing=int((error>1).sum()),coloured_differing=int((coloured&(error>1)).sum()),
                max_error=int(error.max()),unexplained=int(((error>1)&~near).sum()))

def composition(view,pixels,layer,control):
    """Recover coverage from the resolved alpha of eight opaque samples.

    Check opaque and empty samples directly. For edges compare the measured
    background contribution, allowing UNORM rounding of three resolves.
    """
    import numpy as np
    x,y,w,h=view['viewport']
    out=np.frombuffer(pixels,np.uint8).reshape(render.HEIGHT,render.WIDTH,4)
    region=out[y:y+h,x:x+w]
    require(np.count_nonzero(out)==np.count_nonzero(region),'World escaped viewport')
    alpha=region[:,:,3].astype(np.int16)
    samples=(alpha*8+127)//255
    require(np.abs(alpha*8-samples*255).max()<=8,'Non-geometric coverage')
    background=np.frombuffer(layer,np.uint8).reshape(2*render.HEIGHT,2*render.WIDTH,4)[:2*h,:2*w,:3]
    bg=background.reshape(h,2,w,2,3).sum((1,3),dtype=np.int16)
    with Image.open(control) as src:
        plain=np.asarray(src)[y:y+h,x:x+w,::-1]
    image=region[:,:,:3].astype(np.int16)
    inside=samples==8
    outside=samples==0
    edge=~(inside|outside)
    interior_changed=int(np.count_nonzero(((image!=plain).any(2))&inside))
    outside_changed=int(np.count_nonzero((np.abs(image*4-bg).max(2)>4)&outside))
    contribution=(image[edge]-plain[edge])*32
    expected=bg[edge]*(8-samples[edge,None])
    worst=float(np.abs(contribution-expected).max(initial=0))/32
    require(worst<=2,'Unexpected fractional coverage')
    return dict(inside=int(inside.sum()),inside_changed=interior_changed,outside=int(outside.sum()),
                outside_changed=outside_changed,edge=int(edge.sum()),max_blend_error=worst)

def read_json(p):
    require(p.is_file() and p.resolve()==p and p.stat().st_size<=16*1024**2,'Invalid local proof file')
    return json.loads(p.read_bytes())

def validated_input(folder):
    source=read_json(folder/'verified.json')
    scene=read_json(folder/'scene.json')
    require(scene['trace']==world.TRACE_SHA and scene['packets']==world.MESH_SHA and
            scene['appearance']==world.PROFILE_SHA==world.sha(world.PROFILE) and
            scene['world_pixels_received'] is False and scene['recording']==world.RUN.name and
            render.inventory(folder)==source['inputs'] and
            render.inventory_files(folder/'planes')==source['planes'],'World evidence changed')
    checked={v['frame']:v for v in source['results']}
    for v in scene['views']:
        k=v['frame']
        image=folder/f'images/frame-{k:04}.png'
        require(image.resolve()==image and checked[k]['png']==world.sha(image) and
                (checked[k]['scene'],checked[k]['mission'],checked[k]['viewport'])==
                (v['scene'],v['mission'],v['viewport']),'Changed baseline view')
    return scene

def combine(source,out,tracks,stats):
    scene=validated_input(source)
    views={v['frame']:v for v in scene['views']}
    assets={a['owner_epoch']:a for a in (read_json(p) for p in (source/'definitions').glob('*.json'))}
    images=out/'resolved'
    images.mkdir()
    resolver=world.sha(render.RESOLVE)
    reports=[]
    with render.geometry(assets) as header:
        for track,selected in tracks.items():
            mission=selected[0]['mission']
            sky=out/f'sky-{mission}'
            report=read_json(out/f'report-{mission}.json')
            require(report['views']==selected and report['model']==track[0][0] and
                    report['planes']==render.inventory_files(sky),'Sky receipt changed')
            for v in selected:
                k=v['frame']
                ship=views[k]
                stem=f"scene-{v['scene']}"
                layer=render.unpack((sky/f'{stem}.bgra.z').read_bytes())
                uv=check_uv(report,v,layer)
                require(uv['coloured']>0 and uv['unexplained']==0,'Sky texture projection mismatch')
                planes=[render.unpack((source/'planes'/f'{stem}.{ext}.z').read_bytes())
                        for ext in ('bgra','depth','ids')]
                pixels=render.resolve(header,assets,ship,planes,layer)
                counts=composition(ship,pixels,layer,source/f'images/frame-{k:04}.png')
                require(counts['inside'] and counts['outside'] and not counts['inside_changed']
                        and not counts['outside_changed'],f'Unexpected world pixel at frame {k} {counts}')
                image=images/f'frame-{k:04}.png'
                Image.frombytes('RGB',(render.WIDTH,render.HEIGHT),pixels,'raw','BGRX').save(image)
                reports.append(dict(frame=k,scene=ship['scene'],mission=mission,sky=report['model'],
                                    uv=uv,comparison=counts,png=world.sha(image)))
    require(world.sha(render.RESOLVE)==resolver and validated_input(source)==scene,'Input changed during replay')
    result=dict(source=world.sha(source/'verified.json'),resolve=resolver,stats=stats,results=reports,
                model_binding='recorded position bytes and counts matched to unique local candidate',
                texture_binding='local MOD references, native image state unverified')
    world.preflight()
    with (out/'combined.json').open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2)
    print(out,len(reports),'world views checked')

def run(folder):
    require(folder.parent==world.LAB and folder.resolve()==folder,'Invalid scene trial')
    views=validated_input(folder)['views']
    obs,stats=scenery.submissions()
    tracks=select(views,obs)
    out=folder/'scenery'
    out.mkdir()
    for key,selected in tracks.items():
        report=shoot(out,key,selected)
        with (out/f"report-{selected[0]['mission']}.json").open('x',encoding='utf8') as f:
            json.dump(report,f,indent=2)
    combine(folder,out,tracks,stats)

if __name__=='__main__':
    if len(sys.argv)!=2 or not re.fullmatch('trial-[0-9]{3}',sys.argv[1]):
        raise SystemExit('Usage: render_scenery.py trial-NNN (verified ship run)')
    run(world.LAB/sys.argv[1])
